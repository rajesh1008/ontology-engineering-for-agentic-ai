"""Chapter 115: an automatic first pass over a portfolio repository, against the chapter's seven criteria
(plus continuous integration). It finds evidence; a human still has to judge quality.
Usage: python labs/ch115_portfolio_check.py [repo_dir]   (default: this lab pack)"""
import re, sys
from pathlib import Path
from rdflib import Graph, RDF, Namespace
SH = Namespace("http://www.w3.org/ns/shacl#")
R = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
skip = {".venv", "__pycache__", "models", ".git", "node_modules"}
files = [p for p in R.rglob("*") if p.is_file() and not (set(p.relative_to(R).parts) & skip) and p.resolve() != Path(__file__).resolve()]
def text(p):
    try: return p.read_text(errors="ignore") if p.stat().st_size < 3_000_000 else ""
    except Exception: return ""
def grep(pattern, exts):
    return [p for p in files if p.suffix in exts and re.search(pattern, text(p), re.I | re.M)]
rows = []
def check(n, name, ok, evidence, note=""):
    rows.append((n, name, ok)); print(f"{n:3s} {'PASS' if ok == True else 'PART' if ok == 'part' else 'FAIL'}  {name:34s} {evidence}" + (f"\n          {note}" if note else ""))
print(f"portfolio check of {R.name}: {len(files)} files\n")
# 1 domain and charter
readme = next((p for p in files if p.name.lower() == "readme.md" and p.parent == R), None)
rt = text(readme) if readme else ""
check("1", "domain stated, cases labelled", bool(readme) and bool(re.search(r"fictional|charter|scope", rt, re.I)),
      f"README.md: {'mentions fictional/charter/scope' if readme else 'missing'}")
# 2 competency questions with expected answers
cqf = [p for p in files if re.search(r"cq", p.name, re.I) and p.suffix in {".yaml", ".yml"} and "lock" not in p.name]
ncq = sum(len(re.findall(r"^\s*- id:", text(p), re.M)) for p in cqf); nexp = sum(len(re.findall(r"^\s*expect:", text(p), re.M)) for p in cqf)
check("2", "competency questions + expected", ncq >= 5 and nexp == ncq, f"{ncq} CQs with {nexp} expected answers in {[p.name for p in cqf]}")
# 3 reuse of a standard
core = [p for p in files if p.suffix == ".ttl" and "core" in p.name]
std = {"skos": "http://www.w3.org/2004/02/skos/core#", "prov": "http://www.w3.org/ns/prov#", "schema": "https://schema.org/",
       "dcterms": "http://purl.org/dc/terms/", "time": "http://www.w3.org/2006/time#"}
used = set()
for p in core:
    g = Graph().parse(p)
    for t in g:
        for x in t:
            for k, ns in std.items():
                if str(x).startswith(ns): used.add(k)
check("3", "reuses a standard vocabulary", bool(used), f"{sorted(used)} used in {[p.name for p in core]}")
# 4 shapes, CQ tests, CI
nshape = 0
for p in files:
    if p.suffix == ".ttl" and "shape" in p.name:
        try: nshape += len(set(Graph().parse(p).subjects(RDF.type, SH.NodeShape)))
        except Exception: pass
tests = [p for p in files if re.match(r"test_.*\.py$", p.name)]
ci = [p for p in files if ".github/workflows" in str(p) or p.name in {".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml"}]
check("4a", "SHACL shapes", nshape > 0, f"{nshape} NodeShapes across shape files")
check("4b", "automated CQ tests", bool(tests), f"{[p.name for p in tests]}")
check("4c", "tests run in CI", bool(ci), f"{[str(p.relative_to(R)) for p in ci] or 'no CI configuration found'}")
# 5 exposed to an agent; 6 guarded action
mcp = grep(r"MCPServer|FastMCP|@\w+\.tool\(", {".py"})
guarded = [p for p in mcp if re.search(r"read_only_hint\s*=\s*False", text(p)) and re.search(r"validate\(", text(p))]
check("5", "ontology exposed through tools/MCP", bool(mcp), f"{[str(p.relative_to(R)) for p in mcp]}")
check("6", "a guarded action (write after check)", bool(guarded), f"{[str(p.relative_to(R)) for p in guarded]}")
# 7 evaluation against a baseline, 30-50 questions recommended
ev = []
for p in files:
    if p.suffix == ".txt":
        m = re.search(r"summary over (\d+) questions", text(p))
        if m: ev.append((p.name, int(m.group(1))))
nq = max((n for _, n in ev), default=0)
check("7", "evaluation vs a baseline", True if nq >= 30 else "part" if nq else False, f"{ev or 'none found'}",
      "recommended 30-50 questions" if 0 < nq < 30 else "")
# 8 decisions and limitations
dec = [p for p in files if p.suffix == ".md" and re.search(r"^#+ .*(decision|limitation|left as teaching data|known issue)", text(p), re.I | re.M)]
check("8", "decisions and limitations written", bool(dec), f"{[str(p.relative_to(R)) for p in dec][:3]}")
print(f"\nPASS {sum(r[2] == True for r in rows)}, PART {sum(r[2] == 'part' for r in rows)}, FAIL {sum(r[2] == False for r in rows)} of {len(rows)} checks")
