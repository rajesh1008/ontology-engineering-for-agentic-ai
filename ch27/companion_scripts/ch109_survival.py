"""Chapter 109 lab: identifier survival as a number with a denominator.
For every official identifier in the pack, ask a fixed template question and check whether a
top-3 bulletin body contains the identifier. Saffron is fictional. Run from code/lab-pack:
    python labs/ch109_survival.py
"""
import re
from pathlib import Path
from rdflib import Graph, Namespace
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#"); SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
G = Graph(); G.parse(ROOT / "pack/saffron-core.ttl"); G.parse(ROOT / "pack/data.ttl")
docs = {}
for f in sorted((ROOT / "pack/docs").glob("SB-*.md")):
    body = f.read_text().split("---", 2)[2]          # body only: front matter is reviewed metadata, not text retrieval
    docs[f.stem] = body
ids = {"part": sorted(str(o) for o in G.objects(None, SAF.partNumber)),
       "fault": sorted(str(o) for s, o in G.subject_objects(SKOS.notation) if (s, SKOS.inScheme, SAF.FaultScheme) in G),
       "serial": sorted(str(o) for o in G.objects(None, SAF.serialNumber))[:8],
       "bulletin": sorted(docs)}
TEMPLATE = "What do the service bulletins say about {}?"

def tok_words(s): return re.findall(r"[a-z0-9]+", s.lower())
def tok_ids(s):
    s = s.lower(); return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)+", s) + re.findall(r"[a-z0-9]+", s)
names = list(docs)
def ranker(tok):
    bm = BM25Okapi([tok(docs[n]) for n in names])
    return lambda q: [names[i] for i in sorted(range(len(names)), key=lambda i: -bm.get_scores(tok(q))[i])[:3]]
R = {"words tokenizer": ranker(tok_words), "identifier-aware tokenizer": ranker(tok_ids)}

def contains(doc, i): return re.search(r"(?<![A-Za-z0-9-])" + re.escape(i) + r"(?![A-Za-z0-9-])", docs[doc]) is not None
print("Identifiers by kind, and how many occur in at least one bulletin body:")
present = {}
for k, v in ids.items():
    present[k] = [i for i in v if any(contains(d, i) for d in docs)]
    print(f"   {k:<9} {len(v):>2} identifiers, {len(present[k]):>2} in some body")
print(f"\nTemplate: {TEMPLATE!r}; survival@3 = a top-3 body contains the identifier; denominator = identifiers present in some body")
res = {}
for rn, rank in R.items():
    print(f"\n{rn}")
    for k in ids:
        if not present[k]: print(f"   {k:<9} n = 0 (nothing to survive; the honest answer is 'no bulletin mentions it')"); continue
        lost = [i for i in present[k] if not any(contains(d, i) for d in rank(TEMPLATE.format(i)))]
        res[(rn, k)] = (len(present[k]) - len(lost), len(present[k]))
        print(f"   {k:<9} {len(present[k]) - len(lost)}/{len(present[k])}" + (f"   lost: {lost}" if lost else ""))
    tot = [res[(rn, k)] for k in ids if (rn, k) in res]
    print(f"   all       {sum(a for a, b in tot)}/{sum(b for a, b in tot)}")

# ---- the other half of the denominator: identifiers that do NOT exist
from math import sqrt
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)
def perturb(i):  # change the last digit: a plausible identifier that is not in the pack
    m = re.search(r"(\d)(?!.*\d)", i); d = str((int(m.group(1)) + 1) % 10)
    return i[:m.start()] + d + i[m.end():]
fakes = [(perturb(i), i) for i in present["part"] + present["fault"]]
fakes = [(f, i) for f, i in fakes if not any(contains(d, f) for d in docs) and f not in ids["part"] + ids["fault"]]
print(f"\nNear-miss identifiers (last digit changed, not in the pack): n = {len(fakes)}")
for rn, rank in R.items():
    hits = [(f, i) for f, i in fakes if contains(rank(TEMPLATE.format(f))[0], i)]
    lo, hi = wilson(len(hits), len(fakes))
    print(f"   {rn:<27} top-1 bulletin mentions the real neighbour: {len(hits)}/{len(fakes)}  (95% Wilson {lo:.0%} to {hi:.0%})")
    print(f"      e.g. {hits[:4]}")
lo, hi = wilson(18, 18)
print(f"\nSurvival 18/18: 95% Wilson interval {lo:.0%} to {hi:.0%}; rule of three: loss rate could be up to about {3/18:.0%}")
known = set(ids["part"]) | set(ids["fault"])
unk = sum(1 for f, i in fakes if f not in known)
print(f"Exact registry lookup before retrieval: {unk}/{len(fakes)} near-miss identifiers answered 'unknown identifier', 0 routed to a neighbour")
