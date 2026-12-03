"""Chapter 66: a first, automated term-excerption pass in the shape Kendall and McGuinness describe (2019, 4.3):
candidate terms with their source and location and a relevance score, duplicates and plurals merged, a capped
raw list for SMEs - then compared with the ontology's labels. Corpus: the 16 fictional Saffron bulletins.
Statistical only (no NLP library): word n-grams without stopwords, scored by document frequency and length.
Run from code/lab-pack:  python labs/ch66_excerption.py"""
import re, glob, math
from collections import defaultdict
from rdflib import Graph, RDFS
from rdflib.namespace import SKOS
STOP = set("a an the of to and or in on at for with by is are be must if it its this that as from not no any all "
           "may can should will was were has have had than then there their they them we our you your out up into "
           "only also when where which who what before after per one two three use used using same each other such "
           "do does did usual usually first again until more most so but".split())
docs = sorted(glob.glob("pack/docs/SB-*.md"))
occ = defaultdict(list)                                    # term -> [(doc, sentence no.)]
for d in docs:
    body = open(d).read().split("---", 2)[2]
    for si, sent in enumerate(re.split(r"(?<=[.!?])\s+", body.strip()), 1):
        toks = [t.strip("-") for t in re.findall(r"[a-z0-9][a-z0-9\-]*[a-z0-9]", sent.lower())]
        for n in (1, 2, 3):
            for i in range(len(toks) - n + 1):
                gram = toks[i:i + n]
                if gram[0] in STOP or gram[-1] in STOP or any(t in STOP for t in gram): continue
                if n == 1 and len(gram[0]) < 4: continue
                occ[" ".join(re.sub(r"s$", "", t) if len(t) > 4 and not t.endswith("ss") else t for t in gram)].append((d[-8:-3], si))
def score(t):
    df = len({d for d, _ in occ[t]}); return df * (1 + 0.5 * (len(t.split()) - 1))
raw = sorted((t for t in occ if len({d for d, _ in occ[t]}) >= 2), key=lambda t: (-score(t), t))
# drop n-grams wholly contained in a longer kept term with the same documents (a cheap normalisation step)
kept = []
for t in raw:
    if not any(t in k and {d for d, _ in occ[t]} == {d for d, _ in occ[k]} for k in kept): kept.append(t)
kept = kept[:150]
template = [t for t in kept if all(si == 1 for _, si in occ[t])]   # only ever in the boilerplate first sentence
print(f"Boilerplate (only ever in sentence 1 of a bulletin), set aside before SME review: {template}")
kept = [t for t in kept if t not in template]
print(f"{len(docs)} documents, {sum(len(v) for v in occ.values())} candidate occurrences, {len(occ)} distinct candidates; "
      f"{len(raw)} in 2+ documents; raw list after merging: {len(kept)} (capped at 150)")
print("Top 25 with location of first use:")
for t in kept[:25]:
    d, s = occ[t][0]; print(f"   {t:28} docs {len({x for x, _ in occ[t]}):2}  first: {d} sentence {s}")
g = Graph().parse("pack/saffron-core.ttl")
labels = {re.sub(r"s$", "", str(l).lower()) for p in (RDFS.label, SKOS.prefLabel, SKOS.altLabel) for l in g.objects(None, p)}
inonto = [t for t in kept if t in labels]
print(f"\nRaw terms that match an ontology label: {len(inonto)}  {inonto[:15]}")
print(f"Frequent raw terms (5+ documents) with no ontology label: {[t for t in kept if t not in labels and len({d for d, _ in occ[t]}) >= 5][:20]}")
print(f"Ontology labels never seen in the bulletins: {sorted(l for l in labels if l not in occ)[:20]}")
