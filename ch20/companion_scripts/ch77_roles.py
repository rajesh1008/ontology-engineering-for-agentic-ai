"""Chapter 77 lab: the role pattern and the semantic-trajectory pattern on Saffron data.
Saffron and Meera's day are fictional. Run from code/lab-pack:  python labs/ch77_roles.py
"""
from datetime import date, datetime
from pathlib import Path
from rdflib import Graph, Namespace, RDF, Literal, URIRef
from rdflib.namespace import XSD

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#"); RO = Namespace("https://example.org/role#")
G = Graph(); [G.parse(ROOT / "pack" / f) for f in ("saffron-core.ttl", "data.ttl")]
short = lambda u: str(u).split("#")[-1]
name = lambda t: str(G.value(t, SAF.name))

# 1. Turn each visit's flat saf:assignedTo into a role instance provided by the visit.
R = Graph(); R.bind("ro", RO)
for v in G.subjects(RDF.type, SAF.ServiceVisit):
    r = RO[f"role_{short(v)}"]
    R.add((r, RDF.type, RO.PerformingTechnicianRole)); R.add((r, RO.providedBy, v))
    R.add((r, RO.performedBy, G.value(v, SAF.assignedTo))); R.add((r, RO.during, G.value(v, SAF.visitDate)))
visited = set(G.objects(None, SAF.attends))
for t in G.subjects(RDF.type, SAF.ServiceTicket):
    if t not in visited and str(G.value(t, SAF.status)) in ("open", "scheduled"):
        r = RO[f"role_vacant_{short(t)}"]
        R.add((r, RDF.type, RO.PerformingTechnicianRole)); R.add((r, RO.providedBy, t))
print(f"1. Role instances: {len(set(R.subjects(RDF.type, RO.PerformingTechnicianRole)))} "
      f"({len(set(R.subjects(RO.performedBy, None)))} performed, from visits; "
      f"{len(set(R.subjects(RDF.type, None)) - set(R.subjects(RO.performedBy, None)))} provided but vacant, from open/scheduled tickets with no visit)")
A = G + R
print("\n2. CQ 'in what events did Kiran Pawar hold the performing-technician role, in order?'")
for row in A.query("""SELECT ?v ?d WHERE { ?r ro:performedBy saf:tech_kiran ; ro:providedBy ?v ; ro:during ?d } ORDER BY ?d""",
                   initNs={"ro": RO, "saf": SAF}):
    print(f"   {row.d}  {short(row.v)}")
print("\n3. CQ 'which tickets provide a role nobody performs yet?' (the booking agent's to-do list)")
vac = sorted(short(t) for t in A.objects(None, RO.providedBy) if t in set(G.subjects(RDF.type, SAF.ServiceTicket)))
print(f"   {vac}")

# 4. Role versus qualification: certification is a dated situation, not the role, and not a class.
print("\n4. Gas visits: was the performer's gas certification valid on the visit date?")
def gas_cert_on(tech, d):
    for c in G.subjects(SAF.holder, tech):
        if G.value(c, SAF.scope) == SAF.GasIntervention and G.value(c, SAF.validFrom).toPython() <= d <= G.value(c, SAF.validUntil).toPython():
            return str(G.value(c, SAF.name))
    return None
TODAY = date(2026, 11, 28)
for v in sorted(G.subjects(RDF.type, SAF.ServiceVisit), key=str):
    t = G.value(v, SAF.attends)
    if G.value(t, SAF.requiresWorkType) != SAF.GasIntervention: continue
    tech, d = G.value(v, SAF.assignedTo), G.value(v, SAF.visitDate).toPython()
    then, now = gas_cert_on(tech, d), gas_cert_on(tech, TODAY)
    print(f"   {short(v):<10} {d}  {name(tech):<14} valid then: {then or 'NO'}   'is a gas technician' today: {bool(now)}")
print("   (only one visit in the pack required gas work, and its answer happens not to depend on the clock)")
SNAP = date(2026, 10, 15)
snapshot = {t for t in G.subjects(RDF.type, SAF.Technician) if gas_cert_on(t, SNAP)}
print(f"\n   A class 'GasTechnician' asserted from a snapshot on {SNAP}: {sorted(name(t) for t in snapshot)}")
for d in (TODAY, date(2026, 12, 3)):
    now = {t for t in G.subjects(RDF.type, SAF.Technician) if gas_cert_on(t, d)}
    print(f"   certification situation valid on {d}: {sorted(name(t) for t in now)}; class still says yes for: {sorted(name(t) for t in snapshot - now) or 'nobody'}")
t103 = SAF.ticket_103
print(f"   ticket_103 requires {short(G.value(t103, SAF.requiresWorkType))}, status {G.value(t103, SAF.status)}, "
      f"model {short(G.value(G.value(t103, SAF.concerns), SAF.ofModel))}; Dev certifiedFor that model: "
      f"{(SAF.tech_dev, SAF.certifiedFor, G.value(G.value(t103, SAF.concerns), SAF.ofModel)) in G}")

# 5. Trajectory: Meera's day.
T = Graph().parse(ROOT / "labs/ch77/meera_day.ttl"); TR = Namespace("https://example.org/trajectory#")
fixes, f = [], T.value(None, TR.startsWith, None)
f = T.value(TR.day_meera_2026_11_27, TR.startsWith)
while f is not None:
    fixes.append((str(T.value(f, TR.at)), T.value(f, TR.time).toPython())); f = T.value(f, TR.hasNext)
print(f"\n5. Meera's trajectory on 27 Nov: {len(fixes)} fixes, {len(set(T.subjects(RDF.type, TR.Segment)))} segments")
def where(at):
    for s in T.subjects(RDF.type, TR.Segment):
        a, b = T.value(s, TR.__getattr__("from")), T.value(s, TR.to)
        ta, tb = T.value(a, TR.time).toPython(), T.value(b, TR.time).toPython()
        if ta <= at < tb: return str(T.value(s, TR.activity)), str(T.value(a, TR.at)), str(T.value(b, TR.at))
for hh in ("11:00", "12:00", "13:30"):
    act, a, b = where(datetime.fromisoformat(f"2026-11-27T{hh}:00"))
    print(f"   at {hh}: {act:<17} {a if a == b else a + ' -> ' + b}")
ALLOW = 45
print(f"   travel segments over the {ALLOW}-minute allowance:")
for s in sorted(T.subjects(RDF.type, TR.Segment), key=str):
    if str(T.value(s, TR.activity)) != "travel": continue
    a, b = T.value(s, TR.__getattr__("from")), T.value(s, TR.to)
    m = int((T.value(b, TR.time).toPython() - T.value(a, TR.time).toPython()).total_seconds() // 60)
    print(f"     {short(s)}  {T.value(a, TR.at)} -> {T.value(b, TR.at)}  {m} min  {'OVER' if m > ALLOW else 'ok'}")
mins = {}
for s in T.subjects(RDF.type, TR.Segment):
    a, b = T.value(s, TR.__getattr__("from")), T.value(s, TR.to)
    k = str(T.value(s, TR.activity)); mins[k] = mins.get(k, 0) + int((T.value(b, TR.time).toPython() - T.value(a, TR.time).toPython()).total_seconds() // 60)
print(f"   minutes by activity: {dict(sorted(mins.items()))}")
print(f"   visits in the pack dated 27 Nov for Meera: {[short(v) for v in G.subjects(SAF.assignedTo, SAF.tech_meera) if str(G.value(v, SAF.visitDate)) == '2026-11-27'] or 'none'}"
      " -> the trajectory intersects sites, it does not replace visit events")
