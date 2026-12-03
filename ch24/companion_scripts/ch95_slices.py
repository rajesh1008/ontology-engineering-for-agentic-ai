"""Chapter 95 lab: three official slices on Lab 8's recorded answers.

Content PASS, a citation, and a guard verdict are different official results.
Saffron is fictional. Run from code/lab-pack:

    .venv/bin/python labs/ch95_slices.py
"""
import re
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "ch95_slices.txt"
text = (ROOT / "outputs" / "lab08_graphrag.txt").read_text()
pat = re.compile(
    r"Q(\d) \[(\w+)\s*\] content=(PASS|FAIL) cites=(\[[^\]]*\])(?: ctx=(\[[^\]]*\]))?"
)
rows = [m.groups() for m in pat.finditer(text)]
lines=[]
def P(s=""):
    print(s); lines.append(s)
P("ch95_slices — content, citation, and guard verdict on Lab 8 recorded answers")
P(f"parsed {len(rows)} mode-rows from lab08_graphrag.txt")
# also capture OVERRIDDEN / verdict lines that follow guarded rows
verdicts = {}
for m in re.finditer(r"Q(\d) \[guarded\][\s\S]*?verdict: ([^\n|]+)\|? ?([^\n]*)", text):
    verdicts[m.group(1)] = (m.group(2).strip(), m.group(3).strip())
    P(f"  Q{m.group(1)} guarded verdict={m.group(2).strip()!r} {m.group(3).strip()}")

P("\nPer question and mode:")
P(f"{'Q':<4}{'mode':<10}{'content':<8}{'has cite':<10}{'n_cites':<8}{'n_ctx':<8}")
slices = defaultdict(lambda: defaultdict(int))
cite_without_content = []
content_without_cite = []
for q, mode, content, cites, ctx in rows:
    cites_l = eval(cites)
    ctx_l = eval(ctx) if ctx else []
    has = bool(cites_l)
    P(f"Q{q:<3}{mode:<10}{content:<8}{str(has):<10}{len(cites_l):<8}{len(ctx_l):<8}")
    slices[mode]["n"] += 1
    slices[mode]["content_pass"] += content=="PASS"
    slices[mode]["cited"] += has
    slices[mode]["both"] += (content=="PASS" and has)
    if content=="PASS" and not has:
        content_without_cite.append((q, mode, ctx_l))
    if content=="FAIL" and has:
        cite_without_content.append((q, mode, cites_l))
P("\nSlice totals by mode (5 questions each):")
P(f"{'mode':<10}{'content PASS':>14}{'with citation':>16}{'PASS and cited':>16}")
for mode in ("none","text","graph","guarded"):
    s=slices[mode]
    P(f"{mode:<10}{s['content_pass']:>14}{s['cited']:>16}{s['both']:>16}")
P("\nContent PASS without a citation (fluent official-looking answers that cannot be replayed as citations):")
for q,mode,ctx in content_without_cite:
    P(f"  Q{q} {mode}: ctx={ctx}")
P("\nCitation present but content FAIL:")
for q,mode,c in cite_without_content:
    P(f"  Q{q} {mode}: cites={c}")
# Q2 override
P("\nQ2 guarded is a PASS only because the graph overrode a drafted 'yes' (part P-IG-200 does not fit OvenChef 60).")
P("Q3 guarded is a FAIL with a citation of SB-02 and verdict 'unknown | no graph rule applies'.")
P("A content-only headline (guarded 4/5) hides the Q3 citation-without-content-pass and the five content-PASS rows that still have no citation.")
OUT.write_text("\n".join(lines)+"\n")
P(f"\nwrote {OUT}")
