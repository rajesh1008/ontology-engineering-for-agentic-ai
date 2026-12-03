"""Chapter 86 worked example: audit a real ontology (Saffron core 0.5.0 + data) against Gruber's principles and
Gomez-Perez et al.'s practical criteria, with one mechanical check per principle, then show why the commitment
finding matters by running the 'harmless' change a team would make next.
Run from code/lab-pack:  python labs/ch86_principles.py"""
import re, itertools
from rdflib import Graph, RDF, RDFS, OWL, URIRef, Literal, Namespace
from rdflib.namespace import SKOS, XSD
from rdflib.collection import Collection
import owlrl

SAF = Namespace("https://example.org/saffron#")
CORE = "labs/lab11/saffron-core-0.5.0.ttl"
g = Graph(); g.parse(CORE)
d = Graph(); d.parse("pack/data.ttl")
loc = lambda t: str(t).split("#")[-1]
classes = sorted(c for c in g.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef))
props = sorted(set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, OWL.DatatypeProperty)))
print(f"Auditing {CORE}: {len(classes)} classes, {len(props)} properties; data: {len(d)} triples\n")

print("1. CLARITY - is meaning stated?")
nodef = lambda ts: [loc(t) for t in ts if not (set(g.objects(t, SKOS.definition)) | set(g.objects(t, RDFS.comment)))]
print(f"   classes without a definition: {nodef(classes) or 'none'}")
pn = nodef(props); print(f"   properties without a definition: {len(pn)} of {len(props)} (e.g. {', '.join(pn[:6])})")
for t in classes + props:
    for dfn in g.objects(t, SKOS.definition):
        lab = str(next(g.objects(t, RDFS.label), "")).lower()
        if lab and re.search(rf"\b{re.escape(lab)}\b", str(dfn).lower()):
            print(f"   circular? {loc(t)}: '{dfn}'")

print("\n2. MINIMAL ENCODING BIAS - is a format or a closed list hiding in a string?")
for p in props:
    if (p, RDFS.range, XSD.string) in g:
        vals = sorted({str(o) for o in d.objects(None, p)})
        if 0 < len(vals) <= 6: print(f"   {loc(p):<12} xsd:string with only {len(vals)} distinct values in data: {vals}")
datey = [(loc(s), loc(p), str(o)) for s, p, o in d if isinstance(o, Literal) and o.datatype in (None, XSD.string) and re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{2,4}", str(o))]
print(f"   date-like values stored as plain strings: {datey or 'none'}")

print("\n3. MINIMAL ONTOLOGICAL COMMITMENT - generic property names with a narrow domain")
generic = []
for p in props:
    dom = list(g.objects(p, RDFS.domain)); name = loc(p)
    if dom and not re.match(r"(has|is|of|for|fits|covers|applies|assigned|attends|certified|concerns|covered|addresses|lives|owns|owned|raised|recommends|replaced|requires|serves|issued|opened|visit|purchase|part|serial|doc)", name, re.I):
        generic.append((name, loc(dom[0])))
for n, dm in generic: print(f"   {n:<8} domain {dm}: any other thing using '{n}' will be inferred to be a {dm}")

print("\n4. DISJOINT AND EXHAUSTIVE DECOMPOSITIONS - what is stated?")
disj = set()
for a, b in g.subject_objects(OWL.disjointWith): disj |= {(a, b), (b, a)}
for lst in g.objects(None, OWL.members):
    ms = list(Collection(g, lst)); disj |= {(a, b) for a in ms for b in ms if a != b}
tops = [c for c in classes if not list(g.objects(c, RDFS.subClassOf))]
miss = [(loc(a), loc(b)) for a, b in itertools.combinations(tops, 2) if (a, b) not in disj]
print(f"   top-level classes: {len(tops)}; pairs declared disjoint: {len([1 for a, b in itertools.combinations(tops, 2) if (a, b) in disj])}; pairs not declared: {len(miss)}")
print(f"   e.g. {miss[:5]}")
subs = {}
for s, o in g.subject_objects(RDFS.subClassOf):
    if isinstance(o, URIRef): subs.setdefault(o, []).append(s)
for parent, kids in subs.items():
    if len(kids) > 1:
        pairs = [(loc(a), loc(b)) for a, b in itertools.combinations(sorted(kids), 2) if (a, b) not in disj]
        print(f"   siblings under {loc(parent)}: {[loc(k) for k in kids]}; not disjoint: {pairs} (decide on purpose)")

print("\n5. NAMING - do siblings look like a family?")
objp = [p for p in props if (p, RDF.type, OWL.ObjectProperty) in g]
bare = [loc(p) for p in objp if not re.search(r"[A-Z]", loc(p)) and not loc(p).endswith(("s", "In", "To", "By", "Of", "For"))]
print(f"   object properties: {len(objp)}; bare single nouns among them: {bare}")
print(f"   compare: {[loc(p) for p in objp if re.search(r'[A-Z]', loc(p))][:8]}")

print("\n6. COHERENCE - run the change a team would make next")
print("   proposed: bulletins get a work-type scope, e.g. SB-08 (gas smell) has scope GasIntervention")
for label, extra in [("before", []), ("after", [(SAF.SB_08, SAF.scope, SAF.GasIntervention)])]:
    h = Graph(); [h.add(t) for t in g]; [h.add(t) for t in d]; [h.add(t) for t in extra]
    try: h.parse("pack/bulletins.ttl")
    except Exception: pass
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(h)
    clashes = sorted({(loc(x), loc(a), loc(b)) for a, b in disj if str(a) < str(b)
                      for x in set(h.subjects(RDF.type, a)) & set(h.subjects(RDF.type, b))})
    print(f"   {label}: individuals in two disjoint classes: {clashes or 'none'}")
