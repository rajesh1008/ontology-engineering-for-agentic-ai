"""Chapter 73: FCA-Merge in miniature (after Stumme and Maedche, 2001, as presented by Gomez-Perez et al., 3.6.2).
Objects: the 16 Saffron service bulletins (pack/docs). Attributes: concepts of two ontologies, each found in the
text by its own lexicon (labs/ch73/lexicons.yaml; the 'wty' vocabulary is fictional). Computes the formal context,
all formal concepts (the lattice), and the merge suggestions a knowledge engineer would then review."""
import itertools, re, yaml
from pathlib import Path
L = yaml.safe_load(open("labs/ch73/lexicons.yaml"))
docs = {}
for p in sorted(Path("pack/docs").glob("SB-*.md")):
    t = p.read_text(); m = re.search(r"title:\s*(.*)", t)
    body = t.split("---")[-1]
    docs[p.stem] = " " + (m.group(1) + " " + body).lower() + " "
attrs = {f"{o}:{c}": words for o in L for c, words in L[o].items()}
ctx = {d: {a for a, ws in attrs.items() if any(w in txt for w in ws)} for d, txt in docs.items()}
ext = {a: frozenset(d for d in docs if a in ctx[d]) for a in attrs}
print(f"formal context: {len(docs)} documents x {len(attrs)} attributes ({len(L['saf'])} saf, {len(L['wty'])} wty)")
for a in attrs: print(f"   {a:24s} in {len(ext[a]):2d} documents")
# all intents: closure of object intents under intersection (plus the full attribute set)
intents = {frozenset(attrs)}
for d in docs:
    new = {frozenset(ctx[d])} | {i & frozenset(ctx[d]) for i in intents}
    intents |= new
concepts = []
for i in intents:
    e = frozenset(d for d in docs if i <= ctx[d])
    concepts.append((e, i))
concepts = sorted(set(concepts), key=lambda c: (-len(c[0]), sorted(c[1])))
print(f"\nconcept lattice: {len(concepts)} formal concepts")
# merge suggestions
print("\nSuggestion type 1 - attributes from different ontologies with identical extents (candidate equivalence):")
for a, b in itertools.combinations(attrs, 2):
    if a.split(':')[0] != b.split(':')[0] and ext[a] == ext[b] and ext[a]:
        print(f"   {a:22s} = {b:22s} ({len(ext[a])} documents)")
print("\nSuggestion type 2 - a concept whose extent sits strictly inside another ontology's concept (candidate subsumption):")
for a, b in itertools.permutations(attrs, 2):
    if a.split(':')[0] != b.split(':')[0] and ext[a] and ext[a] < ext[b]:
        print(f"   {a:22s} < {b:22s} ({len(ext[a])} of {len(ext[b])})")
print("\nSuggestion type 3 - lattice nodes whose intent mixes both ontologies and is not one attribute's own concept:")
own = {ext[a] for a in attrs}
for e, i in concepts:
    if len(e) >= 2 and {x.split(':')[0] for x in i} == {"saf", "wty"} and e not in own:
        print(f"   {len(e):2d} docs {sorted(e)}  intent {sorted(i)}")
print("\nCo-occurrence is not equivalence - pairs within one ontology that share most documents:")
for a, b in itertools.combinations(L["saf"], 2):
    A, B = ext["saf:" + a], ext["saf:" + b]
    if A and B and len(A & B) / len(A | B) >= 0.6:
        print(f"   saf:{a} and saf:{b}: Jaccard {len(A & B) / len(A | B):.2f} ({len(A & B)} shared of {len(A | B)})")
