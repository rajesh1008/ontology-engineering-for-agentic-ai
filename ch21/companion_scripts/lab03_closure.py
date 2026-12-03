"""Lab 3, part A: what do RDFS and OWL 2 RL add, and why? (rdflib + owlrl)"""
import time
from collections import Counter
from rdflib import Graph, Namespace, RDF, RDFS, OWL
import owlrl

SAF = Namespace("https://example.org/saffron#")
def load(*files):
    g = Graph()
    for f in files: g.parse(f)
    return g
base = load("pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl")

def closure(g, semantics):
    h = Graph()
    for t in g: h.add(t)
    owlrl.DeductiveClosure(semantics, axiomatic_triples=False, datatype_axioms=False).expand(h)
    h.bind("saf", SAF)
    return h

# 1. How much does each regime add?
results = {}
for name, sem in [("RDFS", owlrl.RDFS_Semantics), ("OWL 2 RL", owlrl.OWLRL_Semantics)]:
    t0 = time.perf_counter(); g = closure(base, sem); dt = time.perf_counter() - t0
    results[name] = g
    print(f"{name:<9} {len(base)} -> {len(g)} triples (+{len(g) - len(base)}) in {dt:.2f}s")

# 2. Most of the closure is bookkeeping. Separate it from business facts.
def is_business(t):
    s, p, o = t
    if not str(s).startswith(str(SAF)) or s == o: return False
    if p == RDF.type: return str(o).startswith(str(SAF))      # typed with one of OUR classes
    return str(p).startswith(str(SAF))                       # or linked by one of OUR properties
for name, g in results.items():
    added = [t for t in g if t not in base]
    biz = [t for t in added if is_business(t)]
    kinds = Counter((g.qname(p) + (" " + g.qname(o) if p == RDF.type else "")) for _, p, o in biz)
    print(f"{name}: {len(added)} added, {len(biz)} are business facts: {dict(kinds)}")
    other = Counter((g.qname(p) + (" " + g.qname(o) if p == RDF.type else "")) for t in added if not is_business(t) for _, p, o in [t])
    print(f"   largest bookkeeping groups: {other.most_common(3)}")

# 3. Facts we did not state
rl = results["OWL 2 RL"]
anita = SAF.cust_anita
print("Anita's types, stated:  ", sorted(base.qname(o) for o in base.objects(anita, RDF.type)))
print("Anita's types, inferred:", sorted(rl.qname(o) for o in rl.objects(anita, RDF.type) if str(o).startswith(str(SAF))))
print("unit_SN_441 ownedBy (inverse of owns):", [rl.qname(o) for o in rl.objects(SAF.unit_SN_441, SAF.ownedBy)])

# 4. Explanation by removal: which schema triples does an inference rest on?
schema = load("pack/saffron-core.ttl")
cands = [t for t in schema if t[1] in (RDFS.domain, RDFS.range, RDFS.subClassOf, OWL.inverseOf)]
def without(*drop):
    g = Graph()
    for x in base:
        if x not in drop: g.add(x)
    return closure(g, owlrl.RDFS_Semantics)
for target in [(anita, RDF.type, SAF.Party), (anita, RDF.type, SAF.Customer)]:
    needed = [t for t in cands if target not in without(t)]
    print(f"'{schema.qname(target[0])} a {schema.qname(target[2])}': {len(cands)} schema triples tested one at a time;",
          "needed:", [" ".join(schema.qname(x) for x in t) for t in needed] or "none")
# No single triple is needed for 'Anita is a Customer'. Find the smallest set whose removal kills it.
from itertools import combinations
to_customer = [t for t in cands if t[1] in (RDFS.domain, RDFS.range) and t[2] == SAF.Customer]
print("   axioms that conclude Customer:", [" ".join(schema.qname(x) for x in t) for t in to_customer])
for k in range(2, len(to_customer) + 1):
    hits = [c for c in combinations(to_customer, k) if (anita, RDF.type, SAF.Customer) not in without(*c)]
    if hits:
        print(f"   smallest removal that loses it has {k} triples:",
              [" ".join(schema.qname(x) for x in t) for t in hits[0]])
        break
