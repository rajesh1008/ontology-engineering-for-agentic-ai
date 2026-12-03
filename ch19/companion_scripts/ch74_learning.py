"""Chapter 74: three pre-LLM ontology-learning techniques (Gomez-Perez et al., 3.5) run on the Saffron pack.
A. Domain focusing (Maedche and colleagues, activity 3): terms far more frequent in the domain corpus than in a
   generic corpus, checked against the ontology's own labels.
B. Pattern-based extraction (Hearst, 1992): 'X such as Y', 'Y and other X', 'X including Y', 'X, especially Y'.
C. Differentiation rules (Aussenac-Gilles and colleagues): every subclass shares at least one attribute or relation
   with its parent, has at least one of its own, and differs from each sibling in at least one."""
import collections, math, re
from pathlib import Path
from rdflib import Graph, RDF, RDFS, OWL, Namespace
from rdflib.namespace import SKOS
SAF = Namespace("https://example.org/saffron#")
STOP = set("""a an the and or of to in on for with by at from is are be been was were it its this that these those as if then
than not no only first when will can must should may into after before has have had which who whom what there their they them
we our you your he she his her also so such other each any all more most one two three four up out over within without per via
same new do does did done case cases e g i ie use used using""".split())
def toks(t): return [w for w in re.findall(r"[a-z][a-z0-9\-]*[a-z0-9]", t.lower()) if w not in STOP and len(w) > 2]
dom_txt = " ".join(p.read_text().split("---")[-1] + " " + (re.search(r"title:\s*(.*)", p.read_text()).group(1))
                   for p in sorted(Path("pack/docs").glob("SB-*.md")))
gen_txt = Path("../../tmp/extracted/mendelevitch-rag.txt").read_text(errors="ignore")
D, G = collections.Counter(toks(dom_txt)), collections.Counter(toks(gen_txt))
nd, ng = sum(D.values()), sum(G.values())
core = Graph().parse("pack/saffron-core.ttl")
labels = set()
for p in (RDFS.label, SKOS.prefLabel, SKOS.altLabel):
    for o in core.objects(None, p):
        for w in toks(str(o)): labels.add(w)
print(f"A. domain focusing: domain corpus 16 bulletins ({nd} content words), generic corpus a RAG textbook ({ng:,} content words)")
score = {w: (D[w] / nd) / ((G[w] + 1) / (ng + len(G))) for w in D if D[w] >= 3}
top = sorted(score, key=lambda w: -score[w])[:25]
hit = [w for w in top if w in labels]
print(f"   top 25 by relative frequency (domain count / generic count):")
print("   " + ", ".join(f"{w} ({D[w]}/{G[w]}){'*' if w in labels else ''}" for w in top))
print(f"   * = a word in an ontology label: {len(hit)} of 25 -> {hit}")
missing = sorted(w for w in labels if D[w] == 0)
print(f"   label words never used in the bulletins: {len(missing)} of {len(labels)} -> {missing}")
print("\nB. Hearst patterns in the bulletins:")
pats = {"X such as Y": r"(\w+)\s+such as\s+(\w+)", "Y and other X": r"(\w+)\s+and other\s+(\w+)",
        "X including Y": r"(\w+),?\s+including\s+(\w+)", "X, especially Y": r"(\w+),\s+especially\s+(\w+)"}
n = 0
for k, rx in pats.items():
    m = re.findall(rx, dom_txt, re.I); n += len(m)
    print(f"   {k:16s} {len(m)} match(es) {m[:4]}")
print(f"   total: {n}")
gm = sum(len(re.findall(rx, gen_txt, re.I)) for rx in pats.values())
print(f"   (same patterns in the generic corpus: {gm} matches)")
print("\nC. differentiation rules on saffron-core.ttl (properties by declared rdfs:domain):")
def props(c): return {p for p in core.subjects(RDFS.domain, c)}
def name(u): return str(u).split("#")[-1]
for c in sorted(set(core.subjects(RDFS.subClassOf, None))):
    for parent in core.objects(c, RDFS.subClassOf):
        if not str(parent).startswith(str(SAF)): continue
        own, inh = props(c), props(parent)
        sibs = [s for s in core.subjects(RDFS.subClassOf, parent) if s != c]
        r1 = bool(inh); r2 = bool(own)
        r3 = all(own ^ props(s) for s in sibs) if sibs else None
        print(f"   {name(c):17s} < {name(parent):9s} R1 shares with parent: {'PASS' if r1 else 'FAIL'} {sorted(map(name, inh))}  "
              f"R2 own: {'PASS' if r2 else 'FAIL'} {sorted(map(name, own))}  "
              f"R3 differs from siblings: {'n/a (no siblings)' if r3 is None else 'PASS' if r3 else 'FAIL'} {sorted(map(name, sibs))}")
