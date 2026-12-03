"""Chapter 67: Kendall and McGuinness's debugging advice (section 5.10), run on the pack.
Insert one candidate disjointness axiom at a time and ask HermiT whether the pack stays consistent;
then list every individual the reasoner places in a class nobody asserted for it."""
import os, tempfile, time, warnings, itertools
from rdflib import Graph, Literal, XSD, RDF, OWL, Namespace
from owlready2 import World, sync_reasoner, OwlReadyInconsistentOntologyError
warnings.filterwarnings("ignore")
BASE = "https://example.org/saffron#"; S = Namespace(BASE)
FILES = ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]

def owl2_file(extra=""):
    g = Graph()
    for f in FILES: g.parse(f)
    if extra: g.parse(data=f"@prefix saf: <{BASE}> .\n@prefix owl: <http://www.w3.org/2002/07/owl#> .\n{extra}", format="turtle")
    for s, p, o in list(g):          # HermiT's datatype map has dateTime but not date
        if o == XSD.date: g.remove((s, p, o)); g.add((s, p, XSD.dateTime))
        elif isinstance(o, Literal) and o.datatype == XSD.date:
            g.remove((s, p, o)); g.add((s, p, Literal(f"{o}T00:00:00Z", datatype=XSD.dateTime)))
    path = os.path.join(tempfile.mkdtemp(), "pack.owl"); g.serialize(path, format="xml"); return path

def consistent(extra=""):
    w = World(); o = w.get_ontology("file://" + owl2_file(extra)).load()
    try:
        with o: sync_reasoner(w, debug=0)
        return True, w, o
    except OwlReadyInconsistentOntologyError:
        return False, w, o

asserted = Graph()
for f in FILES: asserted.parse(f)
def members(c): return {s for s in asserted.subjects(RDF.type, S[c])}

print("P0 pack as shipped:", "consistent" if consistent()[0] else "INCONSISTENT")
classes = sorted(str(c).split("#")[-1] for c in asserted.subjects(RDF.type, OWL.Class) if str(c).startswith(BASE))
sub = {(str(a).split("#")[-1], str(b).split("#")[-1]) for a, b in asserted.subject_objects(S and __import__("rdflib").RDFS.subClassOf)}
def related(a, b):
    def up(x, seen=()):
        return {x} | set().union(*[up(q) for p_, q in sub if p_ == x]) if x not in seen else set()
    return a in up(b) or b in up(a)
pairs = [(a, b) for a, b in itertools.combinations(classes, 2) if not related(a, b)]
# pairs the pack already states (owl:disjointWith, owl:AllDisjointClasses) or entails through a superclass
from rdflib.collection import Collection
stated = {frozenset((str(a).split("#")[-1], str(b).split("#")[-1])) for a, b in asserted.subject_objects(OWL.disjointWith)}
for adc in asserted.subjects(RDF.type, OWL.AllDisjointClasses):
    ms = [str(m).split("#")[-1] for m in Collection(asserted, asserted.value(adc, OWL.members))]
    stated |= {frozenset(p_) for p_ in itertools.combinations(ms, 2)}
def supers(x):
    out = {x}
    for p_, q in sub:
        if p_ == x: out |= supers(q)
    return out
known = [(a, b) for a, b in pairs if any(frozenset((x, y)) in stated for x in supers(a) for y in supers(b))]
print(f"of {len(pairs)} unrelated pairs, {len(known)} are already stated or entailed by the pack; "
      f"{len(pairs) - len(known)} are new candidates")
pairs = [p_ for p_ in pairs if p_ not in known]
t0 = time.perf_counter(); bad = []
for a, b in pairs:
    if not consistent(f"saf:{a} owl:disjointWith saf:{b} .")[0]: bad.append((a, b))
print(f"exhaustive probe: {len(classes)} classes, {len(pairs)} new candidate pairs tried one at a time "
      f"in {time.perf_counter()-t0:.0f}s; inconsistent: {len(bad)}")
for a, b in bad:
    both = sorted(str(x).split("#")[-1] for x in members(a) & members(b))
    print(f"   {a} / {b}  (asserted in both: {both or 'none'})")

# Unexpected classification, the RDFS way: domain and range add types nobody asserted
import owlrl
from rdflib import RDFS
g = Graph()
for f in FILES: g.parse(f)
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(g)
added = []
for s_, c in g.subject_objects(RDF.type):
    if str(s_).startswith(BASE) and str(c).startswith(BASE) and (s_, RDF.type, c) not in asserted \
       and (s_, RDF.type, OWL.Class) not in asserted and (s_, RDF.type, OWL.ObjectProperty) not in asserted \
       and (s_, RDF.type, OWL.DatatypeProperty) not in asserted:
        added.append((str(s_).split("#")[-1], str(c).split("#")[-1]))
from collections import Counter
print(f"types added by domain/range/subclass reasoning: {len(added)}")
for c, n in Counter(c for _, c in added).most_common(): print(f"   {c}: {n}")
odd = [(x, c) for x, c in added if c in ("Customer", "Technician", "Appliance", "Warranty")]
print("   sample of added Customer/Technician/Appliance/Warranty types:", odd[:6])
