"""Chapter 112 lab: an accountability log in PROV-O, checked with SHACL and queried.
Everything is fictional. Run from code/lab-pack:  python labs/ch112_accountability.py
"""
import datetime as dt
from collections import defaultdict
from pathlib import Path
from rdflib import Graph, Namespace
from pyshacl import validate

HERE = Path(__file__).resolve().parent
ACC = Namespace("https://example.org/accountability#"); SHN = Namespace("http://www.w3.org/ns/shacl#")
G = Graph(); G.parse(HERE / "ch112/log.ttl"); G.parse(HERE / "ch105/meridian.ttl")
SH = Graph(); SH.parse(HERE / "ch112/shapes.ttl")
short = lambda u: str(u).split("#")[-1]
print(f"Loaded {len(G)} triples (log + Meridian situations)")

ok, rg, _ = validate(G, shacl_graph=SH, advanced=True)
by = defaultdict(list)
for r in rg.subjects(SHN.resultMessage, None):
    by[short(rg.value(r, SHN.focusNode))].append((short(rg.value(r, SHN.resultSeverity)), str(rg.value(r, SHN.resultMessage))))
print("\n1. Is every entry an account? conforms =", ok)
for n in ("e1", "e2", "e3", "e4", "e5", "e6", "h1", "h2", "x1", "x2"):
    msgs = by.get(n, [])
    print(f"   {n}: " + ("ok" if not msgs else "; ".join(f"{s}: {m}" for s, m in sorted(msgs))))

print("\n2. 'Who is responsible for the nomination change on C-441?' (e3)")
for r in G.query("""SELECT ?tool ?t ?sys ?who ?role ?used ?ver WHERE { acc:e3 acc:tool ?tool ; prov:startedAtTime ?t ;
      prov:wasAssociatedWith ?s ; acc:approvedBy ?p ; prov:used ?used ; acc:verification ?ver . ?s acc:label ?sys . ?p acc:label ?who ; acc:role ?role }""",
      initNs={"acc": ACC, "prov": Namespace("http://www.w3.org/ns/prov#")}):
    print(f"   {r.tool} at {r.t}\n   system: {r.sys}\n   approved by: {r.who} ({short(r.role)})\n   nominee record: {short(r.used)}; verification: {r.ver}")

print("\n3. Retention: entries past their purpose's retention on 2026-11-28")
today = dt.datetime(2026, 11, 28)
for e in sorted(G.subjects(ACC.purpose, None), key=str):
    t = G.value(e, Namespace("http://www.w3.org/ns/prov#").startedAtTime)
    if t is None: continue
    p = G.value(e, ACC.purpose); days = int(G.value(p, ACC.retainDays)); age = (today - t.toPython()).days
    if age > days: print(f"   {short(e)}  {short(p):<10} age {age} d > {days} d  -> purge or justify")

print("\n4. What does a log reader learn about C-442 (refused on 27 Nov)?")
for r in G.query("""SELECT ?tool ?out ?used WHERE { ?e acc:partyInScope m:C442 ; acc:tool ?tool ; acc:outputClass ?out ; prov:used ?used }""",
      initNs={"acc": ACC, "m": Namespace("https://example.org/meridian#"), "prov": Namespace("http://www.w3.org/ns/prov#")}):
    st = G.value(r.used, Namespace("https://example.org/meridian#").status)
    print(f"   {r.tool} -> {r.out}; consulted {short(r.used)} (status {st}): the log itself now records that C-442 withdrew marketing consent")
