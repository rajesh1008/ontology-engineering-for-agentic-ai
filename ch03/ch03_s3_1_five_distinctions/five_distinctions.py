"""Section 3.1 lab: five distinctions, executed (fictional Saffron data; no language model).
A how-many test on designs and units; B is-a versus part-of; C roles, relationships and time;
D events versus "last visit" columns; E identifiers and keys; F values with units.
The draft model and the revised model are run through the same OWL 2 RL reasoner (owlrl)."""
import csv
from datetime import date
from itertools import product
from rdflib import Graph, Namespace, Literal, RDF, OWL, BNode
from rdflib.collection import Collection
from rdflib.namespace import SH
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate

SAF = Namespace("https://example.org/saffron#")
QUDT = Namespace("http://qudt.org/schema/qudt/")
UNIT = Namespace("http://qudt.org/vocab/unit/")
AS_OF = date(2026, 11, 30)            # the reference sheet's Monday, Asia/Calcutta
SHEET = "../ch02_s2_4_reference_sheet/reference_sheet.ttl"
n = lambda u: str(u).split("#")[-1].split("/")[-1]

def prp_key(g):
    """OWL 2 RL rule prp-key, written out: two named instances of C that agree on every key
    property are the same individual. Returns the number of new owl:sameAs pairs."""
    added = 0
    for c, lst in list(g.subject_objects(OWL.hasKey)):
        props = list(Collection(g, lst))
        keyed = {}
        for x in g.subjects(RDF.type, c):
            if isinstance(x, BNode): continue
            for combo in product(*[sorted(g.objects(x, p)) for p in props]):
                keyed.setdefault(combo, set()).add(x)
        for xs in keyed.values():
            for a in xs:
                for b in xs:
                    if a != b and (a, OWL.sameAs, b) not in g:
                        g.add((a, OWL.sameAs, b)); added += 1
    return added

def closed(*files):
    """OWL 2 RL closure with owlrl, except prp-key, which is applied by prp_key() above
    (owlrl 7.6.2 skips the last key property; see check_owlrl_haskey)."""
    g = Graph()
    for f in files: g.parse(f)
    asserted = len(g)
    keys = list(g.triples((None, OWL.hasKey, None)))
    for t in keys: g.remove(t)
    while True:
        DeductiveClosure(OWLRL_Semantics).expand(g)
        for t in keys: g.add(t)
        new = prp_key(g)
        for t in keys: g.remove(t)
        if not new: break
    for t in keys: g.add(t)
    return g, asserted

def check_owlrl_haskey():
    """Run owlrl's own prp-key on four appliances: two records share serial FL340-2291,
    FL340-2290 has its own serial, AW7-0817 has none."""
    g = Graph().parse(data='''@prefix saf: <https://example.org/saffron#> .
        @prefix svc: <https://example.org/saffron-service#> .
        @prefix owl: <http://www.w3.org/2002/07/owl#> .
        saf:Appliance owl:hasKey ( saf:serial ) .
        saf:FL340-2291 a saf:Appliance ; saf:serial "FL340-2291" .
        svc:unit_FL_2291 a saf:Appliance ; saf:serial "FL340-2291" .
        saf:FL340-2290 a saf:Appliance ; saf:serial "FL340-2290" .
        saf:AW7-0817 a saf:Appliance .''', format="turtle")
    DeductiveClosure(OWLRL_Semantics).expand(g)
    return sorted({tuple(sorted((n(a), n(b)))) for a, b in g.subject_objects(OWL.sameAs) if a != b})

def cliques(g, xs):
    """Group IRIs that owl:sameAs says name one individual."""
    out, seen = [], set()
    for x in sorted(xs, key=str):
        if x in seen: continue
        grp = {x} | {o for o in g.objects(x, OWL.sameAs)}
        seen |= grp
        out.append(" = ".join(sorted(n(y) for y in grp)))
    return out

def clashes(g):
    """Individuals typed with two classes declared disjoint (OWL 2 RL rule cax-dw),
    and pairs that are both the same and declared different (eq-diff1)."""
    out = set()
    for c1, c2 in g.subject_objects(OWL.disjointWith):
        for x in set(g.subjects(RDF.type, c1)) & set(g.subjects(RDF.type, c2)):
            if not isinstance(x, BNode): out.add(f"{n(x)} is both {n(c1)} and {n(c2)}")
    for a, b in g.subject_objects(OWL.differentFrom):
        if a != b and (a, OWL.sameAs, b) in g:
            x, y = sorted((n(a), n(b)))
            out.add(f"{x} is declared different from {y}, yet inferred the same")
    return sorted(out)

draft, d_asserted = closed("draft_model.ttl", "draft_data.ttl")
rev, r_asserted = closed(SHEET, "revised_model.ttl", "saffron_3_1.ttl")
print(f"draft graph: {d_asserted} asserted triples, {len(draft)} after OWL 2 RL closure")
print(f"revised graph: {r_asserted} asserted triples (sheet + lab), {len(rev)} after OWL 2 RL closure")

# ---------- A: the how-many test
print("\n=== A. How many FrostLine 340s? (as of 2026-11-30)")
units = sorted(rev.subjects(SAF.ofModel, SAF.FrostLine340), key=str)
groups = cliques(rev, units)
print(f"  revised: {len(set(rev.subjects(RDF.type, SAF.ProductModel)))} product models; "
      f"{len(units)} IRIs denote FrostLine 340 units, {len(groups)} distinct units")
for u in [x for x in units if x == min(set(rev.objects(x, OWL.sameAs)) | {x}, key=str)]:
    w = rev.value(u, SAF.coveredBy)
    if w is None:
        status = "UNKNOWN  no warranty recorded (absence is not proof of no cover)"
    else:
        f, t = rev.value(w, SAF.validFrom).toPython(), rev.value(w, SAF.validUntil).toPython()
        status = f"{'IN FORCE' if f <= AS_OF <= t else 'ENDED   '} {n(w)} {f} to {t}"
    print(f"    {n(u):11} {status}")
until = draft.value(SAF.FrostLine340, SAF.warrantyUntil).toPython()
print(f"  draft: the warranty date sits on the design, so every unit inherits it")
for u in sorted(draft.subjects(SAF.model, SAF.FrostLine340), key=str):
    print(f"    {n(u):11} {'IN FORCE' if AS_OF <= until else 'ENDED'} (until {until})")

# ---------- B: is-a versus part-of
print("\n=== B. Is-a versus part-of")
for label, g, cls in [("draft", draft, SAF.Fridge), ("revised", rev, SAF.Refrigerator)]:
    members = cliques(g, set(g.subjects(RDF.type, cls)))
    print(f"  {label}: {len(members)} individuals in {n(cls)}: {'; '.join(members)}")
print(f"  revised: motor_2291 partOf -> {', '.join(sorted(n(o) for o in rev.objects(SAF.motor_2291, SAF.partOf)))}"
      f" (transitive); motor_2291 types: {', '.join(sorted(n(t) for t in rev.objects(SAF.motor_2291, RDF.type) if t != OWL.Thing))}")

# ---------- C: roles, relationships and time
print("\n=== C. Roles, relationships and time")
print(f"  draft clashes: {clashes(draft) or 'none'}")
print(f"  revised clashes: {clashes(rev) or 'none'}")
def holders(kind, on):
    out = []
    for r in rev.subjects(RDF.type, kind):
        f, t = rev.value(r, SAF.validFrom), rev.value(r, SAF.validUntil)
        if f.toPython() <= on and (t is None or on <= t.toPython()):
            out.append(n(rev.value(r, SAF.party)))
    return sorted(out)
for on in [date(2026, 11, 1), AS_OF]:
    print(f"  {on}: customers {holders(SAF.CustomerRelationship, on)}; employees {holders(SAF.Employment, on)}")
print(f"  tech_ravi types: {', '.join(sorted(n(t) for t in rev.objects(SAF.tech_ravi, RDF.type) if t != OWL.Thing))}"
      " (Technician is a role class here, not declared disjoint with anything)")

# ---------- D: events versus summary columns
print("\n=== D. Events versus a 'last visit' spreadsheet")
visits = []
for v in rev.subjects(RDF.type, SAF.ServiceVisit):
    t = rev.value(v, SAF.forTicket)
    visits.append(dict(v=n(v), ticket=n(t), unit=n(rev.value(t, SAF.concerns)), fault=str(rev.value(t, SAF.faultCode)),
                       tech=n(rev.value(v, SAF.byTechnician)), on=rev.value(v, SAF.onDate).toPython(),
                       outcome=str(rev.value(v, SAF.outcome))))
visits.sort(key=lambda x: (x["unit"], x["on"]))
for row in csv.DictReader(open("service_sheet.csv")):
    mine = [x for x in visits if x["unit"] == row["serial"]]
    last = mine[-1]
    agree = (str(last["on"]) == row["last_visit"] and len(mine) == int(row["visits_count"]))
    print(f"  {row['serial']:11} sheet: last {row['last_visit']} by {row['last_technician']}, count {row['visits_count']}"
          f" | events: last {last['on']} by {last['tech']}, count {len(mine)} -> {'AGREE' if agree else 'DISAGREE'}")
print("  questions only the events answer:")
for x in [x for x in visits if x["unit"] == "FL340-2291"]:
    print(f"    {x['v']}  {x['on']}  {x['ticket']}  fault {x['fault']}  {x['tech']:10} {x['outcome']}")
tickets = sorted((rev.value(t, SAF.opened).toPython(), n(t)) for t in rev.subjects(SAF.concerns, SAF["FL340-2291"])
                 if str(rev.value(t, SAF.faultCode)) == "F12" and rev.value(t, SAF.opened) is not None)
recent = [t for d, t in tickets if (AS_OF - d).days <= 180]
print(f"    repeat fault F12 on FL340-2291 within 180 days: {len(recent)} tickets ({', '.join(recent)}) -> "
      f"{'REPEAT' if len(recent) >= 3 else 'no repeat'}")
oct_ravi = [x for x in visits if x["tech"] == "tech_ravi" and x["on"].month == 10 and x["on"].year == 2026
            and (rev.value(SAF[x["unit"]], SAF.ofModel) == SAF.FrostLine340)]
print(f"    Ravi's visits to FrostLine 340 units in October 2026: {len(oct_ravi)}")

# ---------- E: identifiers and keys
print("\n=== E. Identifiers and keys (owl:hasKey, owl:sameAs)")
same = lambda g, a: sorted(n(o) for o in g.objects(a, OWL.sameAs) if o != a)
print(f"  owlrl 7.6.2's own prp-key on four appliances infers: {check_owlrl_haskey()}")
print(f"  revised key (serial), rule written out: FL340-2291 sameAs {same(rev, SAF['FL340-2291'])}; installedBy reaches the sales record: "
      f"{(SAF['FL340-2291'], Namespace('https://example.org/saffron-service#').installedBy, SAF.tech_ravi) in rev}")
print(f"  revised: cust_anita_k sameAs {same(rev, SAF.cust_anita_k) or 'nothing'} (first name and city are not a key)")
print(f"  draft key (firstName, city): cust_anita_k sameAs {same(draft, SAF.cust_anita_k)}")
names = sorted(str(o) for o in draft.objects(SAF.cust_anita_k, SAF.name))
owned = sorted(n(o) for o in draft.objects(SAF.cust_anita_k, SAF.owns))
print(f"    after the merge cust_anita_k has names {names} and owns {owned}")
g = Graph(); g += draft; g.add((SAF.cust_anita_k, OWL.differentFrom, SAF.cust_anita_p))
DeductiveClosure(OWLRL_Semantics).expand(g)
print(f"  draft + one owl:differentFrom: {clashes(g)}")

# ---------- F: values with units
print("\n=== F. Values with units (SHACL field contract, conversion tool)")
conforms, report, _ = validate(rev, shacl_graph=Graph().parse("shapes.ttl"), inference="none")
res = []
for r in report.subjects(RDF.type, SH.ValidationResult):
    res.append(f"{n(report.value(r, SH.focusNode))}: {report.value(report.value(r, SH.sourceShape), SH.name)} "
               f"({report.value(r, SH.resultMessage)})")
print(f"  conforms={conforms}; {len(res)} result(s)")
for line in sorted(res): print(f"    {line}")
FACTOR = {UNIT.MIN: 1, UNIT.HR: 60}
def in_minutes(q):
    """Convert a duration with a known unit to minutes, or refuse."""
    u, v = rev.value(q, QUDT.unit), rev.value(q, QUDT.numericValue)
    if u is None: return "refuse: unit_missing"
    if u not in FACTOR: return f"refuse: unknown-unit ({n(u)})"
    return f"{float(v.toPython()) * FACTOR[u]:g} min"
for v in ["visit_301", "visit_302", "visit_303", "visit_304"]:
    print(f"    in_minutes({v}.duration) -> {in_minutes(rev.value(SAF[v], SAF.duration))}")
q = BNode(); rev.add((q, QUDT.numericValue, Literal(2))); rev.add((q, QUDT.unit, UNIT.FORTNIGHT))
print(f"    in_minutes(2 FORTNIGHT) -> {in_minutes(q)}")
