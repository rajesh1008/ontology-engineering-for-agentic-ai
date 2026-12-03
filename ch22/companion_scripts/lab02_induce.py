"""Lab 2, Part E: induce candidate shapes from the data, then sort them into generator rules and sample accidents
by re-checking each candidate on 19 other seeds of tools/make_pack.py (scratch copies; pack/ is not touched)."""
import subprocess, sys, tempfile, warnings
from collections import defaultdict
from pathlib import Path
from rdflib import Graph, RDF, Literal, URIRef, Namespace
warnings.filterwarnings("ignore")
SAF = "https://example.org/saffron#"; SH = Namespace("http://www.w3.org/ns/shacl#")
loc = lambda u: str(u).split("#")[-1]
src = Path("tools/make_pack.py").read_text()
def build(seed):
    tmp = Path(tempfile.mkdtemp()); (tmp / "tools").mkdir(); (tmp / "pack/sources").mkdir(parents=True)
    (tmp / "tools/make_pack.py").write_text(src.replace("random.seed(20261128)", f"random.seed({seed})"))
    subprocess.run([sys.executable, "tools/make_pack.py"], cwd=tmp, check=True, capture_output=True)
    return Graph().parse(tmp / "pack/data.ttl")

def profile(g):
    """candidate constraints (class, property, kind, value) that hold for every instance in g"""
    cands = set()
    for c in set(g.objects(None, RDF.type)):
        if not str(c).startswith(SAF): continue
        inst = set(g.subjects(RDF.type, c)); props = {p for s in inst for p in g.predicates(s) if p != RDF.type}
        for p in props:
            vals = {s: list(g.objects(s, p)) for s in inst}
            if all(vals[s] for s in inst): cands.add((c, p, "minCount", 1))
            if all(len(v) <= 1 for v in vals.values()): cands.add((c, p, "maxCount", 1))
            objs = [o for v in vals.values() for o in v]
            if objs and all(isinstance(o, Literal) for o in objs):
                dts = {o.datatype for o in objs}
                if len(dts) == 1: cands.add((c, p, "datatype", loc(next(iter(dts))) if next(iter(dts)) else "plain"))
                lex = {str(o) for o in objs}
                if len(lex) <= 4 and len(objs) >= 5: cands.add((c, p, "in", tuple(sorted(lex))))
            elif objs and all(isinstance(o, URIRef) for o in objs):
                cl = [set(g.objects(o, RDF.type)) for o in objs]
                common = set.intersection(*cl) if cl else set()
                for k in common: cands.add((c, p, "class", loc(k)))
    return cands

shipped = Graph().parse("pack/data.ttl")
base = profile(shipped)
others = [profile(build(s)) for s in range(1, 20)]
stable = {c for c in base if all(c in o for o in others)}
# what the hand-written shapes (pack + Lab 2 additions) already say, by (targetClass, path, kind)
hand = Graph().parse("pack/shapes.ttl")
if Path("outputs/shapes-0.4.1.ttl").exists(): hand.parse("outputs/shapes-0.4.1.ttl")
said = set()
for ns in hand.subjects(SH.targetClass, None):
    for tc in hand.objects(ns, SH.targetClass):
        for ps in hand.objects(ns, SH.property):
            path = hand.value(ps, SH.path)
            for k in ("minCount", "maxCount", "datatype", "class", "in", "pattern"):
                if hand.value(ps, SH[k]) is not None: said.add((tc, path, k))
inhand = lambda c: (c[0], c[1], c[2]) in said
print(f"1. Candidates induced from the shipped data.ttl: {len(base)}")
kinds = defaultdict(lambda: [0, 0, 0])
for c in base:
    kinds[c[2]][0] += 1; kinds[c[2]][1] += c in stable; kinds[c[2]][2] += inhand(c)
for k, (n, s, h) in sorted(kinds.items()): print(f"   {k:9s} {n:3d} induced | hold under all 19 other seeds {s:3d} | already in a hand-written shape {h:2d}")
print(f"   total: stable {len(stable)}, sample accidents {len(base) - len(stable)}, already hand-written {sum(inhand(c) for c in base)}")
def show(c): return f"{loc(c[0])}.{loc(c[1])} {c[2]} {c[3] if not isinstance(c[3], tuple) else list(c[3])}"
acc = sorted(base - stable, key=show)
print("\n2. Sample accidents (true in the shipped sample, false under some other seed), first 8:")
for c in acc[:8]:
    fails = sum(c not in o for o in others)
    print(f"   {show(c):70s} fails under {fails}/19 seeds")
print("\n3. Stable candidates the hand-written shapes do not state, for the properties Part D found uncovered:")
gap = {"openedOn", "visitDate", "requiresWorkType", "hasFault", "purchaseDate", "plan", "owns", "coveredBy", "livesIn", "servesCity", "replacedPart"}
for c in sorted(stable, key=show):
    if loc(c[1]) in gap and not inhand(c) and c[2] in ("minCount", "maxCount", "class", "in"):
        print("  ", show(c))

print("\n4. Two checks on what 'stable' means")
core = Graph().parse("pack/saffron-core.ttl")
import owlrl
g = Graph(); g += core; g += shipped; owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(g)
bad = [(loc(w), str(p)) for w in g.subjects(RDF.type, URIRef(SAF + "Warranty")) for p in g.objects(w, URIRef(SAF + "plan")) if str(p) not in ("Gold", "Standard")]
print(f"   Warranty.plan in [Gold, Standard] after RDFS closure (ExtendedWarranty is a Warranty): violations {len(bad)} {bad}")
acc_hand = [show(c) for c in acc if inhand(c)]
print(f"   sample accidents that a hand-written shape already states: {len(acc_hand)} {acc_hand}")
