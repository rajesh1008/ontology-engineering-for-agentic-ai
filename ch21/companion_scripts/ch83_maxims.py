"""Chapter 83 lab: the four maxims as a lint on agent tool outputs, built from the Saffron pack.
Two versions of warranty_status(SN-441, on 2026-12-03): a record dump and a framed answer. Saffron is fictional.
Run from code/lab-pack:  python labs/ch83_maxims.py"""
import json, re
from datetime import date
from pathlib import Path
from rdflib import Graph, Namespace, RDF
ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
G = Graph(); [G.parse(ROOT / "pack" / f) for f in ("saffron-core.ttl", "data.ttl", "bulletins.ttl")]
short = lambda u: str(u).split("#")[-1]
def record(s, depth=1):
    out = {}
    for p, o in sorted(G.predicate_objects(s), key=lambda x: str(x[0])):
        k = short(p) if p != RDF.type else "type"
        v = (record(o, depth - 1) if depth > 0 and str(o).startswith(str(SAF)) and p != RDF.type and (o, None, None) in G else
             (short(o) if str(o).startswith(str(SAF)) else str(o)))
        out.setdefault(k, []).append(v)
    return {k: v[0] if len(v) == 1 else v for k, v in out.items()}
unit = next(G.subjects(SAF.serialNumber, None, unique=True)) if False else G.value(None, SAF.serialNumber, __import__("rdflib").Literal("SN-441"))
owner = G.value(None, SAF.owns, unit)
DAY = date(2026, 12, 3)
# Version A: what a generated CRUD tool returns -- the unit, its links expanded, and the owner record.
dump = {"appliance": record(unit, depth=1), "owner": record(owner, depth=1), "checked_at": "2026-12-03T00:00:00.000000"}
# Version B: the framed answer for the frame 'may this ticket's work be done free of charge on DAY?'
w = G.value(unit, SAF.coveredBy)
covers = sorted(short(x) for x in G.objects(w, SAF.coversWorkType))
framed = {"serial": "SN-441", "on_date": DAY.isoformat(), "plan": str(G.value(w, SAF.plan)),
          "covered_for_gas_intervention": "GasIntervention" in covers and G.value(w, SAF.validFrom).toPython() <= DAY <= G.value(w, SAF.validUntil).toPython(),
          "cover_valid_until": str(G.value(w, SAF.validUntil)), "covered_work_types": covers,
          "source": f"saf:{short(w)} (warranty record)"}
FRAME_FIELDS = {"serial", "on_date", "plan", "covered_for_gas_intervention", "cover_valid_until", "covered_work_types", "source"}
def leaves(d, path=""):
    if isinstance(d, dict):
        for k, v in d.items(): yield from leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(d, list):
        for v in d: yield from leaves(v, path)
    else: yield path, d
RELEVANT = {"serialNumber", "plan", "coversWorkType", "validFrom", "validUntil", "coveredBy"}  # properties the frame needs, under any field name
AMBIG = re.compile(r"(^|\.)(status|date|slot|position|temperature|value|name)$")
def lint(label, payload):
    L = list(leaves(payload)); keys = {p for p, _ in L}
    personal = [p for p, v in L if p.startswith("owner.")]
    relation = sorted({p for p in keys if p.split(".")[-1] not in FRAME_FIELDS | RELEVANT and p.split(".")[0] not in FRAME_FIELDS})
    precision = [p for p, v in L if isinstance(v, str) and re.search(r"T\d\d:\d\d:\d\d\.\d+", v)]
    caveat = "source" in payload
    manner = sorted({p for p in keys if AMBIG.search(p)})
    print(f"\n== {label}: {len(json.dumps(payload))} characters, {len(L)} leaf values")
    print(f"   Quantity  answer to the frame present as one field: {'covered_for_gas_intervention' in payload}")
    print(f"   Quality   false precision: {precision or 'none'}; provenance field: {caveat}")
    print(f"   Relation  fields outside the frame: {len(relation)}{' e.g. ' + str(relation[:6]) if relation else ''}; personal data outside the frame: {sorted(set(personal)) or 'none'}")
    print(f"   Manner    ambiguous field names: {manner or 'none'}")
print("Frame: may the work on ticket_103 (SN-441, gas intervention) be done free of charge on 2026-12-03?")
lint("A. record dump (generated CRUD tool)", dump)
lint("B. framed warranty_status", framed)
print("\nB as returned:\n   " + json.dumps(framed))
