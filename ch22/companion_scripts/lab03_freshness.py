"""Lab 3, part C: materialise inferences or compute them at query time? Correctness and freshness, measured.
Question throughout: who is a Party?"""
import time, owlrl
from rdflib import Graph, Namespace, RDF
SAF = Namespace("https://example.org/saffron#")
FILES = ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]
def load():
    g = Graph()
    for f in FILES: g.parse(f)
    return g
PFX = "PREFIX saf: <https://example.org/saffron#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
Q_ASSERTED = PFX + "SELECT DISTINCT ?x WHERE { ?x a saf:Party }"
Q_SUBCLASS = PFX + "SELECT DISTINCT ?x WHERE { ?x a/rdfs:subClassOf* saf:Party }"
Q_REWRITE = PFX + """SELECT DISTINCT ?x WHERE {
  { ?x a ?c } UNION { ?x ?p ?o . ?p rdfs:domain ?c } UNION { ?s ?p ?x . ?p rdfs:range ?c }
  ?c rdfs:subClassOf* saf:Party }"""
def n(g, q): return len(list(g.query(q)))
raw = load()
t0 = time.perf_counter(); mat = load(); owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(mat); tm = time.perf_counter() - t0
print(f"C1 who is a Party? (raw graph {len(raw)} triples; RL closure {len(mat)} triples, built in {tm:.2f}s)")
for label, g, q in [("asserted type only, raw graph", raw, Q_ASSERTED), ("subclass path at query time", raw, Q_SUBCLASS),
                    ("subclass + domain/range rewrite at query time", raw, Q_REWRITE), ("materialised RL closure", mat, Q_ASSERTED)]:
    t0 = time.perf_counter(); c = n(g, q); print(f"   {label:<46} {c:>3}  ({(time.perf_counter()-t0)*1000:.0f} ms)")

# C2. A new customer arrives, untyped, as Anita did
new = [(SAF.cust_ravi, SAF.livesIn, SAF.pune), (SAF.cust_ravi, SAF.owns, SAF.unit_SN_441)]
for t in new: raw.add(t); mat.add(t)
print("C2 after adding cust_ravi (livesIn, owns; no type):")
print(f"   query-time rewrite on raw graph               {n(raw, Q_REWRITE):>3}")
print(f"   materialised graph, not yet recomputed         {n(mat, Q_ASSERTED):>3}  <- stale")
t0 = time.perf_counter(); owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(mat); tr = time.perf_counter() - t0
print(f"   materialised graph, recomputed in {tr:.2f}s        {n(mat, Q_ASSERTED):>3}")

# C3. A fact is withdrawn: Anita's ownership and city are deleted (she closed her account)
for t in list(raw.triples((SAF.cust_anita, None, None))): raw.remove(t)
for t in list(raw.triples((None, SAF.raisedBy, SAF.cust_anita))): raw.remove(t)
for t in list(mat.triples((SAF.cust_anita, SAF.owns, None))) + list(mat.triples((SAF.cust_anita, SAF.livesIn, None))) \
         + list(mat.triples((None, SAF.raisedBy, SAF.cust_anita))): mat.remove(t)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(mat)
print("C3 after deleting Anita's stated facts:")
print(f"   query-time rewrite on raw graph               {n(raw, Q_REWRITE):>3}")
print(f"   materialised graph, deleted + re-expanded      {n(mat, Q_ASSERTED):>3}  "
      f"(Anita still a Party: {(SAF.cust_anita, RDF.type, SAF.Party) in mat})")
fresh = load()
for t in list(fresh.triples((SAF.cust_anita, None, None))): fresh.remove(t)
for t in list(fresh.triples((None, SAF.raisedBy, SAF.cust_anita))): fresh.remove(t)
for t in new: fresh.add(t)
t0 = time.perf_counter(); owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(fresh); tf = time.perf_counter() - t0
print(f"   closure rebuilt from the changed sources       {n(fresh, Q_ASSERTED):>3}  (in {tf:.2f}s)")
