"""Chapter 84 lab: the lab pack's data lineage as a graph. Which script reads which file, which outputs it writes,
and what must be regenerated when a pack file changes. Run from code/lab-pack:  python labs/ch84_data_lineage.py"""
import re
from collections import defaultdict
from graphlib import TopologicalSorter, CycleError
from pathlib import Path
from rdflib import Graph, Namespace, RDF, Literal
ROOT = Path(__file__).resolve().parents[1]
L = Namespace("https://example.org/lineage#")
G = Graph(); G.bind("l", L)
key = lambda s: re.sub(r"[^A-Za-z0-9_]", "_", s)
FILE = re.compile(r"""["'](?:\.\./)?((?:pack|labs|outputs)/[A-Za-z0-9_./-]+\.(?:ttl|yaml|txt|owl|csv|md|pgn|jsonld|json))["']""")
PART = re.compile(r"""(?:ROOT|P)\s*/\s*["']([A-Za-z0-9_./-]+)["']|\(\s*["']([A-Za-z0-9_.-]+\.ttl)["']\s*(?:,|\))""")
scripts = sorted(p for p in (ROOT / "labs").glob("*.py") if p.name not in ("llm_common.py", "neo_common.py"))
for p in scripts:
    src = p.read_text(); s = L[key(p.stem)]
    G.add((s, RDF.type, L.Script)); G.add((s, L.name, Literal(p.stem)))
    refs = set(FILE.findall(src))
    for a, b in PART.findall(src):
        x = a or b
        if x.endswith((".ttl", ".yaml", ".txt", ".owl")):
            if not x.startswith(("pack/", "labs/", "outputs/")):
                x = ("pack/" + x) if (ROOT / "pack" / x).exists() else ("outputs/" + x if (ROOT / "outputs" / x).exists() else x)
            refs.add(x)
    for r in refs:
        if r.startswith("outputs/") and re.search(rf"""(serialize\([^)]*{re.escape(Path(r).name)}|{re.escape(Path(r).name)}["']\s*,\s*["']w|{re.escape(Path(r).name)}["']\)\.write_text)""", src):
            G.add((s, L.writes, L[key(r)]))
        else:
            G.add((s, L.reads, L[key(r)]))
        G.add((L[key(r)], L.path, Literal(r)))
    # dependencies inherited from helper modules, and output files named inside YAML inputs
    helpers = {"llm_common": ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"], "neo_common": ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]}
    for h, fs in helpers.items():
        if re.search(rf"(from|import)\s+{h}\b", src):
            for r in fs: G.add((s, L.reads, L[key(r)])); G.add((L[key(r)], L.path, Literal(r))); G.add((s, L.viaHelper, Literal(h)))
    for r in list(refs):
        if r.endswith(".yaml") and (ROOT / r).exists():
            for o in set(re.findall(r"\b([A-Za-z0-9_]+\.txt)\b", (ROOT / r).read_text())):
                if (ROOT / "outputs" / o).exists():
                    G.add((s, L.reads, L[key("outputs/" + o)])); G.add((L[key("outputs/" + o)], L.path, Literal("outputs/" + o)))
    out = ROOT / "outputs" / f"{p.stem}.txt"
    if out.exists(): G.add((s, L.writes, L[key(f"outputs/{p.stem}.txt")])); G.add((L[key(f"outputs/{p.stem}.txt")], L.path, Literal(f"outputs/{p.stem}.txt")))
path = lambda n: str(G.value(n, L.path))
print(f"1. {len(scripts)} lab scripts; {len(set(G.objects(None, L.reads)))} files read; {len(set(G.objects(None, L.writes)))} outputs written")
readers = defaultdict(set)
for s, f in G.subject_objects(L.reads): readers[path(f)].add(str(G.value(s, L.name)))
print("   most-read inputs: " + "; ".join(f"{f} ({len(v)})" for f, v in sorted(readers.items(), key=lambda x: -len(x[1]))[:6]))
print("\n2. Scripts that read another script's output (chained labs)")
chain = defaultdict(set)
for s, f in G.subject_objects(L.reads):
    for w in G.subjects(L.writes, f):
        if w != s: chain[str(G.value(s, L.name))].add(str(G.value(w, L.name)))
for k in sorted(chain): print(f"   {k:<22} <- {sorted(chain[k])}")
print("\n3. Impact: pack/data.ttl changes. Outputs to regenerate, in a safe order")
deps = {k: v for k, v in chain.items()}
direct = sorted(readers.get("pack/data.ttl", set()))
affected = set(direct); frontier = set(direct)
while frontier:
    nxt = {k for k, v in chain.items() if v & frontier} - affected; affected |= nxt; frontier = nxt
try:
    order = [x for x in TopologicalSorter({k: chain.get(k, set()) & affected for k in affected}).static_order() if x in affected]
    print(f"   read data.ttl directly: {len(direct)}; affected through chains: {len(affected) - len(direct)}; total {len(affected)} of {len(scripts)}")
    later = [x for x in order if x not in direct]
    print(f"   chained scripts, which must run after their sources: {later}")
except CycleError as e:
    print(f"   cycle: {e.args[1]}")
print("\n4. Outputs that no script writes but some script reads (hand-made or stale inputs)")
written = {path(o) for o in G.objects(None, L.writes)}
orph = sorted(f for f in readers if f.startswith("outputs/") and f not in written)
print(f"   {orph or 'none'}")
