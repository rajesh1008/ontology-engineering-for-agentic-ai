"""Chapter 108 lab: coverage of the pattern-library grid is a count of filled cells.

Parses the recorded ch108_library_check output and reports filled cells, empty
desk columns, empty rows, and the one row with no lab at any desk. Saffron,
Harbour Clinic, Meridian Savings, and the investigations desk are fictional.

Run from code/lab-pack:

    .venv/bin/python labs/ch108_grid_coverage.py
"""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "ch108_grid_coverage.txt"
text = (ROOT / "outputs" / "ch108_library_check.txt").read_text()
lines=[]; P=lambda s="": (print(s), lines.append(s))
P("ch108_grid_coverage — official coverage of the library grid, from recorded ch108_library_check.txt")
# parse grid
grid_part=text.split("Grid (chapter whose lab demonstrates the row, per desk):",1)[1]
rows=[]
header=None
for line in grid_part.splitlines():
    if "Harbour" in line and "Meridian" in line:
        # header already known
        continue
    m=re.match(r"  (.+?)\s{2,}(.+)$", line)
    if not m:
        continue
    name=m.group(1).strip()
    rest=m.group(2).strip()
    # four columns: Harbour, Investigations, Meridian, Saffron — values '-' or chapter numbers
    # The file is space-padded; split on 2+ spaces still messy. Use regex tokens.
    tokens=re.findall(r"\S+", rest)
    # tokens should be 4 cells; some cells are '111,113' or '97,95'
    if len(tokens)<4:
        continue
    cells=tokens[-4:]
    rows.append((name, cells))
P(f"parsed {len(rows)} grid rows")
desks=["Harbour Clinic","Investigations","Meridian","Saffron"]
filled_by_desk=[0,0,0,0]
empty_rows=[]
for name, cells in rows:
    filled=["-" if c=="-" else c for c in cells]
    n=sum(c!="-" for c in filled)
    for i,c in enumerate(filled):
        if c!="-":
            filled_by_desk[i]+=1
    if n==0:
        empty_rows.append(name)
    P(f"  {n}/4  {name}: {dict(zip(desks,filled))}")
total_cells=len(rows)*4
filled=sum(filled_by_desk)
P(f"\nFilled cells: {filled}/{total_cells}")
for d,n in zip(desks, filled_by_desk):
    P(f"  {d}: {n}/{len(rows)} rows evidenced")
P(f"Rows with no lab at any desk: {empty_rows or 'none'}")
P("Row-level headline in the recorded check was 9/10 rows evidenced.")
P("Cell-level coverage is lower, and Harbour's column is the thinnest official coverage.")
P("The empty row stays empty: 'Community or structure graphs for retrieval, not a second master' still has no lab in this part. Do not invent a PASS to close the grid.")
OUT.write_text("\n".join(lines)+"\n")
P(f"\nwrote {OUT}")
