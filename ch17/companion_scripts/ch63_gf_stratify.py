"""Chapter 63: Grüninger and Fox's stratified competency questions on Saffron. A complex question - who can attend
an open gas ticket, today, at no cost to the customer? - is split into atomic questions, each a SPARQL query; the
complex answer is composed from the atomic answers and checked against a single monolithic query. 'Today' is 2026-11-28.
Saffron is a fictional teaching case.   Run from code/lab-pack:  python labs/ch63_gf_stratify.py"""
from rdflib import Graph, Literal, XSD
g = Graph().parse("pack/saffron-core.ttl") + Graph().parse("pack/data.ttl")
P = "PREFIX saf: <https://example.org/saffron#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> "
TODAY = '"2026-11-28"^^xsd:date'
loc = lambda x: str(x).split("#")[-1]
def q(text, **b): return [tuple(loc(v) if v is not None else None for v in r) for r in g.query(P + text.replace("$TODAY", TODAY), initBindings=b)]
ATOMIC = {
 "A1 which work type does the ticket need, and where is the customer?":
   "SELECT ?t ?work ?city WHERE { ?t a saf:ServiceTicket ; saf:status ?s ; saf:requiresWorkType ?work ; saf:raisedBy ?c . ?c saf:livesIn ?city FILTER(?s IN ('open','scheduled')) }",
 "A2 which technicians hold a certificate for that work, valid today?":
   "SELECT ?tech ?work WHERE { ?cert saf:holder ?tech ; saf:scope ?work ; saf:validFrom ?f ; saf:validUntil ?u FILTER(?f <= $TODAY && $TODAY <= ?u) }",
 "A3 which technicians serve which city?":
   "SELECT ?tech ?city WHERE { ?tech a saf:Technician ; saf:servesCity ?city }",
 "A4 is the ticket's appliance under a warranty today that covers that work?":
   "SELECT ?t WHERE { ?t saf:concerns ?a ; saf:requiresWorkType ?work . ?a saf:coveredBy ?w . ?w saf:coversWorkType ?work ; saf:validFrom ?f ; saf:validUntil ?u FILTER(?f <= $TODAY && $TODAY <= ?u) }",
}
ans = {}
for k, text in ATOMIC.items():
    ans[k[:2]] = set(q(text)); print(f"{k}\n   {len(ans[k[:2]])} rows")
tickets = {(t, w, c) for t, w, c in ans["A1"] if w in ("GasIntervention", "RefrigerantHandling")}
certified = ans["A2"]; serves = ans["A3"]; covered = {r[0] for r in ans["A4"]}
composed = sorted((t, tech) for t, w, c in tickets for tech, w2 in certified if w2 == w and (tech, c) in serves and t in covered)
print(f"\nComposed from the atomic answers: {len(composed)} (ticket, technician) pairs")
for t, tech in composed: print("  ", t, tech)
MONO = """SELECT ?t ?tech WHERE { ?t a saf:ServiceTicket ; saf:status ?s ; saf:requiresWorkType ?work ; saf:raisedBy ?c ; saf:concerns ?a .
  FILTER(?s IN ('open','scheduled') && ?work IN (saf:GasIntervention, saf:RefrigerantHandling))
  ?c saf:livesIn ?city . ?tech saf:servesCity ?city . ?cert saf:holder ?tech ; saf:scope ?work ; saf:validFrom ?f ; saf:validUntil ?u
  FILTER(?f <= $TODAY && $TODAY <= ?u)
  ?a saf:coveredBy ?w . ?w saf:coversWorkType ?work ; saf:validFrom ?wf ; saf:validUntil ?wu FILTER(?wf <= $TODAY && $TODAY <= ?wu) }"""
mono = sorted(set(q(MONO)))
print(f"Monolithic query: {len(mono)} pairs; same as composed: {mono == composed}")
# where do the open tickets drop out? one line per regulated ticket, naming the first atomic question that fails it
print("\nRegulated open tickets and the first atomic question that leaves them without a technician:")
for t, w, c in sorted(tickets):
    techs_c = {tech for tech, w2 in certified if w2 == w}
    techs_s = {tech for tech in techs_c if (tech, c) in serves}
    why = ("A2: no technician holds a valid certificate" if not techs_c else
           "A3: no certified technician serves " + c if not techs_s else
           "A4: not under cover for this work today" if t not in covered else "answerable")
    print(f"   {t:11} {w:20} {c:10} -> {why}")
