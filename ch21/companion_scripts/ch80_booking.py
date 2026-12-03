"""Chapter 80: the pattern-application log as executable tests. Two tool functions write the individuals of the
chapter's two runs (Asha booked with Meera; Dev refused); the log's test identifiers run as SPARQL ASK queries.
Then a 'simplification' writes the booking as columns on the ticket, and the same tests run again.
All individuals are fictional teaching data.   Run from code/lab-pack:  python labs/ch80_booking.py"""
from rdflib import Graph, Namespace, Literal, RDF, XSD
B = Namespace("https://example.org/booking#")
def situations(g):   # the situations the tools rely on (already in the graph before any booking)
    g.add((B["cover_W-19"], RDF.type, B.CoverSituation)); g.add((B["cert_C-17"], RDF.type, B.CertificationSituation))
    g.add((B["cert_C-17"], B.agent, B.Meera)); g.add((B["cert_C-17"], B.validThrough, Literal("2027-03-31", datatype=XSD.date)))
    g.add((B["cert_C-88"], RDF.type, B.CertificationSituation)); g.add((B["cert_C-88"], B.agent, B.Dev))
    g.add((B["cert_C-88"], B.validThrough, Literal("2026-11-01", datatype=XSD.date)))
def book_visit(g, visit, ticket, tech, cert, cover):        # what bookVisit is allowed to write
    role = B[f"role_{visit}"]
    g.add((B[visit], RDF.type, B.Visit)); g.add((B[ticket], RDF.type, B.Ticket)); g.add((B[ticket], B.isRecordOf, B[visit]))
    g.add((role, RDF.type, B.PerformingTechnicianRole)); g.add((B[visit], B.providesRole, role)); g.add((role, B.performedBy, tech))
    for s in (cert, cover): g.add((B[visit], B.reliesOn, s))
    g.add((B[visit], B.satisfies, B.desc_GasIntervention))
def refuse_visit(g, ticket, cert, reason):                   # what refuseVisit is allowed to write
    r = B[f"refusal_{ticket}"]
    g.add((B[ticket], RDF.type, B.Ticket)); g.add((r, RDF.type, B.RefusalSituation)); g.add((r, B.about, B[ticket]))
    g.add((r, B.classifiedBy, B.desc_GasIntervention)); g.add((r, B.reliesOn, cert)); g.add((r, B.sentence, Literal(reason)))
P = "PREFIX b: <https://example.org/booking#> "
TESTS = {
  "CQ-BOOK-ticket-not-event": "ASK { ?t a b:Ticket . FILTER NOT EXISTS { ?t a b:Visit } }",
  "CQ-BOOK-01 participants/role": "ASK { b:V-441-tue b:providesRole ?r . ?r a b:PerformingTechnicianRole ; b:performedBy b:Meera }",
  "CQ-BOOK-01 cert relied on": "ASK { b:V-441-tue b:reliesOn ?c . ?c a b:CertificationSituation ; b:agent b:Meera }",
  "CQ-BOOK-03 refusal is classified and linked": "ASK { ?r a b:RefusalSituation ; b:about b:T-442 ; b:classifiedBy b:desc_GasIntervention ; b:reliesOn b:cert_C-88 ; b:sentence ?s }",
  "no boolean or column on a person or ticket": "ASK { FILTER NOT EXISTS { ?x b:booked ?v } FILTER NOT EXISTS { ?x b:engineer ?e } }",
}
def run(label, g):
    res = {k: bool(g.query(P + q).askAnswer) for k, q in TESTS.items()}
    print(f"== {label}: {len(g)} triples written or relied on; {sum(res.values())}/{len(res)} log tests pass")
    for k, v in res.items():
        if not v: print(f"   FAIL {k}")
g = Graph(); situations(g)
book_visit(g, "V-441-tue", "T-441", B.Meera, B["cert_C-17"], B["cover_W-19"])
refuse_visit(g, "T-442", B["cert_C-88"], "Dev cannot be booked for a gas intervention on SN-441 on that date because C-88 ended on 1 November.")
run("pattern tools", g)
s = Graph(); situations(s)      # the 'simplification': one row per ticket
s.add((B["T-441"], RDF.type, B.Ticket)); s.add((B["T-441"], B.booked, Literal(True))); s.add((B["T-441"], B.engineer, B.Meera))
s.add((B["T-442"], RDF.type, B.Ticket)); s.add((B["T-442"], B.booked, Literal(False))); s.add((B["T-442"], B.note, Literal("unable to book")))
run("'simplified' tools: booked=true, engineer=Meera on the ticket", s)
