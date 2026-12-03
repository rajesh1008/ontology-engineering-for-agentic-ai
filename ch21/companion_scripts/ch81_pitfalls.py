"""Chapter 81: a local scan for a handful of pitfalls from the OOPS! catalogue (codes as in the catalogue at
https://oops.linkeddata.es/catalogue.jsp), on Saffron 0.5.0. A local approximation, not the OOPS! service:
it runs offline and in CI, and each check is a few lines you can read.  Run from code/lab-pack:
    python labs/ch81_pitfalls.py [ontology.ttl]"""
import re, sys
from itertools import combinations
from rdflib import Graph, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS, DCTERMS
path = sys.argv[1] if len(sys.argv) > 1 else "labs/lab11/saffron-core-0.5.0.ttl"
g = Graph().parse(path); SAF = "https://example.org/saffron#"
loc = lambda x: str(x).split("#")[-1]
mine = lambda x: isinstance(x, URIRef) and str(x).startswith(SAF)
classes = {c for c in g.subjects(RDF.type, OWL.Class) if mine(c)}
props = {p for t in (OWL.ObjectProperty, OWL.DatatypeProperty) for p in g.subjects(RDF.type, t) if mine(p)}
objp = {p for p in g.subjects(RDF.type, OWL.ObjectProperty) if mine(p)}
hits = {}
used = {o for _, _, o in g if mine(o)} | {p for _, p, _ in g if mine(p)}
hits["P04 unconnected ontology elements"] = [loc(c) for c in classes if c not in used and not any(g.triples((c, RDFS.subClassOf, None)))]
hits["P08 missing annotations (label or definition)"] = [loc(x) for x in classes | props if g.value(x, RDFS.label) is None or (x in classes and g.value(x, SKOS.definition) is None)]
top = [c for c in classes if not any(o in classes for o in g.objects(c, RDFS.subClassOf))]
disj = {frozenset((a, b)) for a, b in g.subject_objects(OWL.disjointWith)}
for d in g.subjects(RDF.type, OWL.AllDisjointClasses):
    members = list(g.items(g.value(d, OWL.members)))
    disj |= {frozenset(p) for p in combinations(members, 2)}
hits["P10 missing disjointness (top-level class pairs)"] = sorted(f"{loc(a)}/{loc(b)}" for a, b in combinations(sorted(top), 2) if frozenset((a, b)) not in disj)
hits["P11 missing domain or range"] = [loc(p) for p in props if g.value(p, RDFS.domain) is None or g.value(p, RDFS.range) is None]
inv = {frozenset((a, b)) for a, b in g.subject_objects(OWL.inverseOf)}
pairs = [(a, b) for a in objp for b in objp if a != b and g.value(a, RDFS.domain) == g.value(b, RDFS.range) and g.value(a, RDFS.range) == g.value(b, RDFS.domain) and g.value(a, RDFS.domain) is not None]
hits["P13 inverse relationships not declared"] = sorted({f"{loc(a)}/{loc(b)}" for a, b in pairs if frozenset((a, b)) not in inv and loc(a) < loc(b)})
hits["P19 multiple domains or ranges"] = [loc(p) for p in props if len(set(g.objects(p, RDFS.domain))) > 1 or len(set(g.objects(p, RDFS.range))) > 1]
hits["P21 miscellaneous class"] = [loc(c) for c in classes if re.search(r"(?i)other|misc|unknown|general", loc(c))]
o = next(g.subjects(RDF.type, OWL.Ontology), None)
hits["P41 no licence declared"] = [] if o is not None and g.value(o, DCTERMS.license) else ["(ontology header)"]
print(f"{path}: {len(classes)} classes, {len(props)} properties; {len(top)} top-level classes, {len(top)*(len(top)-1)//2} pairs, {sum(1 for a, b in combinations(top, 2) if frozenset((a, b)) in disj)} declared disjoint")
for k, v in hits.items(): print(f"  {k}: {len(v)}" + (f"  {sorted(v)[:12]}" if v else ""))
