"""Chapter 110 lab: a real four-cell table from Lab 8's twenty answers.
Reads outputs/lab08_graphrag.txt (no model is called) and joins each answer to
its gold: the governing bulletin (retrieval) and the content check (agent).
Saffron is fictional. Run from code/lab-pack:  python labs/ch110_cells.py
"""
import re
from collections import Counter
from pathlib import Path
from rdflib import Graph, Namespace

ROOT = Path(__file__).resolve().parents[1]
txt = (ROOT / "outputs/lab08_graphrag.txt").read_text()
SAF = Namespace("https://example.org/saffron#")
B = Graph(); B.parse(ROOT / "pack/bulletins.ttl"); B.parse(ROOT / "pack/data.ttl")

GOLD = {"Q1": "SB-11", "Q2": "SB-12", "Q3": "SB-02", "Q4": "SB-10", "Q5": "SB-08"}      # 'cite' in lab08's QUESTIONS
MODEL = {"Q1": SAF.GH200, "Q2": SAF.OvenChef60, "Q3": SAF.AquaWave7}                      # the appliance each question is about

def forbidden(q):
    """Bulletins that must not be in the context: superseded ones, and ones tied to another model."""
    out = set()
    for b in B.subjects(SAF.name, None):
        n = str(B.value(b, SAF.name))
        if not n.startswith("SB-"): continue
        if str(B.value(b, SAF.status)) == "superseded": out.add(n)
        models = set(B.objects(b, SAF.appliesToModel))
        if q in MODEL and models and MODEL[q] not in models: out.add(n)
    return out

rows = re.findall(r"^\s+(Q\d) \[(\w+)\s*\] content=(PASS|FAIL) cites=\[(.*?)\](?: ctx=\[(.*?)\])?", txt, re.M)
assert len(rows) == 20, len(rows)
cells, jobs = {}, []
for q, design, content, cites, ctx in rows:
    if design == "none": continue                                   # no retrieval, so no retrieval column
    ctx = re.findall(r"SB-\d\d", ctx)
    r_ok = GOLD[q] in ctx; a_ok = content == "PASS"
    leak = sorted(set(ctx) & forbidden(q))
    cells.setdefault(design, Counter())[(r_ok, a_ok)] += 1
    jobs.append((q, design, r_ok, a_ok, leak, ctx))

print("Four cells per design (5 questions each; retrieval pass = governing bulletin in the context)")
for d, c in cells.items():
    print(f"  {d:<8} R+A+ {c[(True, True)]}   R+A- {c[(True, False)]}   R-A+ {c[(False, True)]}   R-A- {c[(False, False)]}")
tot = sum(cells.values(), Counter())
print(f"  {'all':<8} R+A+ {tot[(True, True)]}   R+A- {tot[(True, False)]}   R-A+ {tot[(False, True)]}   R-A- {tot[(False, False)]}")

print("\nThe second cell, by name (retrieval pass, agent fail):")
for q, d, r, a, leak, ctx in jobs:
    if r and not a: print(f"  {q} {d:<8} ctx={ctx}" + (f"  forbidden in context: {leak}" if leak else ""))
print("\nThe third cell, by name (retrieval fail, agent pass):")
for q, d, r, a, leak, ctx in jobs:
    if a and not r: print(f"  {q} {d:<8} ctx={ctx}" + (f"  forbidden in context: {leak}" if leak else ""))
print("\nForbidden documents in the context (superseded, or another model's bulletin):")
for q, d, r, a, leak, ctx in jobs:
    if leak: print(f"  {q} {d:<8} {leak}  agent {'PASS' if a else 'FAIL'}")
print("\nRetrieval-only dashboard (share of answers with the governing bulletin in context):",
      {d: f"{c[(True, True)] + c[(True, False)]}/5" for d, c in cells.items()})
print("Agent pass:", {d: f"{c[(True, True)] + c[(False, True)]}/5" for d, c in cells.items()})
