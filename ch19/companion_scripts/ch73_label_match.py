"""Chapter 73 lab: 'just match the labels', measured. A label matcher proposes schema.org terms for Saffron terms;
Chapter 104's reviewed profile (labs/ch104/profile.yaml) is the reference. Saffron is fictional.
Run from code/lab-pack:  python labs/ch73_label_match.py"""
import re, yaml
from difflib import SequenceMatcher
from pathlib import Path
from rdflib import Graph, RDF, RDFS, Namespace
ROOT = Path(__file__).resolve().parents[1]
S = Namespace("https://schema.org/")
so = Graph().parse(ROOT / "labs/ch104/schemaorg-current-https.ttl")
prof = yaml.safe_load((ROOT / "labs/ch104/profile.yaml").read_text())
norm = lambda s: " ".join(re.sub(r"([a-z])([A-Z])", r"\1 \2", s).lower().split())
targets = {"class": [], "property": []}
for s in set(so.subjects(RDF.type, RDFS.Class)):
    if str(s).startswith(str(S)): targets["class"].append(str(s)[len(str(S)):])
for s in set(so.subjects(RDF.type, RDF.Property)):
    if str(s).startswith(str(S)): targets["property"].append(str(s)[len(str(S)):])
items = [("class", k, v) for k, v in prof["classes"].items()] + [("property", k, v[0]) for k, v in prof["properties"].items()] + \
        [("property", k, None) for k in prof["not_published"]]
print(f"schema.org: {len(targets['class'])} classes, {len(targets['property'])} properties; Saffron terms judged in Chapter 104: {len(items)}\n")
rows = []
for kind, src, ref in items:
    best = max(targets[kind], key=lambda t: (SequenceMatcher(None, norm(src), norm(t)).ratio(), -len(t)))
    score = SequenceMatcher(None, norm(src), norm(best)).ratio()
    rows.append((kind, src, ref, best, score))
    verdict = "agrees" if best == ref else ("no reviewed match" if ref is None else f"reviewed: {ref}")
    print(f"   {kind:<8} saf:{src:<15} -> schema:{best:<26} {score:.2f}   {verdict}")
print()
for th in (1.0, 0.8, 0.6):
    prop = [r for r in rows if r[4] >= th]
    tp = sum(1 for r in prop if r[3] == r[2]); n_ref = sum(1 for r in rows if r[2] is not None)
    print(f"   threshold {th:.1f}: proposals {len(prop):>2}; correct {tp:>2}; precision {tp/len(prop) if prop else 0:.2f}; recall {tp/n_ref:.2f} (of {n_ref} reviewed mappings)")
ff = [(r[1], r[3]) for r in rows if r[4] >= 0.8 and r[3] != r[2]]
print(f"\n   confident but wrong (score >= 0.8, disagrees with the review): {ff}")
miss = [(r[1], r[2]) for r in rows if r[2] is not None and r[3] != r[2]]
print(f"   reviewed mappings the matcher never ranks first: {miss}")
