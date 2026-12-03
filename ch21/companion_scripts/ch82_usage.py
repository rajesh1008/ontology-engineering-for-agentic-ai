"""Chapter 82 lab: documentation indicators and a usage proxy for every term in Saffron 0.4.0 (pack/saffron-core.ttl).
Usage here is evidence from files (data, shapes, CQs, lab code), not Hammar's in-use indicators, which need people.
Saffron is fictional. Run from code/lab-pack:  python labs/ch82_usage.py
"""
import re
from collections import Counter
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, OWL
from rdflib.namespace import SKOS

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
tbox = Graph().parse(ROOT / "pack/saffron-core.ttl")
data = Graph().parse(ROOT / "pack/data.ttl"); data.parse(ROOT / "pack/bulletins.ttl")
short = lambda u: str(u).split("#")[-1]
kinds = {OWL.Class: "class", OWL.ObjectProperty: "objprop", OWL.DatatypeProperty: "dataprop"}
terms = {s: k for t, k in kinds.items() for s in tbox.subjects(RDF.type, t) if str(s).startswith(str(SAF))}

def count_in(text, t):
    n = short(t); return len(re.findall(rf"(?:saf:|SAF\.|SAF\[\"){re.escape(n)}\b", text))
shapes = (ROOT / "pack/shapes.ttl").read_text()
cqs = (ROOT / "pack/cqs.yaml").read_text()
code = "\n".join(p.read_text() for p in sorted((ROOT / "labs").glob("*.py")) if p.name != "ch82_usage.py")

rows = []
for t, k in sorted(terms.items(), key=lambda x: (x[1], str(x[0]))):
    if k == "class": inst = len(set(data.subjects(RDF.type, t))) + len({s for c in tbox.transitive_subjects(RDFS.subClassOf, t) if c != t for s in data.subjects(RDF.type, c)})
    else: inst = len(list(data.triples((None, t, None))))
    doc = dict(label=(t, RDFS.label, None) in tbox, definition=(t, SKOS.definition, None) in tbox,
               comment=(t, RDFS.comment, None) in tbox, example=(t, SKOS.example, None) in tbox)
    rows.append(dict(term=short(t), kind=k, data=inst, shapes=count_in(shapes, t), cqs=count_in(cqs, t), code=count_in(code, t), **doc))

print(f"Saffron 0.4.0: {len(rows)} terms ({Counter(r['kind'] for r in rows)})")
print("\n1. Documentation indicators (share of terms carrying each field)")
for f in ("label", "definition", "comment", "example"):
    print(f"   {f:<11} {sum(r[f] for r in rows):>3}/{len(rows)}")
print("\n2. Usage proxy per term (instances or triples in data; mentions in shapes, CQs, lab code)")
print(f"   {'term':<22}{'kind':<10}{'data':>6}{'shapes':>8}{'cqs':>5}{'code':>6}  doc")
for r in rows:
    d = "".join(c for c, f in (("L", "label"), ("D", "definition"), ("C", "comment"), ("E", "example")) if r[f])
    print(f"   {r['term']:<22}{r['kind']:<10}{r['data']:>6}{r['shapes']:>8}{r['cqs']:>5}{r['code']:>6}  {d or '-'}")
dead = [r["term"] for r in rows if r["data"] == 0 and r["shapes"] == 0 and r["cqs"] == 0 and r["code"] == 0]
code_only = [r["term"] for r in rows if r["data"] == 0 and r["code"] > 0]
undoc_hot = [r["term"] for r in rows if r["data"] >= 20 and not r["definition"]]
print(f"\n3. Findings")
print(f"   terms used nowhere (no data, shapes, CQ or lab code): {dead or 'none'}")
print(f"   terms with no data but mentioned in lab code: {code_only or 'none'}")
print(f"   heavily used terms (>=20 in data) with no skos:definition: {undoc_hot or 'none'}")
print("\n4. One property, several subject classes, disjoint value sets (a definition would have to choose)")
for t, k in sorted(terms.items(), key=lambda x: str(x[0])):
    if k != "dataprop": continue
    by = {}
    for s, o in data.subject_objects(t):
        for c in data.objects(s, RDF.type):
            if str(c).startswith(str(SAF)): by.setdefault(short(c), set()).add(str(o))
    if len(by) > 1 and all(len(v) <= 8 for v in by.values()):
        vals = list(by.values())
        if not set.intersection(*vals):
            print(f"   {short(t)}: " + "; ".join(f"{c} {sorted(v)}" for c, v in sorted(by.items())))
