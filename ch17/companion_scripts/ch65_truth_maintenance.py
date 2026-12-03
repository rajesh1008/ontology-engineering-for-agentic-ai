"""Chapter 65: Kendall and McGuinness's Section 1.6 (reasoning, truth maintenance, negation) and 1.7 (explanations and
provenance) on one Saffron rule:  eligible(tech, city, work) <- holds a certificate for work, valid on the day,
and serves city.  Three ways to run it after a change arrives (a certificate is revoked):
  A. forward chaining, materialised once, no truth maintenance (a cache of conclusions)
  B. forward chaining with justifications: each conclusion keeps the facts that support it; retract dependants
  C. backward chaining: prove eligible(...) on demand from current facts
Each conclusion carries the four provenance items the book names: source, currency, authoritativeness, method.
Saffron is a fictional teaching case; 'today' is 2026-11-28.  Run from code/lab-pack:  python labs/ch65_truth_maintenance.py"""
from datetime import date
from rdflib import Graph, Namespace, RDF
S = Namespace("https://example.org/saffron#"); TODAY = date(2026, 11, 28)
g = Graph().parse("pack/saffron-core.ttl") + Graph().parse("pack/data.ttl")
loc = lambda x: str(x).split("#")[-1]
def facts(graph):
    certs = {(loc(graph.value(c, S.holder)), loc(graph.value(c, S.scope)), loc(c))
             for c in graph.subjects(RDF.type, S.Certification)
             if date.fromisoformat(str(graph.value(c, S.validFrom))) <= TODAY <= date.fromisoformat(str(graph.value(c, S.validUntil)))}
    serves = {(loc(t), loc(city)) for t, city in graph.subject_objects(S.servesCity)}
    return certs, serves
def forward(graph, justify):
    certs, serves = facts(graph); out = {}
    for tech, work, cid in certs:
        for t2, city in serves:
            if t2 == tech:
                out[(tech, city, work)] = {"support": {("cert", cid), ("serves", tech, city)} if justify else None,
                    "provenance": {"source": f"{cid} + servesCity", "currency": "2026-11-28 load",
                                   "authoritativeness": "issuer register (fictional)", "method": "forward chaining"}}
    return out
def backward(graph, tech, city, work):
    certs, serves = facts(graph)
    sup = [cid for t, w, cid in certs if t == tech and w == work]
    return (bool(sup) and (tech, city) in serves), sup
A = forward(g, justify=False); B = forward(g, justify=True)
print(f"materialised eligibility conclusions today: {len(A)}")
q = ("tech_meera", "pune", "GasIntervention")
print(f"example {q}: provenance {A[q]['provenance']}")
# the change: the register revokes Meera's gas certificate C-91
g.remove((S.cert_C91, None, None))
revoked = {("cert", "cert_C91")}
stale_A = [k for k in A if k[0] == "tech_meera" and k[2] == "GasIntervention"]
B_after = {k: v for k, v in B.items() if not (v["support"] & revoked)}
ok, sup = backward(g, *q)
print(f"\nafter C-91 is revoked:")
print(f"  A cache, no truth maintenance: still holds {len(A)} conclusions; stale ones about Meera's gas work: {stale_A}")
print(f"  B justifications: retracted {len(B) - len(B_after)} conclusion(s) whose support included cert_C91; {len(B_after)} remain")
print(f"  C backward chaining, asked {q}: {ok} (support found: {sup or 'none'})")
print(f"  recompute from scratch: {len(forward(g, False))} conclusions (B matches: {set(B_after) == set(forward(g, False))})")
