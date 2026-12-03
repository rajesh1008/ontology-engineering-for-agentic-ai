"""Chapter 87: is the generated pack reproducible, and which book facts depend on the seed?
Runs tools/make_pack.py in a scratch copy with the shipped seed and 19 others; never touches pack/."""
import re, shutil, subprocess, sys, tempfile, hashlib, warnings, yaml
from pathlib import Path
from rdflib import Graph
from rdflib.compare import isomorphic
from pyshacl import validate
warnings.filterwarnings("ignore")
ROOT = Path(".").resolve()
src = (ROOT / "tools/make_pack.py").read_text()
reg = yaml.safe_load(open("pack/cqs.yaml"))
lock = yaml.safe_load(open("pack/cqs.lock.yaml")) if (ROOT / "pack/cqs.lock.yaml").exists() else {}
core = Graph().parse("pack/saffron-core.ttl"); bull = Graph().parse("pack/bulletins.ttl")
shapes = Graph().parse("pack/shapes.ttl")
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]

def build(seed):
    tmp = Path(tempfile.mkdtemp()); (tmp / "tools").mkdir(); (tmp / "pack" / "sources").mkdir(parents=True)
    (tmp / "tools/make_pack.py").write_text(src.replace("random.seed(20261128)", f"random.seed({seed})"))
    subprocess.run([sys.executable, "tools/make_pack.py"], cwd=tmp, check=True, capture_output=True)
    return tmp / "pack/data.ttl"

def answers(data):
    g = Graph(); g += core; g += bull; g.parse(data)
    res = {}
    for cq in reg["cqs"]:
        rows = g.query(reg["prefix"] + cq["sparql"])
        res[cq["id"]] = sorted(str(r[0]) for r in rows)
    extra = g.query(reg["prefix"] + """SELECT (COUNT(?t) AS ?n) WHERE { ?t a saf:ServiceTicket ; saf:status "open" }""")
    res["open tickets"] = [str(next(iter(extra))[0])]
    conforms = validate(g, shacl_graph=shapes, advanced=True)[0]
    res["SHACL conforms"] = [str(conforms)]
    return res

print("1. Reproducibility with the shipped seed 20261128")
a = build(20261128); b = build(20261128)
print(f"   shipped data.ttl sha {sha('pack/data.ttl')}; rebuild 1 {sha(a)}; rebuild 2 {sha(b)}")
print("   byte-identical to shipped:", a.read_bytes() == Path("pack/data.ttl").read_bytes(),
      "| isomorphic:", isomorphic(Graph().parse(a), Graph().parse("pack/data.ttl")))

seeds = [20261128] + list(range(1, 20))
runs = {s: answers(build(s) if s != 20261128 else a) for s in seeds}
base = runs[20261128]
print("\n2. Answers across 20 seeds (shipped seed vs 19 others)")
for k in base:
    vals = [tuple(runs[s][k]) for s in seeds]
    distinct = len(set(vals))
    show = ", ".join(base[k][:4]) + (" ..." if len(base[k]) > 4 else "")
    tag = "seed-invariant" if distinct == 1 else f"{distinct} distinct answers"
    extra = ""
    if k in ("CQ4", "open tickets", "CQ8"):
        sizes = [len(runs[s][k]) if k != "open tickets" else int(runs[s][k][0]) for s in seeds]
        extra = f"  sizes {min(sizes)}..{max(sizes)}"
    print(f"   {k:15s} {tag:22s} shipped: [{show}] (n={len(base[k])}){extra}")
fails = [s for s in seeds if runs[s]["SHACL conforms"] != ["True"]]
print("\n3. Seeds whose data fails the shipped shapes:", fails or "none")

def violations(data):
    g = Graph(); g += core; g += bull; g.parse(data)
    rep = validate(g, shacl_graph=shapes, advanced=True)[1]
    q = """PREFIX sh: <http://www.w3.org/ns/shacl#>
    SELECT ?f ?p ?c WHERE { ?r a sh:ValidationResult ; sh:focusNode ?f ; sh:sourceConstraintComponent ?c . OPTIONAL { ?r sh:resultPath ?p } }"""
    return sorted({(str(f).split("#")[-1], str(p).split("#")[-1] if p else "-", str(c).split("#")[-1]) for f, p, c in rep.query(q)})
print("\n4. What fails, shipped seed, and how many seeds share each violation")
per = {s: set(violations(build(s) if s != 20261128 else a)) for s in seeds}
for v in sorted(per[20261128]):
    print(f"   {v[0]:14s} {v[1]:14s} {v[2]:28s} in {sum(v in per[s] for s in seeds)}/20 seeds")
others = sorted({v for s in seeds for v in per[s]} - per[20261128])
print(f"   violations seen only under other seeds: {len(others)}", ("e.g. " + str(others[:3])) if others else "")

print("\n5. Where the extra violations come from")
cnt = lambda p, q: int(next(iter(Graph().parse(p).query("PREFIX saf: <https://example.org/saffron#> " + q)))[0])
for s in seeds:
    if per[s] - per[20261128]:
        p = build(s); sp = "pack/data.ttl"
        qa = 'SELECT (COUNT(DISTINCT ?a) AS ?n) WHERE { ?a a saf:Appliance }'; qw = 'SELECT (COUNT(DISTINCT ?w) AS ?n) WHERE { ?a saf:coveredBy ?w }'
        shared = Graph().parse(p).query("PREFIX saf: <https://example.org/saffron#> SELECT ?w (GROUP_CONCAT(STRAFTER(STR(?a),'#');separator=' + ') AS ?as) WHERE { ?a saf:coveredBy ?w } GROUP BY ?w HAVING (COUNT(?a) > 1)")
        for w, as_ in shared: print(f"   seed {s}: {str(w).split('#')[-1]} is shared by {as_}")
        print(f"   seed {s}: appliances {cnt(p, 'SELECT (COUNT(DISTINCT ?a) AS ?n) WHERE { ?a a saf:Appliance }')}, "
              f"warranties {cnt(p, 'SELECT (COUNT(DISTINCT ?w) AS ?n) WHERE { ?a saf:coveredBy ?w }')} (shipped: {cnt(sp, qa)} and {cnt(sp, qw)})")
n = len(re.findall(r'"unit_', src)) ; gen = 31 - 4
from math import prod
pcol = 1 - prod((9000 - i) / 9000 for i in range(gen))
print(f"   {gen} generated serials drawn from 9000 four-digit numbers: P(at least one collision) = {pcol:.1%} per seed")
