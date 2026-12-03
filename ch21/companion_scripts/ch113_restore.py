"""Chapter 113 lab: a layer-aware backup and restore drill, and an injection test, on the Saffron pack.
In-memory rdflib only: no shared Neo4j is touched. Saffron is fictional.
Run from code/lab-pack:  python labs/ch113_restore.py
"""
import csv
from rdflib.compare import to_isomorphic
from pathlib import Path
from rdflib import Dataset, Graph, Namespace, Literal, URIRef, RDF, XSD

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#"); L = Namespace("https://example.org/saffron/layer/")
MAP = Namespace("https://example.org/saffron/map#")
LAYERS = ["tbox", "official", "mappings", "justifications", "index"]

def fp(g):  # order-independent fingerprint of a graph
    if not len(g): return "empty"
    return str(to_isomorphic(g).graph_digest())[:12]        # blank-node-safe digest

def build():
    ds = Dataset()
    ds.graph(L["tbox"]).parse(ROOT / "pack/saffron-core.ttl")
    ds.graph(L["official"]).parse(ROOT / "pack/data.ttl")
    m = ds.graph(L["mappings"])
    off = ds.graph(L["official"])
    for row in csv.DictReader(open(ROOT / "pack/sources/tickets_export.csv")):
        unit = off.value(None, SAF.serialNumber, Literal(row["serial"]))
        if unit is not None: m.add((MAP[row["ticket"]], MAP.legacyTicketFor, unit))
    reindex(ds)
    return ds

def reindex(ds):  # the derived layer: a label lexicon, rebuilt from official
    idx = ds.graph(L["index"]); idx.remove((None, None, None))
    for s, o in ds.graph(L["official"]).subject_objects(SAF.name): idx.add((s, MAP.lexKey, Literal(str(o).lower())))

def backup(ds, layers):
    return {l: ds.graph(L[l]).serialize(format="nt") for l in layers}

def restore(ds, snaps):   # snaps: {layer: ntriples text}
    for l, text in snaps.items():
        g = ds.graph(L[l]); g.remove((None, None, None)); g.parse(data=text, format="nt")

def state(ds, tag):
    print(f"   {tag:<34} " + "  ".join(f"{l}={len(ds.graph(L[l]))}" for l in LAYERS))

def canaries(ds):
    off, m = ds.graph(L["official"]), ds.graph(L["mappings"])
    asha = SAF.cust_asha
    checks = {
        "C1 visit V-901 for ticket_103 exists (write survives)": (SAF.visit_901, RDF.type, SAF.ServiceVisit) in off,
        "C2 legacy ticket T-144 resolves to an appliance": m.value(MAP["T-144"], MAP.legacyTicketFor) is not None,
        "C3 erased email for Asha stays erased": off.value(asha, SAF.email) is None,
        f"C4 every justification points at an official subject ({len(ds.graph(L['justifications']))} triples checked)": all((s2, None, None) in off for s2 in ds.graph(L["justifications"]).objects(None, MAP.about)),
        "C5 index rebuilt from official (sizes agree)": len(ds.graph(L["index"])) == len(list(off.subject_objects(SAF.name))),
    }
    for k, v in checks.items(): print(f"     {'PASS' if v else 'FAIL'}  {k}")
    return all(checks.values())

ds = build()
print("1. The drill timeline (triple counts per layer)")
state(ds, "Sunday: built")
B_sun = backup(ds, LAYERS)
# Monday: an official write, a new legacy mapping, a justification
off, m, j = ds.graph(L["official"]), ds.graph(L["mappings"]), ds.graph(L["justifications"])
off.add((SAF.visit_901, RDF.type, SAF.ServiceVisit)); off.add((SAF.visit_901, SAF.forTicket, SAF.ticket_103))
off.add((SAF.visit_901, SAF.visitDate, Literal("2026-11-30", datatype=XSD.date)))
off.add((SAF.cust_asha, SAF.email, Literal("asha@example.org")))
m.add((MAP["T-144"], MAP.legacyTicketFor, SAF.unit_SN_441))
j.add((MAP.j1, MAP.about, SAF.visit_901)); j.add((MAP.j1, MAP.note, Literal("booked by dispatcher after triage h1")))
reindex(ds); state(ds, "Monday: visit, mapping, justification")
B_tue = backup(ds, ["tbox", "official"])          # Tuesday's job was configured for two layers only
state(ds, "Tuesday: partial backup (tbox, official)")
# Wednesday: erasure request -> forget the email, and journal it
off.remove((SAF.cust_asha, SAF.email, None))
JOURNAL = [("forget", SAF.cust_asha, SAF.email)]
state(ds, "Wednesday: email erased (journalled)")

print("\n2. Thursday: the store is lost. Naive restore = newest backup of each layer")
ds2 = Dataset(); restore(ds2, {**{l: B_sun[l] for l in LAYERS}, **B_tue})
state(ds2, "after naive restore")
ok1 = canaries(ds2)

print("\n3. Layer-aware restore: same backups, plus the journal of what must not be undone, plus rebuilds")
ds3 = Dataset(); restore(ds3, {**{l: B_sun[l] for l in LAYERS}, **B_tue})
for op, s, p in JOURNAL:
    if op == "forget": ds3.graph(L["official"]).remove((s, p, None))
reindex(ds3)
state(ds3, "after journal replay + reindex")
ok2 = canaries(ds3)
print("   still lost and must be re-entered from source:",
      "mapping T-144" if ds3.graph(L["mappings"]).value(MAP["T-144"], MAP.legacyTicketFor) is None else "-",
      "| justification j1" if not len(ds3.graph(L["justifications"])) else "")

print("\n4. Fingerprints: a restore is verified by comparison, not by 'it started'")
for l in LAYERS:
    print(f"   {l:<15} Wednesday-live {fp(ds.graph(L[l]))}   restored {fp(ds3.graph(L[l]))}   {'same' if fp(ds.graph(L[l])) == fp(ds3.graph(L[l])) else 'DIFFERENT'}")

print("\n5. Injection: an officer's text pasted into a query vs passed as a parameter")
G = ds.graph(L["official"])
user = 'Asha Menon" || true || "'
concat = 'PREFIX saf: <https://example.org/saffron#> SELECT ?c WHERE { ?c a saf:Customer ; saf:name ?n . FILTER (?n = "' + user + '") }'
param = 'PREFIX saf: <https://example.org/saffron#> SELECT ?c WHERE { ?c a saf:Customer ; saf:name ?n . FILTER (?n = ?q) }'
print(f"   input: {user!r}")
print(f"   concatenated query returned {len(list(G.query(concat)))} customers")
print(f"   parameterised query returned {len(list(G.query(param, initBindings={'q': Literal(user)})))} customers")
print(f"   parameterised, honest input 'Asha Menon' returned {len(list(G.query(param, initBindings={'q': Literal('Asha Menon')})))}")
