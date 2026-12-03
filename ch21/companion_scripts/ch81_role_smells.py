"""Chapter 81: scan saffron-core 0.4.0 for RelRig, MultDep and FreeRole, using author-assigned meta-classes,
then ask the instance data whether each flagged mediation is optional or mandatory in practice."""
import sys, warnings
from datetime import date
from rdflib import Graph, Namespace, RDF, RDFS, OWL
warnings.filterwarnings("ignore")
SAF = Namespace("https://example.org/saffron#"); ST = Namespace("https://example.org/stereotype#")
loc = lambda u: str(u).split("#")[-1]
def scan(extra=None):
    g = Graph().parse("pack/saffron-core.ttl"); g.parse("labs/ch81/stereotypes.ttl")
    if extra: g.parse(extra)
    st = {c: loc(s) for c, s in g.subject_objects(ST["is"])}
    med = []   # (relator, property, other end) for object properties joining a relator to a sortal
    for p in g.subjects(RDF.type, OWL.ObjectProperty):
        d, r = g.value(p, RDFS.domain), g.value(p, RDFS.range)
        if d in st and r in st:
            if st[d] == "relator" and st[r] != "relator": med.append((d, p, r))
            elif st[r] == "relator" and st[d] != "relator": med.append((r, p, d))
    relrig = [(a, p, b) for a, p, b in med if st[b] in ("kind", "subkind")]
    by_role = {}
    for a, p, b in med:
        if st[b] == "role": by_role.setdefault(b, []).append((a, p))
    multdep = {b: v for b, v in by_role.items() if len({a for a, _ in v}) > 1}
    roles = [c for c, s in st.items() if s == "role"]
    free = [c for c in roles if any(st.get(sup) == "role" for sup in g.objects(c, RDFS.subClassOf)) and c not in by_role]
    return st, med, relrig, multdep, free
st, med, relrig, multdep, free = scan()
print(f"meta-classes assigned: {len(st)}; mediations found (relator <-> sortal via an object property): {len(med)}")
for a, p, b in sorted(med): print(f"   {loc(a):14s} --{loc(p)}--> {loc(b)} ({st[b]})")
print("\n1. RelRig candidates (relator mediating a rigid kind):")
for a, p, b in sorted(relrig): print(f"   {loc(a)} --{loc(p)}--> {loc(b)}")
print("\n2. MultDep candidates (one role, several relators):")
for b, v in multdep.items(): print(f"   {loc(b)}: " + ", ".join(f"{loc(a)}.{loc(p)}" for a, p in v))
print("\n3. FreeRole candidates (sub-role with no mediation of its own):", [loc(c) for c in free] or "none")
_, _, _, _, free2 = scan("labs/ch81/freerole_fixture.ttl")
print("   with labs/ch81/freerole_fixture.ttl added:", [loc(c) for c in free2])

d = Graph().parse("pack/data.ttl"); q = lambda s: int(next(iter(d.query("PREFIX saf: <https://example.org/saffron#> " + s)))[0])
today = "2026-11-28"
print(f"\n4. What the data says about the flagged mediations (as of {today})")
print("   MultDep Technician: technicians", q("SELECT (COUNT(?t) AS ?n) WHERE { ?t a saf:Technician }"),
      "| with no Certification", q("SELECT (COUNT(?t) AS ?n) WHERE { ?t a saf:Technician FILTER NOT EXISTS { ?c saf:holder ?t } }"),
      "| with no ServiceVisit", q("SELECT (COUNT(?t) AS ?n) WHERE { ?t a saf:Technician FILTER NOT EXISTS { ?v saf:assignedTo ?t } }"),
      "| with neither", q("SELECT (COUNT(?t) AS ?n) WHERE { ?t a saf:Technician FILTER NOT EXISTS { ?c saf:holder ?t } FILTER NOT EXISTS { ?v saf:assignedTo ?t } }"))
print("   Customer (one relator, for comparison): customers", q("SELECT (COUNT(?c) AS ?n) WHERE { ?c a saf:Customer }"),
      "| with no ServiceTicket", q("SELECT (COUNT(?c) AS ?n) WHERE { ?c a saf:Customer FILTER NOT EXISTS { ?t saf:raisedBy ?c } }"))
print("   RelRig Appliance/Warranty: appliances", q("SELECT (COUNT(?a) AS ?n) WHERE { ?a a saf:Appliance }"),
      "| with no warranty", q("SELECT (COUNT(?a) AS ?n) WHERE { ?a a saf:Appliance FILTER NOT EXISTS { ?a saf:coveredBy ?w } }"),
      f"| every warranty ended before {today}",
      q(f'SELECT (COUNT(?a) AS ?n) WHERE {{ ?a a saf:Appliance FILTER NOT EXISTS {{ ?a saf:coveredBy ?w . ?w saf:validUntil ?u FILTER(STR(?u) >= "{today}") }} }}'))
print("\n5. A certification fact with no relator: certifiedFor links Technician to ProductModel directly")
print("   certifiedFor triples", q("SELECT (COUNT(*) AS ?n) WHERE { ?t saf:certifiedFor ?m }"),
      "| technicians with certifiedFor but whose every Certification has ended", q(f'SELECT (COUNT(DISTINCT ?t) AS ?n) WHERE {{ ?t saf:certifiedFor ?m . ?c saf:holder ?t FILTER NOT EXISTS {{ ?c2 saf:holder ?t ; saf:validUntil ?u FILTER(STR(?u) >= "{today}") }} }}'))
