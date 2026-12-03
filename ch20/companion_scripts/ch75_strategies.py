"""Chapter 75 worked example: the two ways of specialising a content pattern that Blomqvist, Hammar and Presutti
report - class-oriented and property-oriented - compared on the questions that decide between them.
Run from code/lab-pack:  python labs/ch75_strategies.py"""
from rdflib import Graph, URIRef
import owlrl
ODP = "https://example.org/odp/agentrole#"
GENERIC = "PREFIX odp: <%s> SELECT ?a ?r WHERE { ?a odp:hasRole ?r }" % ODP
LOCAL = """PREFIX saf: <https://example.org/saffron#> PREFIX odp: <%s>
SELECT ?a ?r WHERE { ?a a saf:Technician ; ?p ?r . ?r a saf:ServiceRole }""" % ODP

def load(spec, with_pattern=True, reason=False):
    g = Graph(); g.parse(f"labs/ch75/{spec}.ttl")
    if with_pattern: g.parse("labs/ch75/agentrole.ttl")
    if reason: owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(g)
    return g
def n(g, q): return len({(r.a, r.r) for r in g.query(q)})
def dangling(g):
    """terms from the pattern namespace used in the file but not defined anywhere in it"""
    used = {t for tr in g for t in tr if isinstance(t, URIRef) and str(t).startswith(ODP)}
    defined = {s for s in g.subjects() if str(s).startswith(ODP)}
    return sorted(str(t).split("#")[1] for t in used - defined)

print(f"{'question':<62} {'class-oriented':>15} {'property-oriented':>18}")
rows = [
 ("1. cross-team query on the PATTERN property, no reasoning", lambda s: n(load(s), GENERIC)),
 ("2. same query with RDFS reasoning (subPropertyOf)",          lambda s: n(load(s, reason=True), GENERIC)),
 ("3. Saffron's own query (technician -> service role)",        lambda s: n(load(s), LOCAL)),
 ("4. DATA triples whose predicate is a pattern term",           lambda s: len([1 for tr in load(s, with_pattern=False) if str(tr[1]).startswith(ODP)])),
 ("5. pattern import removed: Saffron-defined property axioms", lambda s: len([1 for tr in load(s, with_pattern=False) if str(tr[0]).endswith('hasServiceRole')])),
]
for label, f in rows:
    print(f"{label:<62} {str(f('class-oriented')):>15} {str(f('property-oriented')):>18}")
