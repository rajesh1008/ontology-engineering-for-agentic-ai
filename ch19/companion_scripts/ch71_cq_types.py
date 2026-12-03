"""Chapter 71 lab: which of the nine competency-question types does the pack's CQ suite actually cover?
Detects each type from SPARQL features. Saffron is fictional. Run from code/lab-pack:  python labs/ch71_cq_types.py"""
import re, yaml
from pathlib import Path
from rdflib import Graph
from rdflib.plugins.sparql import prepareQuery
ROOT = Path(__file__).resolve().parents[1]; P = ROOT / "pack"
REG = yaml.safe_load((P / "cqs.yaml").read_text())
EXTRA = yaml.safe_load((ROOT / "labs/ch72/extra_cqs.yaml").read_text())["cqs"]
G = Graph(); [G.parse(P / f) for f in ("saffron-core.ttl", "data.ttl", "bulletins.ttl")]
def types(q):
    t = set(); body = q
    if re.search(r"FILTER\s*\(.*(xsd:date|\?d\b|\?f\s*<=)", body, re.S) or "VALUES ?d" in body: t.add("Temporal")
    if re.search(r"GROUP BY|COUNT\(|HAVING", body): t.add("Aggregate")
    if re.search(r"skos:(altLabel|prefLabel|definition|notation)", body): t.add("Definition")
    if re.search(r"\ba saf:\w+", body) and not ("Temporal" in t): t.add("Type filter")
    triples = len(re.findall(r"saf:\w+\s+\?|saf:\w+/saf:|;\s*saf:", body))
    if "/" in re.sub(r"<[^>]*>|\"[^\"]*\"", "", body) or triples >= 4: t.add("Path")
    if not t or triples <= 2: t.add("Lookup / Relationship")
    return t
ALL = ["Lookup / Relationship", "Path", "Type filter", "Classification (by inference)", "Definition", "Aggregate", "Temporal", "Constraint", "Action"]
rows = []
for c in REG["cqs"] + EXTRA:
    q = REG["prefix"] + c["sparql"]; prepareQuery(q)
    n = len(list(G.query(q)))
    rows.append((c["id"], sorted(types(c["sparql"])), n, c["question"][:70]))
for r in rows: print(f"   {r[0]:<5} rows={r[2]:<3} {', '.join(r[1]):<42} {r[3]}")
cov = {t: [r[0] for r in rows if t in r[1]] for t in ALL}
print("\nCoverage by type (original 8 + Chapter 72's 3):")
for t in ALL: print(f"   {t:<22} {cov[t] or 'NONE'}")
print("\nNote: Constraint and Action questions cannot be SELECT queries; they need SHACL (shapes.ttl) and a tool contract.")
import subprocess
shp = (P / "shapes.ttl").read_text()
print(f"   shapes in pack/shapes.ttl: {len(re.findall(r'a sh:NodeShape', shp))}; sh:sparql constraints: {shp.count('sh:sparql')}")
