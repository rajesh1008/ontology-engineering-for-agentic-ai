"""Chapter 61: read the 2004 survey's Table 3.12 as data.
Scores each method, finds activities no method describes, and finds the smallest set of methods that together
describe (D or DD) as many activities as possible.  Run from code/lab-pack:  python labs/ch61_coverage.py"""
import csv, itertools
rows = [r for r in csv.DictReader(l for l in open("labs/ch61/gp2004-table-3-12.csv") if not l.startswith("#"))]
methods = [k for k in rows[0] if k not in ("group", "activity")]
W = {"DD": 3, "D": 2, "P": 1, "NP": 0}
print(f"{len(rows)} activities x {len(methods)} methods\n")
print(f"{'method':16} {'DD':>3} {'D':>3} {'P':>3} {'NP':>3}  score (DD=3, D=2, P=1)")
for m in sorted(methods, key=lambda m: -sum(W[r[m]] for r in rows)):
    c = {k: sum(r[m] == k for r in rows) for k in W}
    print(f"{m:16} {c['DD']:3} {c['D']:3} {c['P']:3} {c['NP']:3}  {sum(W[r[m]] for r in rows)}")
print("\nActivities that no method describes (best value anywhere is P or NP):")
for r in rows:
    best = max((r[m] for m in methods), key=W.get)
    if W[best] < 2: print(f"  {r['group']:16} {r['activity']:26} best: {best}  ({', '.join(m for m in methods if r[m] == best) or '-'})")
described = lambda ms: {r["activity"] for r in rows if any(W[r[m]] >= 2 for m in ms)}
target = described(methods)
print(f"\nActivities described by at least one method: {len(target)} of {len(rows)}")
for k in range(1, len(methods) + 1):
    best = [c for c in itertools.combinations(methods, k) if described(c) == target]
    if best:
        print(f"Smallest combination(s) that describe all {len(target)}: {[' + '.join(c) for c in best]}")
        break
for pair in [("METHONTOLOGY",), ("Grüninger & Fox",), ("On-To-Knowledge",)]:
    print(f"  {pair[0]:16} alone describes {len(described(pair)):2}: missing {sorted(target - described(pair))}")
