"""Chapter 79 lab: one DUL-level question over two independently aligned sources (Saffron and the fictional Harbour Clinic).
Run from code/lab-pack:  python labs/ch79_cross.py"""
import owlrl, time
from rdflib import Graph, Namespace, RDF, RDFS
DUL = Namespace("http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#")
g = Graph()
for f in ("labs/ch79/DUL-3.34.owl", "pack/saffron-core.ttl", "pack/data.ttl", "labs/ch79/saffron-dul-map.ttl",
          "labs/ch79/saffron-dul-props.ttl", "labs/ch79/harbour.ttl"): g.parse(f)
t0 = time.time(); owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
print(f"closure: {len(g)} triples in {time.time() - t0:.1f} s")
src = lambda u: "saffron" if "saffron" in str(u) else "harbour"
loc = lambda u: str(u).split("#")[-1]
P = "PREFIX dul: <http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#> "
print("\n1. DUL-level CQ: which events on 2026-04-25 had which participants?")
for r in g.query(P + """SELECT ?e ?p WHERE { ?e a dul:Event ; dul:hasEventDate ?d ; dul:hasParticipant ?p .
                                  FILTER(STR(?d) = "2026-04-25") } ORDER BY ?e ?p"""):
    print(f"   [{src(r.e)}] {loc(r.e):<10} {loc(r.p)}")
print("\n2. Counts by source for three DUL classes")
for c in (DUL.Event, DUL.Agent, DUL.InformationObject):
    xs = {s for s in g.subjects(RDF.type, c) if "example.org" in str(s)}
    print(f"   dul:{loc(c):<18} saffron {sum(src(x) == 'saffron' for x in xs):>3}   harbour {sum(src(x) == 'harbour' for x in xs):>2}")
print("\n3. DUL-level CQ: which information objects are about an event?")
rows = list(g.query(P + "SELECT ?i ?e WHERE { ?i a dul:InformationObject ; dul:isAbout ?e . ?e a dul:Event }"))
for r in rows: print(f"   [{src(r.i)}] {loc(r.i)} isAbout {loc(r.e)}")
print(f"   saffron tickets that are dul:InformationObject: {len([s for s in g.subjects(RDF.type, DUL.InformationObject) if 'ticket_' in str(s)])}; "
      f"with an isAbout link: {len([r for r in rows if src(r.i) == 'saffron'])}")
print("\n4. What the shared question cannot say: the participant's role in each event")
for r in g.query(P + """SELECT ?e ?p ?t WHERE { ?e a dul:Event ; dul:hasEventDate ?d ; dul:hasParticipant ?p . ?p a ?t .
                          FILTER(STR(?d) = "2026-04-25") FILTER(STRSTARTS(STR(?t), "https://example.org/")) } ORDER BY ?e ?p ?t"""):
    print(f"   {loc(r.e):<10} {loc(r.p):<12} local type: {loc(r.t)}")
