"""Chapter 78 lab: Descriptions and Situations. Two versions of a policy, held as data, judge booking situations.
Saffron, the policies and the candidate bookings are fictional teaching data. Run from code/lab-pack:  python labs/ch78_dns.py"""
from datetime import date
from pathlib import Path
from rdflib import Graph, Namespace, RDF, Literal
ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#"); DNS = Namespace("https://example.org/dns#")
G = Graph(); [G.parse(ROOT / "pack" / f) for f in ("saffron-core.ttl", "data.ttl")]
D = Graph().parse(ROOT / "labs/ch78/descriptions.ttl")
short = lambda u: str(u).split("#")[-1]; name = lambda t: str(G.value(t, SAF.name))

def in_force(d):
    out = []
    for desc in D.subjects(RDF.type, DNS.Description):
        f = D.value(desc, DNS.effectiveFrom).toPython(); u = D.value(desc, DNS.effectiveUntil)
        if f <= d and (u is None or d <= u.toPython()): out.append(desc)
    return out
def judge(desc, ticket, tech, d):
    """Return the list of unmet requirements of description `desc` for the situation (ticket, tech, date)."""
    unmet = []
    scope = D.value(desc, DNS.requiresCertScope)
    if not any(G.value(c, SAF.scope) == scope and G.value(c, SAF.validFrom).toPython() <= d <= G.value(c, SAF.validUntil).toPython()
               for c in G.subjects(SAF.holder, tech)):
        unmet.append(f"no {short(scope)} certification valid on {d}")
    model = G.value(G.value(ticket, SAF.concerns), SAF.ofModel)
    if D.value(desc, DNS.requiresModelCertification).toPython() and (tech, SAF.certifiedFor, model) not in G:
        unmet.append(f"not certified for model {short(model)}")
    city = G.value(G.value(ticket, SAF.raisedBy), SAF.livesIn)
    region = set(D.objects(desc, DNS.travelRegion))
    home = set(G.objects(tech, SAF.servesCity))
    if D.value(desc, DNS.requiresCityServed).toPython() and city not in home and not (city in region and home & region):
        unmet.append(f"does not serve {short(city)}" + (" (outside the travel region)" if region else ""))
    return unmet

gas_tickets = sorted((t for t in G.subjects(SAF.requiresWorkType, SAF.GasIntervention)
                      if str(G.value(t, SAF.status)) in ("open", "scheduled")), key=str)
techs = sorted(G.subjects(RDF.type, SAF.Technician), key=str)
print(f"1. Descriptions in force: 30 Nov 2026 -> {[short(x) for x in in_force(date(2026, 11, 30))]}; 3 Dec 2026 -> {[short(x) for x in in_force(date(2026, 12, 3))]}")
for day in (date(2026, 11, 30), date(2026, 12, 3)):
    print(f"\n2. Candidate bookings for open/scheduled gas tickets on {day} (only technicians who meet every requirement are listed)")
    for t in gas_tickets:
        desc = in_force(day)[0]
        ok = [name(x) for x in techs if not judge(desc, t, x, day)]
        model = short(G.value(G.value(t, SAF.concerns), SAF.ofModel)); city = short(G.value(G.value(t, SAF.raisedBy), SAF.livesIn))
        print(f"   {short(t)} ({model}, {city}) judged by {short(desc)}: {ok or 'nobody'}")
print("\n3. One situation, both descriptions: Tara Kulkarni (Nashik) for ticket_103 (Pune) on 3 Dec 2026")
for desc in (DNS.gas_policy_v1, DNS.gas_policy_v2):
    u = judge(desc, SAF.ticket_103, SAF.tech_tara, date(2026, 12, 3))
    print(f"   {short(desc)}: {'satisfies' if not u else 'does not satisfy: ' + '; '.join(u)}")
print("\n4. Why each technician fails v2 for ticket_103 (Asha, GH200, Pune) on 3 Dec 2026")
for x in techs:
    u = judge(DNS.gas_policy_v2, SAF.ticket_103, x, date(2026, 12, 3))
    print(f"   {name(x):<15} {'OK' if not u else '; '.join(u)}")
print("\n5. History is judged by the description in force at the time")
for v in sorted(G.subjects(RDF.type, SAF.ServiceVisit), key=str):
    t = G.value(v, SAF.attends)
    if G.value(t, SAF.requiresWorkType) != SAF.GasIntervention: continue
    d = G.value(v, SAF.visitDate).toPython(); tech = G.value(v, SAF.assignedTo)
    for desc in in_force(d) + [DNS.gas_policy_v2]:
        u = judge(desc, t, tech, d)
        print(f"   {short(v)} {d} {name(tech)} under {short(desc)}{' (not in force then)' if desc not in in_force(d) else ''}: {'satisfies' if not u else '; '.join(u)}")
