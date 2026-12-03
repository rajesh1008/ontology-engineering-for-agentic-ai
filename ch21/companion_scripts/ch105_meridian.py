"""Chapter 105 lab: Meridian's week as pre-action shapes that fail closed.
Meridian Savings and its customers are fictional. Run from code/lab-pack:
    python labs/ch105_meridian.py
"""
import datetime as dt
from pathlib import Path
from rdflib import Graph, Namespace, Literal, RDF, BNode, XSD
from pyshacl import validate

HERE = Path(__file__).resolve().parent / "ch105"
M = Namespace("https://example.org/meridian#"); SHN = Namespace("http://www.w3.org/ns/shacl#")
BASE = Graph(); BASE.parse(HERE / "meridian.ttl")
SH = Graph(); SH.parse(HERE / "shapes.ttl")
print(f"Loaded {len(BASE)} data triples and {len(SH)} shape triples")

def call(kind, data=None, **props):
    """Build one tool-call node, validate it with the shapes, return (conforms, messages)."""
    g = Graph(); g += (data or BASE)
    c = M.call; g.add((c, RDF.type, M[kind]))
    for k, v in props.items():
        for x in (v if isinstance(v, list) else [v]):
            g.add((c, M[k], x))
    ok, rg, _ = validate(g, shacl_graph=SH, advanced=True, focus_nodes=[c], allow_warnings=False)
    msgs = sorted({str(m) for m in rg.objects(None, SHN.resultMessage)})
    return ok, msgs

def show(label, res):
    ok, msgs = res
    print(f"  {label:<62} {'RUN' if ok else 'BLOCKED'}")
    for m in msgs: print(f"      - {m}")

D = lambda s: Literal(s, datatype=XSD.date); T = lambda s: Literal(s, datatype=XSD.dateTime)

print("\nMonday 23 Nov, officer has selected C-441")
show("explainGold(version=Gold_v3)", call("ExplainGoldCall", version=M.Gold_v3, onDate=D("2026-11-23"), sentenceClass=Literal("explanation")))
show("explainGold(version=Gold_v2)  [retriever returned last year's sheet]", call("ExplainGoldCall", version=M.Gold_v2, onDate=D("2026-11-23"), sentenceClass=Literal("explanation")))
show("explainGold(..., sentence 'so you qualify')", call("ExplainGoldCall", version=M.Gold_v3, onDate=D("2026-11-23"), sentenceClass=Literal("eligibility")))
show("recommendGold(customer='Raj')  [a mention]", call("RecommendGoldCall", customer=Literal("Raj"), version=M.Gold_v3, onDate=D("2026-11-23"), atTime=T("2026-11-23T11:00:00")))

print("\nTuesday 24 Nov: policy GS-2026-04 replaced at 14:00; situation job runs at 18:00")
before = Graph(); before += BASE
before.set((M.el1, M.basis, M.GS_2026_04))                       # the store at 15:00 still holds the old derivation
show("recommendGold(C-441) at 11:00, old policy still in force", call("RecommendGoldCall", data=before, customer=M.C441, version=M.Gold_v3, onDate=D("2026-11-24"), atTime=T("2026-11-24T11:00:00")))
show("recommendGold(C-441) at 15:00, before the job", call("RecommendGoldCall", data=before, customer=M.C441, version=M.Gold_v3, onDate=D("2026-11-24"), atTime=T("2026-11-24T15:00:00")))
show("recommendGold(C-441) at 18:30, after the job", call("RecommendGoldCall", customer=M.C441, version=M.Gold_v3, onDate=D("2026-11-24"), atTime=T("2026-11-24T18:30:00")))

print("\nWednesday 25 Nov: 'Am I still eligible for the top-up?' (C-441), two clocks")
Q = """SELECT ?f ?t ?rec WHERE { ?e a m:EligibilitySituation ; m:who m:C441 ; m:product m:TopUp ; m:eligible true ;
        m:validFrom ?f ; m:validTo ?t ; m:recordedOn ?rec . OPTIONAL { ?e m:replacedOn ?rep }
        FILTER (?rec <= ?known && (!BOUND(?rep) || ?rep > ?known)) }"""
for known, label in [("2026-11-25", "as the bank knows it today"), ("2026-03-20", "as the bank knew it on 20 March")]:
    for r in BASE.query(Q, initNs={"m": M}, initBindings={"known": D(known)}):
        on = lambda day: r.f.toPython() <= dt.date.fromisoformat(day) <= r.t.toPython()
        print(f"  {label:<33} record of {r.rec}: window {r.f}..{r.t} | eligible 25 Nov? {on('2026-11-25')} | eligible 15 Jun? {on('2026-06-15')}")

print("\nThursday 26 Nov: 'change my nomination to my sister'")
show("changeNomination(C-441, nominee='my sister')", call("ChangeNominationCall", customer=M.C441, nominee=Literal("my sister")))
show("changeNomination(C-441, nominee=P-900)  [no verification yet]", call("ChangeNominationCall", customer=M.C441, nominee=M.P900, justification=Literal("customer request 26 Nov")))
show("changeNomination(C-441, nominee=P-900, verified, justified)", call("ChangeNominationCall", customer=M.C441, nominee=M.P900, verifiedBy=Literal("branch ID check 26 Nov"), justification=Literal("customer request 26 Nov")))

print("\nFriday 27 Nov: 'suggest Gold to everyone who looks like last month's Gold customers'")
send = []
for c in (M.C440, M.C441, M.C442, M.C443, M.C444):
    ok, msgs = call("RecommendGoldCall", customer=c, version=M.Gold_v3, onDate=D("2026-11-27"), atTime=T("2026-11-27T10:00:00"))
    cid = BASE.value(c, M.id)
    print(f"  {cid}  {'send' if ok else 'drop'}  " + ("; ".join(msgs) if msgs else ""))
    if ok: send.append(str(cid))
print(f"  send list: {send}  ({len(send)} of 5)")
