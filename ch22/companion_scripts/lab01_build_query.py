"""Lab 1, part B: build one module of the Saffron ontology in Python, compare it with the shipped file,
then ask the loaded graph three first questions in SPARQL."""
from rdflib import Graph, Namespace, Literal, RDF, RDFS, OWL, XSD, SKOS
from rdflib.compare import to_isomorphic, graph_diff
SAF = Namespace("https://example.org/saffron#")

# B1. The warranty module, written with the rdflib API
built = Graph(); built.bind("saf", SAF)
built.add((SAF.Warranty, RDF.type, OWL.Class)); built.add((SAF.Warranty, RDFS.label, Literal("Warranty")))
built.add((SAF.ExtendedWarranty, RDF.type, OWL.Class)); built.add((SAF.ExtendedWarranty, RDFS.subClassOf, SAF.Warranty))
built.add((SAF.ExtendedWarranty, RDFS.label, Literal("Extended warranty")))
built.add((SAF.coveredBy, RDF.type, OWL.ObjectProperty)); built.add((SAF.coveredBy, RDFS.domain, SAF.Appliance))
built.add((SAF.coveredBy, RDFS.range, SAF.Warranty)); built.add((SAF.coveredBy, RDFS.label, Literal("covered by")))
for p, lab in [(SAF.validFrom, "valid from"), (SAF.validUntil, "valid until")]:
    built.add((p, RDF.type, OWL.DatatypeProperty)); built.add((p, RDFS.range, XSD.date)); built.add((p, RDFS.label, Literal(lab)))
built.add((SAF.plan, RDF.type, OWL.DatatypeProperty)); built.add((SAF.plan, RDFS.domain, SAF.Warranty))
built.add((SAF.plan, RDFS.range, XSD.string)); built.add((SAF.plan, RDFS.label, Literal("Plan")))   # note the capital P
print(f"B1 built module: {len(built)} triples")

shipped = Graph(); shipped.parse("pack/saffron-core.ttl")
subjects = set(built.subjects())
from_file = Graph()
for s in subjects:
    for p, o in shipped.predicate_objects(s):
        if not (o, RDF.type, OWL.Class) in shipped or p in (RDFS.subClassOf, RDFS.domain, RDFS.range, RDF.type):
            from_file.add((s, p, o))
both, only_built, only_file = graph_diff(to_isomorphic(built), to_isomorphic(from_file))
print(f"B2 same subjects in the shipped file: {len(from_file)} triples; isomorphic: {to_isomorphic(built) == to_isomorphic(from_file)}")
print(f"   in both: {len(both)}; only in code: {len(only_built)}; only in file: {len(only_file)}")
for s, p, o in sorted(only_built): print("   code only:", s.n3(built.namespace_manager), p.n3(built.namespace_manager), o.n3(built.namespace_manager)[:60])
for s, p, o in sorted(only_file): print("   file only:", s.n3(built.namespace_manager), p.n3(built.namespace_manager), o.n3(built.namespace_manager)[:60])

# B3. First questions, in SPARQL, on the whole pack
g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]: g.parse(f)
Q = {
"Q1 instances per class": """PREFIX saf: <https://example.org/saffron#>
SELECT ?c (COUNT(?x) AS ?n) WHERE { ?x a ?c . FILTER(STRSTARTS(STR(?c), STR(saf:))) } GROUP BY ?c ORDER BY DESC(?n)""",
"Q2 open tickets per customer city": """PREFIX saf: <https://example.org/saffron#>
SELECT ?city (COUNT(?t) AS ?n) WHERE { ?t a saf:ServiceTicket ; saf:status "open" ; saf:raisedBy/saf:livesIn/saf:name ?city }
GROUP BY ?city ORDER BY DESC(?n)""",
"Q3 tickets opened after the appliance's warranty ended": """PREFIX saf: <https://example.org/saffron#>
SELECT ?t ?opened ?until WHERE { ?t saf:concerns/saf:coveredBy ?w ; saf:openedOn ?opened . ?w saf:validUntil ?until .
  FILTER(?opened > ?until) } ORDER BY ?t""",
"Q4 tickets with no warranty valid on the day they were opened": """PREFIX saf: <https://example.org/saffron#>
SELECT ?t ?opened WHERE { ?t a saf:ServiceTicket ; saf:concerns ?a ; saf:openedOn ?opened .
  FILTER NOT EXISTS { ?a saf:coveredBy ?w . ?w saf:validFrom ?f ; saf:validUntil ?u . FILTER(?f <= ?opened && ?opened <= ?u) } }
ORDER BY ?t"""}
for name, q in Q.items():
    rows = list(g.query(q))
    print(f"B3 {name}: {len(rows)} rows")
    for r in rows[:14]: print("   ", "  ".join(str(v).split("#")[-1] for v in r))
