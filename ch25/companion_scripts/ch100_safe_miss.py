"""Chapter 100 lab: the safer Harbour method is not free of misses.

Parses the recorded Lab ch100_obir output and reports, per query, whether
combined+negation (harmful@3 = 0) still missed a relevant leaflet, and whether
+broader (harmful@3 = 2) retrieved it. Harbour Clinic is fictional.

Run from code/lab-pack:

    .venv/bin/python labs/ch100_safe_miss.py
"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "ch100_safe_miss.txt"
text = (ROOT / "outputs" / "ch100_obir.txt").read_text()
lines=[]; P=lambda s="": (print(s), lines.append(s))
P("ch100_safe_miss — combined+negation misses vs +broader harms, from recorded ch100_obir.txt")
# methods summary
P("\nRecorded method headlines:")
for m in re.finditer(r"^   (\+?\S[^\n]*?)\s+(\d\.\d\d)\s+(\d\.\d\d)\s+(\d+)\s*$", text, re.M):
    P(f"  {m.group(1).strip():<22} R@3={m.group(2)} MRR={m.group(3)} harmful@3={m.group(4)}")

# per-query blocks
blocks = re.split(r"\n   Q(\d) ", text)
# first chunk is preamble
queries=[]
rest=text.split("Step 3 - top 3 per query",1)[1]
pat=re.compile(
    r"Q(\d) '([^']+)'  relevant (\[[^\]]+\])\n"
    r"(?:      ([^\n]+)\n)+"
)
# line-wise parse
cur=None
for line in rest.splitlines():
    m=re.match(r"\s*Q(\d) '([^']+)'  relevant (\[[^\]]+\])", line)
    if m:
        cur={"q":m.group(1),"text":m.group(2),"relevant":eval(m.group(3)),"methods":{}}
        queries.append(cur)
        continue
    m=re.match(r"\s{6}(\S.*?)\s+(\[[^\]]+\])\s*$", line)
    if m and cur is not None:
        cur["methods"][m.group(1).strip()]=eval(m.group(2))
P(f"\nparsed {len(queries)} queries")
P(f"{'Q':<4}{'relevant':<22}{'safe top-3':<22}{'safe hits':<10}{'missed':<18}{'broader hits':<10}{'broader extra':<16}")
safe_miss=0
broader_harm_rows=0
for qu in queries:
    safe=qu["methods"].get("combined+negation",[])
    broad=qu["methods"].get("+broader",[])
    rel=qu["relevant"]
    safe_hit=[x for x in safe if x in rel]
    missed=[x for x in rel if x not in safe]
    broad_hit=[x for x in broad if x in rel]
    # extra = retrieved but not relevant (not necessarily 'harmful'; harmful is a labelled subset)
    extra=[x for x in broad if x not in rel]
    if missed:
        safe_miss += 1
    P(f"Q{qu['q']:<3}{str(rel):<22}{str(safe):<22}{len(safe_hit):<10}{str(missed):<18}{len(broad_hit):<10}{str(extra):<16}")
P(f"\nQueries where combined+negation (harmful@3=0) missed at least one relevant leaflet: {safe_miss}/{len(queries)}")
# Q8 specifically
q8=next(q for q in queries if q["q"]=="8")
P(f"Q8 '{q8['text']}': relevant {q8['relevant']}; combined+negation {q8['methods'].get('combined+negation')}; keyword {q8['methods'].get('keyword')}; +broader {q8['methods'].get('+broader')}")
P("Q8's relevant leaflet L01 is absent from the safer method's top 3 (L02, L13, L14). The safer headline (harmful@3=0, R@3=0.88) hides a miss on the heart-disease exercise query.")
# Q1 broader dropped L01 and L14?
q1=next(q for q in queries if q["q"]=="1")
P(f"Q1 '{q1['text']}': relevant {q1['relevant']}; +broader {q1['methods'].get('+broader')} (misses both relevant leaflets); combined+negation {q1['methods'].get('combined+negation')}")
OUT.write_text("\n".join(lines)+"\n")
P(f"\nwrote {OUT}")
