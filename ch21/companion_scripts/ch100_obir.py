"""Chapter 100: ontology-based information retrieval on fictional Harbour Clinic leaflets.
Compares keyword search with ontology query expansion and a combined syntactic + semantic score."""
import re, yaml
from rank_bm25 import BM25Okapi
from rdflib import Graph
from rdflib.namespace import SKOS

D = "labs/ch100/"
g = Graph().parse(D + "harbour-terms.ttl")
DOCS = yaml.safe_load(open(D + "leaflets.yaml")); QS = yaml.safe_load(open(D + "queries.yaml"))
short = lambda c: str(c).split("#")[-1]
labels = {c: [str(l).lower() for p in (SKOS.prefLabel, SKOS.altLabel) for l in g.objects(c, p)] for c in set(g.subjects(SKOS.prefLabel, None))}
lexicon = sorted(((l, c) for c, ls in labels.items() for l in ls), key=lambda x: -len(x[0]))
def narrower(c):  return {c} | {d for n in g.objects(c, SKOS.narrower) for d in narrower(n)}
def broader(c):   return {b for b in g.subjects(SKOS.narrower, c)} | {a for b in g.subjects(SKOS.narrower, c) for a in broader(b)}
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())

NEG = {"no", "not", "without", "denies"}
def concepts(text, negation=False):
    """Longest-match labels; with negation=True drop mentions preceded by a trigger within 4 words (NegEx-style)."""
    s, found = " " + text.lower() + " ", {}
    for label, c in lexicon:
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(label) + r"(?![a-z0-9])", s):
            before = tok(s[:m.start()])[-4:]
            if negation and NEG & set(before): continue
            found[c] = True
        s = re.sub(r"(?<![a-z0-9])" + re.escape(label) + r"(?![a-z0-9])", " # ", s)
    return set(found)

ids = list(DOCS); texts = [DOCS[i]["title"] + ". " + DOCS[i]["text"] for i in ids]
bm25 = BM25Okapi([tok(t) for t in texts])
ann = {i: concepts(t) for i, t in zip(ids, texts)}; ann_neg = {i: concepts(t, True) for i, t in zip(ids, texts)}

def expand(q, mode):
    cs = concepts(q); extra = set()
    for c in cs:
        if mode in ("syn", "narrow", "broad"): extra |= {c}
        if mode in ("narrow", "broad"): extra |= narrower(c)
        if mode == "broad": extra |= {d for b in broader(c) for d in narrower(b)}
    return tok(q) + [w for c in extra for l in labels[c] for w in tok(l)], cs

def rank_keyword(q, mode="none"):
    words, _ = expand(q, mode) if mode != "none" else (tok(q), None)
    sc = bm25.get_scores(words); return [ids[i] for i in sorted(range(len(ids)), key=lambda i: -sc[i])]

def semantic(q, a):
    qc = concepts(q); want = set().union(*[narrower(c) for c in qc]) if qc else set()
    return {i: (len(want & a[i]) > 0) * 1.0 for i in ids}, qc

def rank_semantic(q):
    s, _ = semantic(q, ann); kw = bm25.get_scores(tok(q))
    return sorted(ids, key=lambda i: (-s[i], -kw[ids.index(i)]))           # concept match first, keywords break ties

def kw_weighted(q, w=0.5):
    """The user's own words count fully; words added by the ontology count w."""
    words, _ = expand(q, "narrow"); added = words[len(tok(q)):]
    own = bm25.get_scores(tok(q)); ext = bm25.get_scores(added) if added else [0] * len(ids)
    return [o + w * e for o, e in zip(own, ext)]

def rank_combined(q, a=ann_neg, alpha=0.5):
    kw = kw_weighted(q); top = max(kw) or 1
    s, _ = semantic(q, a)
    sc = {i: alpha * kw[k] / top + (1 - alpha) * s[i] for k, i in enumerate(ids)}
    return sorted(ids, key=lambda i: -sc[i])

METHODS = {"keyword": lambda q: rank_keyword(q), "+synonyms": lambda q: rank_keyword(q, "syn"),
           "+narrower": lambda q: rank_keyword(q, "narrow"), "+broader": lambda q: rank_keyword(q, "broad"),
           "concepts only": rank_semantic,
           "+narrower, weighted": lambda q: (lambda sc: [ids[i] for i in sorted(range(len(ids)), key=lambda i: -sc[i])])(kw_weighted(q)), "combined": lambda q: rank_combined(q, ann, 0.5),
           "combined+negation": lambda q: rank_combined(q, ann_neg, 0.5)}

def main():
    print("Step 1 - linked concepts per query:")
    for k, v in QS.items(): print(f"   {k} {v['text']!r:36} -> {sorted(short(c) for c in concepts(v['text']))}")
    print("   L11 annotated as:", sorted(short(c) for c in ann["L11"]), "| with negation:", sorted(short(c) for c in ann_neg["L11"]))
    print("\nStep 2 - recall@3, MRR and harmful leaflets in the top 3, over", len(QS), "queries")
    print(f"   {'method':18} {'R@3':>5} {'MRR':>5} {'harmful@3':>10}")
    for name, f in METHODS.items():
        r = mrr = harm = 0
        for k, v in QS.items():
            ranked, rel = f(v["text"]), set(v["relevant"])
            top3 = ranked[:3]; hits = len(rel & set(top3))
            r += hits / len(rel); harm += len(set(v.get("harmful", [])) & set(top3))
            mrr += next((1 / (n + 1) for n, d in enumerate(ranked) if d in rel), 0)
        n = len(QS); print(f"   {name:18} {r/n:5.2f} {mrr/n:5.2f} {harm:10d}")
    print("\nStep 3 - top 3 per query")
    for k, v in QS.items():
        print(f"   {k} {v['text']!r}  relevant {v['relevant']}")
        for m in ("keyword", "+narrower", "+broader", "+narrower, weighted", "combined+negation"):
            print(f"      {m:18} {METHODS[m](v['text'])[:3]}")

if __name__ == "__main__":
    main()
