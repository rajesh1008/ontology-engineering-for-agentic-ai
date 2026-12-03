"""Chapter 107 lab: an officer's briefing that states completeness, respects markings and never invents a link.
The desk, cases, people and contractors are fictional. Run from code/lab-pack:  python labs/ch107_desk.py
"""
import re
from pathlib import Path
from rdflib import Graph, Namespace, Literal, RDF
from rank_bm25 import BM25Okapi

D = Namespace("https://example.org/desk#")
G = Graph(); G.parse(Path(__file__).resolve().parent / "ch107/case.ttl")
NS = {"d": D}; short = lambda u: str(u).split("#")[-1]
CLEAR = {"officer_A": {"official"}, "officer_B": {"official", "restricted"}}
docs = sorted(G.subjects(D.text, None), key=str)
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
bm = BM25Okapi([tok(str(G.value(m, D.text))) for m in docs])

def naive_context(q, k=3):
    sc = bm.get_scores(tok(q)); return [docs[i] for i in sorted(range(len(docs)), key=lambda i: -sc[i])[:k]]

def brief(case, officer, q):
    out = {"case": short(case), "officer": officer}
    ct = G.value(case, D.type)
    answered, missing = [], []
    for cq in sorted(G.objects(ct, D.cq), key=str):
        ok = G.query("PREFIX d: <%s> " % D + str(G.value(cq, D.ask)), initBindings={"case": case}).askAnswer
        (answered if ok else missing).append(str(G.value(cq, D.text)))
    out["completeness"] = f"{len(answered)}/{len(answered) + len(missing)} competency questions answered"
    out["missing"] = missing
    sc = bm.get_scores(tok(q))
    allowed = [m for m in docs if G.value(m, D.onCase) == case and str(G.value(m, D.marking)) in CLEAR[officer]]
    out["documents"] = [f"{short(m)} ({G.value(m, D.date)})" for m in sorted(allowed, key=lambda m: -sc[docs.index(m)])]
    subj = G.value(case, D.subject)
    out["identity"] = [f"PROPOSED, not accepted: {G.value(p, D.left).n3(G.namespace_manager)} ~ {G.value(p, D.right).n3(G.namespace_manager)} ({G.value(p, D.evidence)})"
                       for p in G.subjects(D.left, subj) if (p, RDF.type, D.ProposedLink) in G]
    out["proposed_events"] = [f"{short(e)} {short(G.value(e, RDF.type))} on {G.value(e, D.on)} is proposed, not accepted"
                              for e in G.subjects(D.onCase, case) if str(G.value(e, D.status)) == "proposed"]
    return out

print("1. What does a naive retriever put in the context for officer A's question?")
q = "What do we know about Riverside Builders scaffolding at Site 12?"
for m in naive_context(q):
    print(f"   {short(m)}  case {short(G.value(m, D.onCase))}  marking {G.value(m, D.marking)}")
print("\n2. The briefing tool for case K101, officer A (cleared: official)")
for k, v in brief(D.K101, "officer_A", q).items(): print(f"   {k:<16} {v}")

print("\n3. 'How many open referrals mention contractor C-19?' as a defined count")
for r in G.query("""SELECT (COUNT(?k) AS ?n) (GROUP_CONCAT(?id; separator=', ') AS ?ids) WHERE {
      ?k a d:Case ; d:subject d:C19 ; d:status "open" . BIND(STRAFTER(STR(?k), '#') AS ?id) }""", initNs=NS):
    print(f"   accepted subject = C19, status = open: {r.n} ({r.ids})")
for r in G.query("""SELECT (COUNT(?k) AS ?n) WHERE { { ?k d:subject d:C19 } UNION { ?l a d:ProposedLink ; d:left d:C19 ; d:right ?o . ?k d:subject ?o }
      ?k d:status "open" }""", initNs=NS):
    print(f"   if the proposed C19 ~ C23 link were treated as identity: {r.n}  <- includes a restricted case")

print("\n4. 'Are Riverside Builders and Riverside Build Co the same company?'")
acc = G.query("ASK { ?l a d:AcceptedLink ; d:left d:C19 ; d:right d:C23 }", initNs=NS).askAnswer
print(f"   accepted identity link: {acc}")
for p in G.subjects(D.left, D.C19):
    print(f"   proposal {short(p)}: status {G.value(p, D.status)}; evidence: {G.value(p, D.evidence)}")
print("   answer: not established; a proposal is in review; the tool does not merge")
