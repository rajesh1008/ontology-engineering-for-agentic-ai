"""Chapter 86 lab: Gruber's extendibility as a test. Add two fictional extensions at the edge and check what moved.
Run from code/lab-pack:  python labs/ch86_extend.py
"""
from pathlib import Path
import yaml
from rdflib import Graph, Namespace, RDF, RDFS, Literal
from rdflib.compare import to_isomorphic
from pyshacl import validate
ROOT = Path(__file__).resolve().parents[1]; P = ROOT / "pack"
SAF = Namespace("https://example.org/saffron#")
REG = yaml.safe_load((P / "cqs.yaml").read_text()); LOCK = yaml.safe_load((P / "cqs.lock.yaml").read_text()) or {}
shapes = Graph().parse(P / "shapes.ttl")
core_before = to_isomorphic(Graph().parse(P / "saffron-core.ttl"))

def load(*extra):
    g = Graph()
    for f in (P / "saffron-core.ttl", P / "data.ttl", P / "bulletins.ttl", *extra): g.parse(f)
    return g
def cq_answers(g):
    return {c["id"]: sorted(str(r[0]) for r in g.query(REG["prefix"] + c["sparql"])) for c in REG["cqs"]}
def gold_cover(g, on="2026-11-28"):
    q = """SELECT ?w (GROUP_CONCAT(STRAFTER(STR(?wt), "#"); separator=",") AS ?types) WHERE {
           ?w saf:plan "Gold" ; saf:validFrom ?f ; saf:validUntil ?u ; saf:coversWorkType ?wt .
           FILTER(?f <= "%s"^^xsd:date && ?u >= "%s"^^xsd:date) } GROUP BY ?w ORDER BY ?w""" % (on, on)
    return [(str(r.w).split("#")[-1], ",".join(sorted(str(r.types).split(",")))) for r in g.query(REG["prefix"] + q)]
def igniters(g, model):
    return sorted(str(r[0]) for r in g.query(REG["prefix"] + f"SELECT ?n WHERE {{ ?p saf:fitsModel saf:{model} ; saf:partNumber ?n }}"))

SH = Namespace("http://www.w3.org/ns/shacl#")
def violations(g):
    r = validate(g, shacl_graph=shapes, advanced=True)[1]
    return sorted({(str(r.value(x, SH.focusNode)).split("#")[-1], str(r.value(x, SH.resultMessage))) for x in r.subjects(RDF.type, SH.ValidationResult)})
base = load(); base_cq = cq_answers(base); base_v = violations(base)
print(f"Baseline: {len(base)} triples; SHACL violations already present: {len(base_v)}")
for v in base_v: print(f"     {v[0]}: {v[1]}")
print(f"  current Gold warranties and what they cover (2026-11-28): {gold_cover(base)}")
print(f"  parts fitting GH200: {igniters(base, 'GH200')}")

for label, f in (("Extension 1: GH-300 model, part, unit, bulletin", "labs/ch86/gh300.ttl"),
                 ("Extension 2: 'Gold cover in Ireland' with today's vocabulary", "labs/ch86/gold_ie.ttl")):
    g = load(ROOT / f); new = len(Graph().parse(ROOT / f))
    print(f"\n{label}  (+{new} triples, file {f})")
    print(f"  saffron-core.ttl changed: {to_isomorphic(Graph().parse(P / 'saffron-core.ttl')) != core_before}")
    nv = [v for v in violations(g) if v not in base_v]
    print(f"  new SHACL violations: {nv or 'none'}")
    changed = [k for k, v in cq_answers(g).items() if v != base_cq[k]]
    print(f"  competency-question answers changed: {changed or 'none'}")
    print(f"  parts fitting GH200: {igniters(g, 'GH200')}; parts fitting GH300: {igniters(g, 'GH300')}")
    for b in g.subjects(RDF.type, SAF.ServiceBulletin):
        if not (P / str(g.value(b, SAF.docPath))).exists():
            print(f"  docPath check: {g.value(b, SAF.name)} -> {g.value(b, SAF.docPath)} does not exist")
    print(f"  current Gold warranties and what they cover: {gold_cover(g)}")

g = load(ROOT / "labs/ch86/gold_ie.ttl")
print("\nCan today's vocabulary say which 'Gold' w_950 is?")
props = sorted(str(p).split("#")[-1] for p in g.subjects(RDFS.domain, SAF.Warranty))
print(f"  properties with domain Warranty: {props}")
print(f"  path from w_950 to a market: coveredBy^-1 / ownedBy / livesIn -> "
      f"{[str(g.value(c, SAF.name)) for a in g.subjects(SAF.coveredBy, SAF.w_950) for c in g.subjects(SAF.owns, a) for c in [g.value(c, SAF.livesIn)]]}"
      " (the customer's city, not the product's market)")
