"""Chapter 70 worked example: a traceability matrix for the twelve steps, built from the lab pack itself.
For every competency question (Step 2) it finds the ontology terms its test query uses (Step 6), the shapes that
constrain those terms (Step 7), the data that populates them (Step 8), whether its test passes (Step 9), the agent
tools whose code uses them (Step 10) and the evaluation cases that exercise them (Step 11).
Run from code/lab-pack:  python labs/ch70_trace.py"""
import re, yaml
from rdflib import Graph, URIRef
reg = yaml.safe_load(open("pack/cqs.yaml")); lock = yaml.safe_load(open("pack/cqs.lock.yaml")) or {}
core = Graph().parse("labs/lab11/saffron-core-0.5.0.ttl")
data = Graph(); [data.parse(f) for f in ("pack/data.ttl", "pack/bulletins.ttl")]
full = core + data
shapes = open("outputs/shapes-0.4.1.ttl").read()   # the shapes the Lab 9 server enforces
mcp = open("labs/lab09/saffron_mcp.py").read()
SAF = "https://example.org/saffron#"
schema_terms = {str(s)[len(SAF):] for s in core.subjects() if str(s).startswith(SAF)}
import ast
tree = ast.parse(mcp); funcs = {f.name: ast.get_source_segment(mcp, f) for f in tree.body if isinstance(f, ast.FunctionDef)}
def is_tool(f): return any("tool" in ast.get_source_segment(mcp, d) for d in f.decorator_list)
def closure(name, seen=None):
    seen = seen or set(); seen.add(name); src = funcs[name]
    for other in funcs:
        if other not in seen and re.search(rf"\b{other}\(", src): src += closure(other, seen)
    return src
tool_src = {f.name: closure(f.name) for f in tree.body if isinstance(f, ast.FunctionDef) and is_tool(f)}
tool_src = {k: v + (shapes if "validate(" in v else "") for k, v in tool_src.items()}   # a tool that runs the shapes uses their terms
def norm(rows): return sorted({str(v).split("#")[-1] for r in rows for v in r if v is not None})

rows = []
for cq in reg["cqs"]:
    terms = sorted({t for t in re.findall(r"saf:(\w+)", cq["sparql"]) if t in schema_terms and t[0].islower()})
    in_shapes = [t for t in terms if f"saf:{t}" in shapes]
    populated = [t for t in terms if (None, URIRef(SAF + t), None) in data]
    got = norm(full.query(reg["prefix"] + cq["sparql"]))
    exp = cq["expect"] if cq["expect"] is not None else lock.get(cq["id"])
    passed = exp is not None and got == sorted(str(x) for x in exp)
    uses = lambda body, t: f"saf:{t}" in body or f"SAF.{t}" in body
    cover = {name: sum(1 for t in terms if uses(body, t)) for name, body in tool_src.items()}
    best = max(cover, key=lambda k: cover[k]) if terms else None
    tools = f"{best} uses {cover[best]}/{len(terms)}" if best and cover[best] else ""
    rows.append((cq["id"], cq["question"], terms, in_shapes, populated, passed, tools))

print(f"{'CQ':<4} {'properties':>10} {'in shapes':>9} {'in data':>8} {'test':>5}  best-covering agent tool (Lab 9 server)")
for cid, q, terms, sh, pop, ok, tools in rows:
    print(f"{cid:<4} {len(terms):>10} {len(sh):>9} {len(pop):>8} {'PASS' if ok else 'FAIL':>5}  {tools or '-'}")
print("\nGaps a reviewer should read:")
for cid, q, terms, sh, pop, ok, tools in rows:
    unshaped = [t for t in terms if t not in sh]
    if unshaped: print(f"  {cid} '{q[:60]}': properties with no shape: {unshaped}")
for cid, q, terms, sh, pop, ok, tools in rows:
    if not tools or int(tools.split(" uses ")[1].split("/")[0]) < len(terms) / 2:
        print(f"  {cid}: no tool uses even half its properties ({tools or 'none'}) -> no governed path for this question")
used_by_cq = {t for r in rows for t in r[2]}
props = sorted(t for t in schema_terms if t[0].islower())
print(f"\nReverse view: {len(props)} properties in the core; {len(used_by_cq)} are exercised by some CQ test.")
print("  never exercised by a CQ:", ", ".join(t for t in props if t not in used_by_cq))
