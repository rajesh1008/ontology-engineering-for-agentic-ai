"""Chapter 66 lab: run the 'book a certified visit' use case, flow by flow, over every ticket in the pack.
Saffron is fictional. Run from code/lab-pack:  python labs/ch66_flows.py"""
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from rdflib import Graph, Namespace, RDF
ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
G = Graph(); [G.parse(ROOT / "pack" / f) for f in ("saffron-core.ttl", "data.ttl")]
short = lambda u: str(u).split("#")[-1] if u is not None else None
D = date(2026, 12, 3)
techs = list(G.subjects(RDF.type, SAF.Technician))
def valid(c, d): return G.value(c, SAF.validFrom).toPython() <= d <= G.value(c, SAF.validUntil).toPython()
def run(t):
    steps = []
    unit = G.value(t, SAF.concerns); cust = G.value(t, SAF.raisedBy)
    owners = set(G.subjects(SAF.owns, unit))
    steps.append("1 identify")
    if unit is None or G.value(unit, SAF.serialNumber) is None or len(owners) != 1 or cust not in owners:
        return steps, "ALT identity: stop and ask"
    work = G.value(t, SAF.requiresWorkType); steps.append("2 classify")
    steps.append("3 cover")
    covers = [w for w in G.objects(unit, SAF.coveredBy) if (w, SAF.coversWorkType, work) in G and valid(w, D)]
    if not covers:
        return steps, "ALT cover lapsed or missing: refuse on cover, offer paid visit"
    model = G.value(unit, SAF.ofModel); city = G.value(cust, SAF.livesIn); steps.append("4 candidates")
    cands = [x for x in techs if (x, SAF.servesCity, city) in G and (x, SAF.certifiedFor, model) in G]
    if not cands: return steps, "6 explain: no technician in range for this model"
    if work in (SAF.GasIntervention, SAF.RefrigerantHandling):
        steps.append("5 certification")
        cands = [x for x in cands if any(G.value(c, SAF.scope) == work and valid(c, D) for c in G.subjects(SAF.holder, x))]
        if not cands: return steps, "6 explain: no technician holds a current certification"
    steps.append("6 offer"); steps.append("7 write")
    return steps, "booked: " + ", ".join(sorted(str(G.value(x, SAF.name)) for x in cands))
tickets = sorted((t for t in G.subjects(RDF.type, SAF.ServiceTicket) if str(G.value(t, SAF.status)) in ("open", "scheduled")), key=str)
print(f"Use case run on {D} over {len(tickets)} open or scheduled tickets\n")
outcomes = Counter(); reached = Counter(); examples = defaultdict(list)
for t in tickets:
    steps, out = run(t)
    key = out.split(":")[0] if out.startswith("booked") else out
    outcomes[key] += 1; examples[key].append(short(t)); reached.update(steps)
    print(f"   {short(t):<11} {short(G.value(t, SAF.requiresWorkType)):<20} {out}")
print("\nOutcomes:")
for k, n in outcomes.most_common(): print(f"   {n:>2}  {k}   e.g. {examples[k][:4]}")
print("\nNormal-flow steps reached: " + ", ".join(f"{s} x{n}" for s, n in sorted(reached.items())))
written = ["ALT identity: stop and ask", "ALT cover lapsed or missing: refuse on cover, offer paid visit",
           "ALT register unreachable", "ALT supervisor override"]
print("Alternative flows in the use case never exercised by this data: "
      f"{[w for w in written if w not in outcomes] or 'none'}")

print("\nWhy cover failed (per refused ticket, first matching reason):")
why = Counter()
for t in examples["ALT cover lapsed or missing: refuse on cover, offer paid visit"]:
    t = SAF[t]; unit = G.value(t, SAF.concerns); work = G.value(t, SAF.requiresWorkType)
    ws = list(G.objects(unit, SAF.coveredBy))
    if not ws: why["no warranty linked"] += 1
    elif not any((w, SAF.coversWorkType, work) in G for w in ws): why["warranty does not cover this work type"] += 1
    elif not any(valid(w, D) for w in ws if (w, SAF.coversWorkType, work) in G): why["warranty expired before " + str(D)] += 1
    else: why["other"] += 1
for k, n in why.most_common(): print(f"   {n:>2}  {k}")
print(f"   of which tickets already had cover failing on the day they were opened: "
      f"{sum(1 for t in examples['ALT cover lapsed or missing: refuse on cover, offer paid visit'] if not any(valid(w, G.value(SAF[t], SAF.openedOn).toPython()) and (w, SAF.coversWorkType, G.value(SAF[t], SAF.requiresWorkType)) in G for w in G.objects(G.value(SAF[t], SAF.concerns), SAF.coveredBy)))}")
