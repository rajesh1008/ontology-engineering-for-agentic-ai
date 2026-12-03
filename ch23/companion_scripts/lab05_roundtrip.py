"""Lab 5 (Chapter 92), Step 12: the round trip measured on the whole instance graph.
Import data.ttl + bulletins.ttl with Lab 5's settings, export everything with n10s, map the vocabulary back to
saf:, and compare triple by triple with the source files."""
import sys
from collections import Counter
sys.path.insert(0, "labs")
from neo_common import q, load_pack
from rdflib import Graph, URIRef, Literal, RDF, XSD
from rdflib.namespace import split_uri
SAF = "https://example.org/saffron#"; SCH = "neo4j://graph.schema#"
loaded = load_pack()
src = Graph()
for f in ["pack/data.ttl", "pack/bulletins.ttl"]: src.parse(f)
rows = q("""CALL n10s.rdf.export.cypher('MATCH (n:Resource) WHERE n.uri STARTS WITH "https://example.org/saffron#"
            OPTIONAL MATCH (n)-[r]->(m) RETURN n, r, m', {})
            YIELD subject, predicate, object, isLiteral, literalType, literalLang
            RETURN subject, predicate, object, isLiteral, literalType, literalLang""")
def remap(u):
    return URIRef(SAF + u[len(SCH):]) if u.startswith(SCH) else URIRef(u)
out = Graph()
for r in rows:
    s, p = URIRef(r["subject"]), remap(r["predicate"])
    if r["isLiteral"]:
        dt = URIRef(r["literalType"]) if r["literalType"] else None
        if dt == XSD.string: dt = None            # RDF 1.1: a plain literal *is* an xsd:string
        o = Literal(r["object"], lang=r["literalLang"] or None) if r["literalLang"] else Literal(r["object"], datatype=dt)
    else:
        o = remap(r["object"])
    out.add((s, p, o))
subjects = set(src.subjects())
schema_side = len([t for t in out if t[0] not in subjects])
for t in [t for t in out if t[0] not in subjects]: out.remove(t)
print(f"export triples about ontology nodes (classes, properties, SKOS) set aside: {schema_side}")
same = src & out; lost = src - out; extra = out - src
print(f"import: {loaded} triples loaded; export: {len(out)} triples; source: {len(src)} triples")
print(f"identical after mapping the vocabulary back: {len(same)}; in source only: {len(lost)}; in export only: {len(extra)}")
# explain the differences
def key(t):
    s, p, o = t; return p.n3().replace("<" + SAF, "saf:").rstrip(">") if str(p).startswith(SAF) else p.n3()
lost_by = Counter(key(t) for t in lost); extra_by = Counter(key(t) for t in extra)
print("in source only, by predicate:", lost_by.most_common(6))
print("in export only, by predicate:", extra_by.most_common(6))
# are the 'lost' literals present with a different datatype?
plain = {(s, p, str(o)) for s, p, o in out if isinstance(o, Literal)}
retyped = [t for t in lost if isinstance(t[2], Literal) and (t[0], t[1], str(t[2])) in plain]
print(f"source literals present in the export with a different datatype: {len(retyped)}")
for s, p, o in sorted(retyped)[:3]:
    o2 = next(x for x in out.objects(s, p) if str(x) == str(o))
    print(f"   {s.split('#')[1]} {p.split('#')[1]}: source {o.n3()}  export {o2.n3()}")
q("MATCH (n) DETACH DELETE n")
