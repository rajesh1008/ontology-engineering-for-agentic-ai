"""Chapter 106 lab: a linked-pedigree trail and a trace_serial tool.
Saffron and every organisation here are fictional. Run from code/lab-pack:
    python labs/ch106_pedigree.py
"""
import re, datetime as dt
from pathlib import Path
from rdflib import Graph, Namespace, Literal, RDF, URIRef
from pyshacl import validate

HERE = Path(__file__).resolve().parent / "ch106"
PED = Namespace("https://example.org/saffron/pedigree#"); SAF = Namespace("https://example.org/saffron#")
G = Graph(); G.parse(HERE / "pedigree.ttl")
G.parse(Path(__file__).resolve().parents[1] / "pack/data.ttl")          # to name the appliance and owner
SH = Graph(); SH.parse(HERE / "shapes.ttl")
short = lambda u: str(u).split("#")[-1]
name = lambda o: str(G.value(o, PED.name) or short(o))
d = lambda x: x.toPython() if x is not None else None

print(f"Loaded {len(G)} triples (pedigree trail + Saffron pack data)")

# ---------- 1. structural check: are the pedigrees certified records?
ok, _, txt = validate(G, shacl_graph=SH)
print("\n1. SHACL on the pedigrees as published: conforms =", ok)
P = Graph(); P += G
P.add((PED.doc_PL_118, RDF.type, PED.Pedigree)); P.add((PED.doc_PL_118, PED.createdBy, PED.coastline))
ok2, rg, _ = validate(P, shacl_graph=SH)
SHN = Namespace("http://www.w3.org/ns/shacl#")
msgs = sorted(str(m) for m in rg.objects(None, SHN.resultMessage))
print("   ...after someone 'promotes' packing list PL-118 to a Pedigree: conforms =", ok2)
for m in msgs: print("     -", m)

# ---------- 2. the received-pedigree chain, as one property path
print("\n2. Pedigrees reachable upstream from Saffron's final pedigree PED-S03 (hasReceivedPedigree+):")
for r in G.query("""SELECT ?id ?st ?who WHERE { <%s> ped:hasReceivedPedigree+ ?p . ?p ped:id ?id ; ped:creationStatus ?st ; ped:createdBy ?o . ?o ped:name ?who }
                    ORDER BY ?id""" % PED.PED_S03, initNs={"ped": PED}):
    print(f"   {r.id}  {short(r.st):<12} created by {r.who}")

# ---------- 3. trace_serial
SERIAL = re.compile(r"^IGN-\d{4}$")
def readable(p, purpose): return Literal(purpose) in set(G.objects(p, PED.readableBy))

def trace_serial(official_id, as_of, purpose):
    out = {"input": official_id, "as_of": str(as_of), "purpose": purpose}
    if not SERIAL.match(official_id):
        return {**out, "status": "refused", "reason": "not an official serial; send the mention to review"}
    item = G.value(None, PED.serial, Literal(official_id))
    if item is None:
        docs = [str(G.value(x, PED.title)) for x in G.subjects(PED.mentionsSerial, Literal(official_id))]
        return {**out, "status": "uncertified_document" if docs else "unknown",
                "evidence": docs, "note": "no official item; a mention is not an event"}
    cons = set(G.subjects(PED.contains, item))
    peds = [p for c in cons for p in G.subjects(PED.certifiesConsignment, c) if d(G.value(p, PED.createdOn)) <= as_of]
    exists = lambda q: d(G.value(q, PED.createdOn)) <= as_of
    seen, denied = [], []
    frontier = [p for p in peds if not any(exists(r) for r in G.subjects(PED.hasReceivedPedigree, p))]   # newest pedigrees as of the date
    while frontier:
        p = frontier.pop(0)
        if not readable(p, purpose):
            denied.append((str(G.value(p, PED.id)), name(G.value(p, PED.createdBy)))); continue
        if (G.value(p, PED.certifiesConsignment), PED.contains, item) not in G: continue   # read, but not this item's
        seen.append(p)
        frontier += [q for q in G.objects(p, PED.hasReceivedPedigree) if d(G.value(q, PED.createdOn)) <= as_of]
    visible_cons = {G.value(p, PED.certifiesConsignment) for p in seen}
    hops = []
    for e in G.subjects(RDF.type, PED.TraceEvent):
        if d(G.value(e, PED.on)) > as_of: continue
        c, it = G.value(e, PED.consignment), G.value(e, PED.item)
        rec = G.value(e, PED.recordedBy)
        rec_ok = rec == PED.saffron or any(G.value(p, PED.createdBy) == rec for p in seen)   # partner events only via a readable pedigree of theirs
        if it == item or (c in cons and rec_ok):
            extra = f" -> {G.value(G.value(e, PED.fittedTo), SAF.serialNumber)}" if G.value(e, PED.fittedTo) else ""
            hops.append((d(G.value(e, PED.on)), str(G.value(e, PED.action)), name(G.value(e, PED.custodian)) + extra))
    owners = [name(G.value(p, PED.owner)) for p in sorted(seen, key=lambda p: d(G.value(p, PED.createdOn)))]
    has_initial = any(G.value(p, PED.creationStatus) == PED.initial for p in seen)
    status = "pedigree_complete" if has_initial else ("partial" if seen or hops else "unknown")
    if purpose == "customer-chat": co = ["withheld for this purpose"]
    else: co = sorted({str(G.value(x, PED.serial)) for c in cons if any(G.value(p, PED.certifiesConsignment) == c for p in seen)
                       for x in G.objects(c, PED.contains)} - {official_id})
    return {**out, "status": status,
            "pedigrees": [f"{G.value(p, PED.id)} ({short(G.value(p, PED.creationStatus))}, {name(G.value(p, PED.createdBy))})" for p in seen],
            "not_authorised": [f"{i}: ask {w}" + (" (not needed for this serial)" if has_initial else "") for i, w in denied],
            "custody": [f"{a} {b:<8} {c}" for a, b, c in sorted(hops)],
            "ownership": owners or ["unknown"], "co_shipped": co}

def show(r):
    print(f"\n   trace_serial({r['input']!r}, as_of={r['as_of']}, purpose={r['purpose']!r}) -> {r['status']}")
    for k in ("reason", "note", "evidence", "pedigrees", "not_authorised", "custody", "ownership", "co_shipped"):
        if r.get(k): print(f"     {k:<15}", r[k] if isinstance(r[k], str) else ("\n" + " " * 21).join(map(str, r[k])) if k == "custody" else r[k])

TODAY = dt.date(2026, 11, 28)
print("\n3. trace_serial on the recall table")
for s, p in [("IGN-8841", "quality-investigation"), ("IGN-8842", "quality-investigation"), ("IGN-9100", "quality-investigation"),
             ("the igniter from Tuesday", "quality-investigation"), ("IGN-8841", "customer-chat")]:
    show(trace_serial(s, TODAY, p))
print("\n4. The same serial, asked as of 10 October 2026 (before Saffron received it)")
show(trace_serial("IGN-8841", dt.date(2026, 10, 10), "quality-investigation"))

# ---------- 5. recall: which customer appliances carry an igniter from Delta's consignment CN-7702?
print("\n5. Recall: appliances fitted with a serial from CN-7702, and from CN-5520")
for code in ("CN-7702", "CN-5520"):
    rows = list(G.query("""SELECT ?sn ?cust WHERE { ?c ped:code ?code ; ped:contains ?i . ?e ped:item ?i ; ped:action "fit" ; ped:fittedTo ?u .
                          ?u saf:serialNumber ?sn . OPTIONAL { ?k saf:owns ?u ; saf:name ?cust } }""",
                        initNs={"ped": PED, "saf": SAF}, initBindings={"code": Literal(code)}))
    print(f"   {code}: " + (", ".join(f"{r.sn} (owner {r.cust})" for r in rows) if rows else "no fitted serials on record"))
