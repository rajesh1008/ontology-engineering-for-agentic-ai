"""Section 2.2 lab: what similarity retrieves, what a typed path decides, and how
reliability compounds. Fictional Saffron data; no language model is called."""
import json, math, re, datetime
from collections import Counter
from math import comb
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import XSD

QUESTION = ("Is the FrostLine 340 fridge on ticket 201 still under warranty "
            "for a warranty visit on 1 December 2026?")
STOP = set("a an the is for on of to and or by it its any your when can be not before from up "
           "with every next still under".split())

def bag(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP)

def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a)
    na = math.sqrt(sum(v * v for v in a.values())); nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0

print("PART A: similarity ranking (bag-of-words cosine, a stand-in for vector search)")
print(f"  question: {QUESTION}")
q = bag(QUESTION)
passages = json.load(open("passages.json"))
ranked = sorted(passages, key=lambda p: -cosine(q, bag(p["title"] + " " + p["text"])))
for rank, p in enumerate(ranked, 1):
    print(f"  {rank}. {p['id']} score={cosine(q, bag(p['title'] + ' ' + p['text'])):.3f}  {p['title']}")
print("  note: no passage names ticket 201, its serial or its purchase date.")

print("\nPART B: typed path over the graph (ticket -> concerns -> appliance -> coveredBy -> warranty)")
SAF = Namespace("https://example.org/saffron#")
g = Graph(); g.parse("saffron_policies.ttl")
ASK = """
PREFIX saf: <https://example.org/saffron#>
SELECT ?appliance ?warranty ?from ?until WHERE {
  ?ticket saf:concerns ?appliance .
  ?appliance saf:coveredBy ?warranty .
  ?warranty saf:validFrom ?from ; saf:validUntil ?until .
}"""
visit = datetime.date(2026, 12, 1)
for t in ["ticket_101", "ticket_201"]:
    rows = list(g.query(ASK, initBindings={"ticket": SAF[t]}))
    for r in rows:
        a, w = r.appliance.split("#")[1], r.warranty.split("#")[1]
        ok = r["from"].toPython() <= visit <= r.until.toPython()
        verdict = "IN FORCE" if ok else "NOT IN FORCE"
        print(f"  {t}: {a} coveredBy {w} {r['from']}..{r.until}; visit {visit} -> {verdict}")
print("  rows found by the path query; a passage about 'warranty' is not one of them.")

print("\nPART C: reliability over repeated trials (pass^k = chance that all k trials succeed)")
print("  If each trial succeeds independently with probability p, pass^k = p**k.")
ks = [1, 2, 4, 8, 16]
print("   p     " + "  ".join(f"k={k:<3}" for k in ks))
for p in [0.99, 0.95, 0.90, 0.80, 0.61]:
    print(f"  {p:.2f}  " + "  ".join(f"{p**k:5.3f}" for k in ks))
print("  Unbiased estimate from n trials with c successes: C(c,k)/C(n,k).")
n, c = 10, 9
for k in [1, 2, 4, 8]:
    print(f"   n={n}, c={c}, k={k}: pass^k estimate = {comb(c, k) / comb(n, k):.3f}")
