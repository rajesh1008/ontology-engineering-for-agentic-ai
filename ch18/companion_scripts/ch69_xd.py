"""Chapter 69 worked example: one eXtreme Design iteration on a Saffron story, with the three kinds of test Blomqvist,
Hammar and Presutti describe: CQ verification (SPARQL), inference verification (look for UNEXPECTED inferences), and
error provocation for a contextual statement - then integration with the core and a rerun of every test.
Run from code/lab-pack:  python labs/ch69_xd.py"""
from rdflib import Graph, RDF, Namespace
import owlrl
from pyshacl import validate
SAF = Namespace("https://example.org/saffron#")
loc = lambda t: str(t).split("#")[-1]

def build(*files):
    g = Graph()
    for f in files: g.parse(f)
    return g
def closure(g):
    h = Graph(); [h.add(t) for t in g]; owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(h); return h

CQ1 = """PREFIX saf: <https://example.org/saffron#>
SELECT ?who ?role WHERE { ?p saf:atVisit saf:visit_881 ; saf:participant ?who ; saf:inRole ?role } ORDER BY ?who"""
EXPECT_CQ1 = {("tech_meera", "LeadTechnician"), ("tech_ravi", "Trainee"), ("cust_anita", "Householder")}
EXPECTED_TYPES = {"tech_meera": {"Technician"}, "tech_ravi": {"Technician"}, "cust_anita": {"Customer"}}

def run_tests(label, module, extra=()):
    print(f"--- {label}")
    g = build(module, "labs/ch69/testdata.ttl", *extra)
    got = {(loc(r.who), loc(r.role)) for r in g.query(CQ1)}
    print(f"   CQ1 'who was at visit 881, in what role?': {'PASS' if got == EXPECT_CQ1 else 'FAIL'} {sorted(got)}")
    h = closure(g)
    unexpected = {}
    for ind, exp in EXPECTED_TYPES.items():
        types = {loc(t) for t in h.objects(SAF[ind], RDF.type) if str(t).startswith(str(SAF))}
        extra_t = types - exp - {"Party"}
        if extra_t: unexpected[ind] = sorted(extra_t)
    print(f"   RR1 inference check (named Saffron types beyond those expected): {'PASS' if not unexpected else 'FAIL unexpected ' + str(unexpected)}")
    shapes = Graph().parse("labs/ch69/cs-shapes.ttl")
    ok_clean, _, _ = validate(g, shacl_graph=shapes)
    bad = build(module, "labs/ch69/testdata.ttl", "labs/ch69/provoke.ttl", *extra)
    ok_bad, rg, _ = validate(bad, shacl_graph=shapes)
    caught = [loc(o) for o in rg.objects(None, Namespace("http://www.w3.org/ns/shacl#").focusNode)]
    print(f"   CS1 on story data: {'PASS (conforms)' if ok_clean else 'FAIL'};  error provocation: {'PASS (caught ' + ', '.join(caught) + ')' if not ok_bad else 'FAIL (violation not caught)'}")
    return h

print("Iteration 1: module v1 (participant range = Technician)")
run_tests("module alone", "labs/ch69/module-v1.ttl")
print("\nIteration 2: module v2 (participant range = Party)")
run_tests("module alone", "labs/ch69/module-v2.ttl")
print("\nIntegration: module v2 + Saffron core 0.5.0, rerun every test (regression)")
h = run_tests("integrated", "labs/ch69/module-v2.ttl", extra=("labs/lab11/saffron-core-0.5.0.ttl",))
Q = """PREFIX saf: <https://example.org/saffron#>
SELECT ?v ?booked ?lead WHERE { ?v saf:assignedTo ?booked . ?p saf:atVisit ?v ; saf:inRole saf:LeadTechnician ; saf:participant ?lead
  FILTER(?booked != ?lead) }"""
rows = [(loc(r.v), loc(r.booked), loc(r.lead)) for r in h.query(Q)]
print(f"   integration check, core saf:assignedTo vs module LeadTechnician: {'agree' if not rows else 'DISAGREE ' + str(rows)}")
