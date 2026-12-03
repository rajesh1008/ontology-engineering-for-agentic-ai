"""Lab 9, extra step: must every booking check validate the whole graph?
Compares three ways of running the same SHACL booking rules for every (open ticket, technician) pair on one date:
  A  whole data graph (what saffron_mcp._check does),
  B  whole data graph, but pySHACL told to validate only the trial visit (focus_nodes),
  C  a neighbourhood graph cut from the shapes' own paths.
Reports whether the three agree on every pair, and the time each took."""
import time
from datetime import date
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, XSD
SAF = Namespace("https://example.org/saffron#"); SH = Namespace("http://www.w3.org/ns/shacl#")
ONT = Graph().parse("pack/saffron-core.ttl")
DATA = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]: DATA.parse(f)
SHAPES = Graph().parse("outputs/shapes-0.4.1.ttl")
DAY = date(2026, 12, 3)
VISIT_SHAPES = {SAF.ServiceVisitShape, SAF.VisitCertificationShape, SAF.VisitCoverShape}

def trial(base, t, tech):
    v = SAF[f"visit_{t.split('#')[1]}_{tech.split('#')[1]}"]
    g = Graph(); g += base
    g.add((v, RDF.type, SAF.ServiceVisit)); g.add((v, SAF.attends, t)); g.add((v, SAF.assignedTo, tech))
    g.add((v, SAF.visitDate, Literal(DAY, datatype=XSD.date)))
    return v, g

def neighbourhood(t, tech):
    """Every triple the visit shapes can read: the subjects reached by their paths (see shapes-0.4.1.ttl)."""
    a = DATA.value(t, SAF.concerns); cust = DATA.value(t, SAF.raisedBy)
    nodes = {t, tech, a, cust, DATA.value(a, SAF.ofModel)}
    nodes |= set(DATA.objects(a, SAF.coveredBy))           # warranties of the appliance
    nodes |= set(DATA.subjects(SAF.holder, tech))          # certifications held by the technician
    g = Graph()
    for n in nodes:
        for p, o in DATA.predicate_objects(n): g.add((n, p, o))
    return g

def results(rg, v):
    out = []
    for r in rg.subjects(SH.focusNode, v):
        out.append((str(rg.value(r, SH.resultSeverity)).split("#")[1], str(rg.value(r, SH.resultMessage))))
    return sorted(out)

tickets = sorted(t for t in DATA.subjects(RDF.type, SAF.ServiceTicket) if str(DATA.value(t, SAF.status)) == "open")
techs = sorted(DATA.subjects(RDF.type, SAF.Technician))
print(f"data graph: {len(DATA)} triples; open tickets: {len(tickets)}; technicians: {len(techs)}; pairs: {len(tickets)*len(techs)}")
T = {"A whole graph": 0.0, "B whole graph, focus_nodes": 0.0, "C neighbourhood": 0.0}
size_c, disagree, eligible = [], [], 0
for t in tickets:
    for tech in techs:
        v, g = trial(DATA, t, tech)
        s = time.perf_counter(); _, ra, _ = validate(g, shacl_graph=SHAPES, ont_graph=ONT, inference="rdfs", allow_warnings=True); T["A whole graph"] += time.perf_counter() - s
        s = time.perf_counter(); _, rb, _ = validate(g, shacl_graph=SHAPES, ont_graph=ONT, inference="rdfs", allow_warnings=True, focus_nodes=[v], use_shapes=list(VISIT_SHAPES)); T["B whole graph, focus_nodes"] += time.perf_counter() - s
        v2, gc = trial(neighbourhood(t, tech), t, tech); size_c.append(len(gc))
        s = time.perf_counter(); _, rc, _ = validate(gc, shacl_graph=SHAPES, ont_graph=ONT, inference="rdfs", allow_warnings=True); T["C neighbourhood"] += time.perf_counter() - s
        A, B, C = results(ra, v), results(rb, v), results(rc, v2)
        if not (A == B == C): disagree.append((t, tech, A, B, C))
        if not [x for x in A if x[0] == "Violation"]: eligible += 1
n = len(tickets) * len(techs)
print(f"eligible pairs (no Violation, method A): {eligible} of {n}")
print(f"neighbourhood graph size: min {min(size_c)}, max {max(size_c)}, mean {sum(size_c)/n:.0f} triples (vs {len(DATA)+4})")
for k, s in T.items(): print(f"{k:28s} total {s:6.1f} s   per check {1000*s/n:6.0f} ms")
print(f"pairs where the three methods disagree: {len(disagree)}")
for d in disagree[:5]: print("   ", d[0].split('#')[1], d[1].split('#')[1], "\n      A", d[2], "\n      B", d[3], "\n      C", d[4])
