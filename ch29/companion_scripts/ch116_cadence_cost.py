"""Chapter 116 lab: the machine-time side of an operating cadence, from measured runs.
Recorded timings are parsed from earlier lab outputs; the in-memory drills are timed now.
Volumes (edits per week, releases per quarter) are ASSUMPTIONS, printed as such. Saffron is fictional.
Run from code/lab-pack:  python labs/ch116_cadence_cost.py
"""
import re, statistics, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "outputs"
def rec(pattern, files):
    vals = []
    for f in files:
        m = re.search(pattern, (OUT / f).read_text())
        if m: vals.append(float(m.group(1)))
    return vals

full = rec(r'"seconds": (\d+)', ["lab12_v0.4.0.txt", "lab12_v0.5.0.txt", "lab12_v0.5.0-rerun.txt", "lab12_v0.5.1-cleanup.txt",
                                  "lab12_v0.5.0-fixed.txt", "lab12_v0.5.1-cleanup-fixed.txt"])
fast = rec(r'"seconds": (\d+)', ["lab12_v0.5.0-nollm.txt", "lab12_v0.5.0-nollm-fixed.txt", "lab12_prefix_mcp_check.txt"])
extract = rec(r"extracted 16 bulletins in (\d+)s", ["lab11_extract.txt"])
graphrag = rec(r"\| (\d+)s for 20 answers", ["lab08_graphrag.txt"])
timed = {}
for s in ("ch110_cells", "ch113_restore", "ch114_export"):
    t0 = time.time(); subprocess.run([sys.executable, f"labs/{s}.py"], cwd=ROOT, capture_output=True, check=True); timed[s] = time.time() - t0

print("1. Measured unit costs on this box (CPU only, no paid API)")
print(f"   full harness, with model (Lab 12): runs {sorted(int(x) for x in full)} s -> median {statistics.median(full):.0f} s")
print(f"   fast loop, --no-llm (Lab 12):      runs {sorted(int(x) for x in fast)} s -> median {statistics.median(fast):.0f} s")
print(f"   LLM extraction, 16 bulletins (Lab 11): {extract[0]:.0f} s;  GraphRAG, 20 answers (Lab 8): {graphrag[0]:.0f} s")
for k, v in timed.items(): print(f"   {k:<34} {v:5.1f} s (timed now)")

A = {"label or shape edits per week": 10, "releases per quarter": 3, "weeks per quarter": 13}
print("\n2. Assumed volumes (change these; they are not measurements)")
for k, v in A.items(): print(f"   {k}: {v}")

F, Q = statistics.median(full), statistics.median(fast)
rows = [
    ("fast loop after each edit", A["label or shape edits per week"] * A["weeks per quarter"], Q),
    ("weekly four-cell eval (full harness + rescoring)", A["weeks per quarter"], F + timed["ch110_cells"]),
    ("release: baseline + candidate + repeat", A["releases per quarter"] * 3, F),
    ("quarterly restore drill", 1, timed["ch113_restore"]),
    ("quarterly export test", 1, timed["ch114_export"]),
    ("re-extract bulletins after a corpus change (per release)", A["releases per quarter"], extract[0]),
]
print("\n3. One quarter of the cadence, machine time")
tot = 0
for name, n, unit in rows:
    tot += n * unit; print(f"   {name:<56} {n:>4} x {unit:6.1f} s = {n * unit / 60:6.1f} min")
print(f"   {'total':<56} {'':>4}   {'':>6}   = {tot / 60:6.1f} min  ({tot / 3600:.2f} h)")
share = rows[0][1] * rows[0][2] / tot
print(f"   share spent in the fast loop: {share:.0%}")
