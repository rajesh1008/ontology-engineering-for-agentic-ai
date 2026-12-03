"""Chapter 80 lab: two new requirements against the pattern-application log.
(1) the certification register is unreachable; (2) a trainee joins a visit.
Reuses the tools and tests of labs/ch80_booking.py. All individuals are fictional teaching data.
Run from code/lab-pack:  python labs/ch80_change.py"""
import contextlib, io, runpy
from pathlib import Path
from rdflib import Graph, Literal, RDF, XSD
ROOT = Path(__file__).resolve().parents[1]
with contextlib.redirect_stdout(io.StringIO()):
    M = runpy.run_path(str(ROOT / "labs/ch80_booking.py"))
B, P, TESTS, situations, book_visit, refuse_visit = M["B"], M["P"], M["TESTS"], M["situations"], M["book_visit"], M["refuse_visit"]
props = lambda g: sorted({str(p).split("#")[-1] for _, p, _ in g if str(p).startswith(str(B))})
def check(g, tests):
    return {k: bool(g.query(P + q).askAnswer) for k, q in tests.items()}

# (1) Register unreachable: a third tool outcome, neither booking nor refusal.
def lookup_cert(register, tech):
    if register == "down": return "unavailable", None
    return ("valid", B["cert_C-17"]) if tech == B.Meera else ("expired", B["cert_C-88"])
def decide(g, ticket, tech, register):
    state, cert = lookup_cert(register, tech)
    if state == "valid": book_visit(g, f"V-{ticket}", ticket, tech, cert, B["cover_W-19"]); return "booked"
    if state == "expired": refuse_visit(g, ticket, cert, f"certification {str(cert).split('#')[-1]} has ended"); return "refused"
    p = B[f"pending_{ticket}"]
    g.add((B[ticket], RDF.type, B.Ticket)); g.add((p, RDF.type, B.PendingSituation)); g.add((p, B.about, B[ticket]))
    g.add((p, B.awaits, B.certificationRegister)); g.add((p, B.candidate, tech)); return "pending"
g = Graph(); situations(g)
print("1. Register unreachable")
for ticket, tech, reg in (("T-450", B.Meera, "up"), ("T-451", B.Dev, "up"), ("T-452", B.Meera, "down"), ("T-453", B.Dev, "down")):
    print(f"   decide({ticket}, {str(tech).split('#')[-1]:<5}, register={reg:<4}) -> {decide(g, ticket, tech, reg)}")
T_PENDING = {
  "pending is neither visit nor refusal": "ASK { ?p a b:PendingSituation ; b:about ?t . FILTER NOT EXISTS { ?v b:providesRole ?r . ?t b:isRecordOf ?v } FILTER NOT EXISTS { ?x a b:RefusalSituation ; b:about ?t } }",
  "no pending ticket has a performer": "ASK { FILTER NOT EXISTS { ?p a b:PendingSituation ; b:about ?t . ?t b:isRecordOf ?v . ?v b:providesRole ?r } }",
  "every pending names what it awaits": "ASK { FILTER NOT EXISTS { ?p a b:PendingSituation . FILTER NOT EXISTS { ?p b:awaits ?w } } }",
}
for k, v in check(g, T_PENDING).items(): print(f"   {'PASS' if v else 'FAIL'}  {k}")
print(f"   pending tickets: {sorted(str(t).split('#')[-1] for t in g.objects(None, B.about) if (None, B.about, t) in g and any(g.triples((None, RDF.type, B.PendingSituation))) and (B[f'pending_{str(t).split(chr(35))[-1]}'], RDF.type, B.PendingSituation) in g)}")
s = Graph(); situations(s)
for t in ("T-451", "T-452"):
    s.add((B[t], RDF.type, B.Ticket)); s.add((B[t], B.booked, Literal(False)))
same = {p for p in s.predicate_objects(B["T-451"])} == {p for p in s.predicate_objects(B["T-452"])}
print(f"   'simplified' rows: T-451 (refused, Dev expired) and T-452 (register down) both booked=false -> identical rows: {same}")

# (2) A trainee joins the visit.
print("\n2. A trainee (Ravi) joins Meera's visit V-441-tue")
g = Graph(); situations(g)
book_visit(g, "V-441-tue", "T-441", B.Meera, B["cert_C-17"], B["cover_W-19"])
refuse_visit(g, "T-442", B["cert_C-88"], "C-88 ended on 1 November.")
before = set(props(g))
tr = B["role_V-441-tue_trainee"]
g.add((tr, RDF.type, B.TraineeRole)); g.add((B["V-441-tue"], B.providesRole, tr)); g.add((tr, B.performedBy, B.Ravi))
T2 = dict(TESTS, **{"CQ-BOOK-trainee": "ASK { b:V-441-tue b:providesRole ?r . ?r a b:TraineeRole ; b:performedBy b:Ravi }"})
res = check(g, T2)
print(f"   pattern model: {sum(res.values())}/{len(res)} tests pass; new properties: {sorted(set(props(g)) - before) or 'none'}; new class: TraineeRole")
s = Graph(); situations(s)
s.add((B["T-441"], RDF.type, B.Ticket)); s.add((B["T-441"], B.booked, Literal(True))); s.add((B["T-441"], B.engineer, B.Meera))
sb = set(props(s)); s.add((B["T-441"], B.trainee, B.Ravi))
print(f"   'simplified' model: new properties: {sorted(set(props(s)) - sb)}; "
      f"row names both people: {bool(s.query(P + 'ASK { ?t b:trainee ?x ; b:engineer ?y }').askAnswer)}; records a certification the gas work relied on: {bool(s.query(P + 'ASK { b:T-441 b:reliesOn ?c }').askAnswer)}")
cert_for_ravi = bool(g.query(P + "ASK { ?c a b:CertificationSituation ; b:agent b:Ravi }").askAnswer)
print(f"   does anything certify Ravi? {cert_for_ravi} -> the trainee role must not satisfy desc_GasIntervention; "
      f"visit still relies on Meera's C-17 only: {sorted(str(o).split('#')[-1] for o in g.objects(B['V-441-tue'], B.reliesOn))}")
