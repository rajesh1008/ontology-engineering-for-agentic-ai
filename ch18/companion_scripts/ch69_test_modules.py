"""Chapter 69: XD wants each test in a test module that imports only what it needs.
For every CQ, find the smallest set of pack modules on which it still gives the full-pack answer,
then swap the 0.4.0 core for the 0.3 core and see which tests notice."""
import itertools, yaml, warnings
from rdflib import Graph
warnings.filterwarnings("ignore")
mods = {"core": "pack/saffron-core.ttl", "data": "pack/data.ttl", "bulletins": "pack/bulletins.ttl"}
G = {k: Graph().parse(v) for k, v in mods.items()}
v03 = Graph().parse("pack/saffron-v0.3.ttl")
reg = yaml.safe_load(open("pack/cqs.yaml")); extra = yaml.safe_load(open("labs/ch72/extra_cqs.yaml"))
cqs = reg["cqs"] + extra.get("cqs", [])
P = reg["prefix"]
def ans(graphs, q):
    g = Graph()
    for x in graphs: g += x
    return sorted(tuple(str(v) for v in r) for r in g.query(P + q))
print(f"{len(cqs)} CQs ({len(reg['cqs'])} registry + {len(extra.get('cqs', []))} from Chapter 72); modules: {', '.join(mods)}\n")
print("1. Smallest module set that reproduces the full-pack answer")
full = {}; minimal = {}
for cq in cqs:
    full[cq["id"]] = ans(G.values(), cq["sparql"])
    for n in range(1, 4):
        hit = [c for c in itertools.combinations(mods, n) if ans([G[m] for m in c], cq["sparql"]) == full[cq["id"]]]
        if hit: minimal[cq["id"]] = hit; break
    print(f"   {cq['id']:5s} n={len(full[cq['id']]):2d}  needs {' | '.join('+'.join(c) for c in minimal[cq['id']])}")
from collections import Counter
print("   summary:", dict(Counter('+'.join(minimal[k][0]) for k in minimal)))
print("\n2. Which CQs would pass with the core removed entirely (data alone suffices)")
print("  ", [k for k, v in minimal.items() if all("core" not in c for c in v)])
print("\n3. Swap core 0.4.0 for saffron-v0.3.ttl (data and bulletins unchanged)")
for cq in cqs:
    a = ans([v03, G["data"], G["bulletins"]], cq["sparql"])
    print(f"   {cq['id']:5s} {'same' if a == full[cq['id']] else f'CHANGED {len(full[cq[chr(105)+chr(100)]])} -> {len(a)}'}")

print("\n4. The same CQs after an OWL RL closure (reasoning requirements need the reasoner)")
import owlrl, time
def closed(core):
    g = Graph(); g += core; g += G["data"]; g += G["bulletins"]
    t = time.time(); owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g); return g, time.time() - t
c4, t4 = closed(G["core"]); c3, t3 = closed(v03)
print(f"   closure sizes: core 0.4.0 -> {len(c4)} triples ({t4:.1f} s); core 0.3 -> {len(c3)} triples ({t3:.1f} s)")
for cq in cqs:
    a4 = sorted(tuple(str(v) for v in r) for r in c4.query(P + cq["sparql"]))
    a3 = sorted(tuple(str(v) for v in r) for r in c3.query(P + cq["sparql"]))
    print(f"   {cq['id']:5s} asserted {len(full[cq['id']]):2d} | closed 0.4.0 {len(a4):2d} | closed 0.3 {len(a3):2d}")
SAF = "PREFIX saf: <https://example.org/saffron#> "
rr = {"RR-a every Customer is a Party": "SELECT (COUNT(?c) AS ?n) WHERE { ?c a saf:Customer . FILTER NOT EXISTS { ?c a saf:Party } }",
      "RR-b ownedBy is inferred for every owns": "SELECT (COUNT(*) AS ?n) WHERE { ?c saf:owns ?a . FILTER NOT EXISTS { ?a saf:ownedBy ?c } }",
      "RR-c Anita is typed Customer by inference": "SELECT (COUNT(*) AS ?n) WHERE { ?x saf:name \"Anita Kulkarni\" . FILTER NOT EXISTS { ?x a saf:Customer } }"}
print("\n5. Three reasoning-requirement tests (count of failures; 0 = pass)")
for name, q in rr.items():
    f = lambda g: int(next(iter(g.query(SAF + q)))[0])
    base = Graph(); base += G["core"]; base += G["data"]
    print(f"   {name:45s} asserted {f(base):2d} | closed 0.4.0 {f(c4):2d} | closed 0.3 {f(c3):2d}")

print("\n6. Error provocation (a contextual-statement test): one node typed both Technician and Certification")
from rdflib import URIRef, RDF, Namespace
S = Namespace("https://example.org/saffron#")
def provoke(core):
    g = Graph(); g += core; g += G["data"]
    g.add((S.tech_dev, RDF.type, S.Certification))
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    msgs = [str(o) for s, p, o in g if "error" in str(p).lower() or "inconsisten" in str(o).lower()]
    nothing = (None, RDF.type, URIRef("http://www.w3.org/2002/07/owl#Nothing")) in g
    return msgs, nothing
for name, core in (("core 0.4.0", G["core"]), ("core 0.3", v03)):
    msgs, nothing = provoke(core)
    print(f"   {name}: error messages {len(msgs)}{' e.g. ' + msgs[0][:110] if msgs else ''}")
