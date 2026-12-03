"""Chapter 108 lab: check that every row of the pattern library is backed by a real lab output.
Run from code/lab-pack:  python labs/ch108_library_check.py
"""
import yaml
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
lib = yaml.safe_load(open(ROOT / "labs/ch108/library.yaml"))
desks = sorted({e["desk"] for r in lib["rows"] for e in r["evidence"]})
grid = defaultdict(dict); ok_all = True
print("Row-by-row evidence check (each line must appear verbatim in the named output file)")
for r in lib["rows"]:
    print(f"\n  {r['pattern']}")
    if not r["evidence"]: print("     NO EVIDENCE: taught in prose only; no lab in this part demonstrates it"); continue
    for e in r["evidence"]:
        f = ROOT / "outputs" / e["file"]
        hit = f.exists() and e["line"] in f.read_text()
        ok_all &= hit; grid[r["pattern"]].setdefault(e["desk"], []).append(str(e["chapter"]) if hit else "MISSING")
        print(f"     {'PASS' if hit else 'FAIL'}  {e['desk']:<15} ch{e['chapter']:<4} {e['file']}: {e['line']!r}")
print("\nGrid (chapter whose lab demonstrates the row, per desk):")
print("  " + " " * 58 + "".join(f"{d[:14]:>15}" for d in desks))
for r in lib["rows"]:
    print(f"  {r['pattern'][:58]:<58}" + "".join(f"{','.join(grid[r['pattern']].get(d, ['-'])):>15}" for d in desks))
n_rows = len(lib["rows"]); n_ev = sum(1 for r in lib["rows"] if r["evidence"])
print(f"\nrows with lab evidence: {n_rows and n_ev}/{n_rows}; all evidence lines found: {ok_all}")
