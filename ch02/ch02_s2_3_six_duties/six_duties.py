"""Section 2.3 lab: describing versus checking, a query path check, and six duties
on one request. Fictional Saffron data; no language model is called."""
import datetime, json
from pathlib import Path
import owlrl
from pyshacl import validate
from rdflib import Graph, Namespace, Literal, URIRef, RDF, RDFS
from rdflib.namespace import SKOS
from rdflib.plugins.sparql import prepareQuery

HERE = Path(__file__).parent
SAF = Namespace("https://example.org/saffron#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")  # owlrl error marker
def load(*names):
    g = Graph()
    for n in names:
        g.parse(HERE / n)
    return g
def short(x):
    return str(x).replace(str(SAF), "saf:")

print("=== Part A: describe (RDFS / OWL RL) versus check (SHACL)")
g = load("saffron_2_3.ttl", "defects.ttl")
rdfs_g = load("saffron_2_3.ttl", "defects.ttl")
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(rdfs_g)
print("  RDFS entails ticket_203 a Appliance:", (SAF.ticket_203, RDF.type, SAF.Appliance) in rdfs_g)
owl_g = load("saffron_2_3.ttl", "defects.ttl")
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(owl_g)
for msg in owl_g.objects(None, ERR):
    print("  OWL RL error:", short(msg))
print("  FL340-2295 has a warranty asserted or entailed:",
      any(owl_g.objects(SAF["FL340-2295"], SAF.coveredBy)))
shapes = load("shapes.ttl")
for mode in ["none", "rdfs"]:
    ok, report, _ = validate(g, shacl_graph=shapes, inference=mode)
    rows = report.query("""PREFIX sh: <http://www.w3.org/ns/shacl#>
        SELECT ?f ?p ?c WHERE { ?r a sh:ValidationResult ; sh:focusNode ?f ;
        sh:sourceConstraintComponent ?c . OPTIONAL { ?r sh:resultPath ?p } }""")
    found = sorted(f"{short(f)} {short(p) if p else '(node)'} {str(c).split('#')[1]}" for f, p, c in rows)
    print(f"  SHACL (inference={mode}): conforms={ok}; {len(found)} violation(s)")
    for v in found:
        print("    -", v)

print("\n=== Part B: an ontology-based check of generated queries")
onto = load("saffron_2_3.ttl")
def superclasses(c):
    return set(onto.transitive_objects(c, RDFS.subClassOf))
def bgp_triples(node, out):
    if hasattr(node, "name") and node.name == "BGP":
        out.extend(node["triples"])
    if isinstance(node, dict):
        for v in node.values():
            bgp_triples(v, out)
    elif isinstance(node, (list, tuple)):
        for v in node:
            bgp_triples(v, out)
    return out
def check(query_text):
    triples = bgp_triples(prepareQuery(query_text).algebra, [])
    types = {s: o for s, p, o in triples if p == RDF.type}
    errors = []
    for s, p, o in triples:
        for axis, term, decl in (("domain", s, onto.value(p, RDFS.domain)),
                                 ("range", o, onto.value(p, RDFS.range))):
            if p != RDF.type and decl is not None and term in types and decl not in superclasses(types[term]):
                errors.append(f"property {short(p)} has {axis} {short(decl)}, but ?{term} is a {short(types[term])}")
    return errors
PFX = "PREFIX saf: <https://example.org/saffron#>\n"
queries = {
  "Q1 (as intended)": PFX + "SELECT ?w ?until WHERE { ?a a saf:Refrigerator ; saf:coveredBy ?w . "
                            "?w a saf:Warranty ; saf:validUntil ?until . FILTER(?a = saf:FL340-2291) }",
  "Q2 (direction reversed)": PFX + "SELECT ?w ?until WHERE { ?a a saf:Refrigerator . ?w a saf:Warranty ; "
                            "saf:coveredBy ?a ; saf:validUntil ?until . FILTER(?a = saf:FL340-2291) }",
}
data = load("saffron_2_3.ttl")
closed = load("saffron_2_3.ttl")
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(closed)  # so a StandardWarranty is a Warranty
for name, q in queries.items():
    errs = check(q)
    rows = list(closed.query(q))
    print(f"  {name}: rows={len(rows)} check={'PASS' if not errs else 'FAIL'}")
    for e in errs:
        print("    explanation for repair:", e)

print("\n=== Part C: six duties on one request")
TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30), "IST")  # Asia/Calcutta, no DST
received = datetime.datetime(2026, 11, 30, 9, 10, tzinfo=TZ)
def label_class(word):
    hits = [c for c in data.subjects(SKOS.altLabel, Literal(word))] + \
           [c for c in data.subjects(SKOS.prefLabel, Literal(word))]
    return hits[0] if len(hits) == 1 else None
def run(name, first_name, locality, word, when, skip=()):
    trace, ids = {}, {}
    def duty(key, fn, needs=()):
        if key in skip:
            trace[key] = "job_not_run"; return
        blocked = [n for n in needs if not trace.get(n, "").startswith("ok")]
        if blocked:
            trace[key] = "blocked by " + ", ".join(blocked); return
        trace[key] = fn()
    def bind_customer():
        c = [s for s in data.subjects(RDF.type, SAF.Customer)
             if str(data.value(s, SAF.name)).split()[0] == first_name
             and (locality is None or str(data.value(data.value(s, SAF.livesIn), SKOS.prefLabel)) == locality)]
        if len(c) != 1:
            return "ambiguous_entity " + " ".join(sorted(short(x) for x in c))
        ids["customer"] = c[0]; return "ok " + short(c[0])
    def bind_unit():
        cls = label_class(word)
        units = [u for u in data.objects(ids["customer"], SAF.owns)
                 if cls in data.objects(u, RDF.type)]
        if len(units) != 1:
            return "ambiguous_entity" if units else "unknown_entity"
        ids["unit"] = units[0]; return f"ok {short(units[0])} ({short(cls)} from '{word}')"
    def resolve_date():
        days = {"tomorrow": 1, "today": 0}[when]
        ids["date"] = received.date() + datetime.timedelta(days=days)
        return f"ok {ids['date'].isoformat()} {ids['date']:%A} (Asia/Calcutta)"
    def check_cover():
        for w in data.objects(ids["unit"], SAF.coveredBy):
            lo, hi = data.value(w, SAF.validFrom).toPython(), data.value(w, SAF.validUntil).toPython()
            ids["cover"] = f"{short(w)} {lo}..{hi}"
            if lo <= ids["date"] <= hi:
                return "ok in force " + ids["cover"]
        return "no_covering_warranty " + ids.get("cover", "(none on file)")
    def find_tech():
        model = data.value(ids["unit"], SAF.ofModel)
        t = sorted(x for x in data.subjects(SAF.certifiedFor, model)
                   if data.value(x, SAF.freeOn).toPython() == ids["date"])
        if not t:
            return "no_qualified_technician_free"
        ids["tech"] = t[0]; return "ok " + short(t[0])
    duty("J1 ground customer", bind_customer)
    duty("J1 ground unit", bind_unit, ["J1 ground customer"])
    duty("J2 resolve tomorrow", resolve_date)
    duty("J3 cover on date", check_cover, ["J1 ground unit", "J2 resolve tomorrow"])
    duty("J3 qualified tech", find_tech, ["J1 ground unit", "J2 resolve tomorrow"])
    duty("J4 book covered visit", lambda: "ok proposal", ["J3 cover on date", "J3 qualified tech"])
    print(f"--- {name}")
    for k, v in trace.items():
        print(f"  {k:<21} {v}")
    if trace["J4 book covered visit"].startswith("ok"):
        prop = {"tool": "book_service_visit", "unit": short(ids["unit"]),
                "technician": short(ids["tech"]), "date": ids["date"].isoformat()}
        print("  proposal:", json.dumps(prop))
        print(f"  J5 explain: covered by {ids['cover']}; {short(ids['tech'])} certified for "
              f"{short(data.value(ids['unit'], SAF.ofModel))}, free {ids['date']}")
        print("  J6 same ids: warranty check and booking use", short(ids["unit"]),
              "->", prop["unit"] == short(ids["unit"]))
    else:
        print("  write: NOT EXECUTED;", "ask the customer to confirm her locality or serial"
              if "ambiguous" in trace["J1 ground customer"] else
              "named refusal; offer a paid diagnostic visit" if "no_covering" in trace.get("J3 cover on date", "")
              else "required duty missing")
run("S1 full message", "Anita", "Koregaon Park", "fridge", "tomorrow")
run("S2 no locality", "Anita", None, "fridge", "tomorrow")
run("S3 cover check skipped", "Anita", "Koregaon Park", "fridge", "tomorrow", skip={"J3 cover on date"})
run("S4 the other Anita", "Anita", "Kothrud", "fridge", "tomorrow")

print("\n=== Part D: eight-question readiness test")
profiles = {"drafting assistant": [0, 0, 0, 0, 0, 0, 1, 0],
            "single-system report bot": [1, 0, 0, 1, 1, 0, 0, 0],
            "Saffron service desk": [1, 1, 1, 1, 1, 1, 1, 1]}
for p, a in profiles.items():
    s = sum(a)
    band = "prompt + glossary" if s <= 2 else "lightweight ontology" if s <= 5 else "core architecture"
    print(f"  {p:<26} {s}/8 -> {band}")
