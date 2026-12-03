"""Shared helpers for Labs 6, 7 and 10: connect, and load the pack into Neo4j exactly as Lab 5 did."""
from neo4j import GraphDatabase
drv = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "saffron-lab-pw"),
                           notifications_min_severity="OFF")
def q(cypher, **params):
    return [r.data() for r in drv.execute_query(cypher, params).records]
def ttl(*files): return "\n".join(open(f).read() for f in files)

def load_pack(core="pack/saffron-core.ttl"):
    q("MATCH (n) DETACH DELETE n")
    for c in q("SHOW CONSTRAINTS YIELD name RETURN name"): q(f"DROP CONSTRAINT {c['name']}")
    for i in q("SHOW INDEXES YIELD name, type WHERE type <> 'LOOKUP' RETURN name"): q(f"DROP INDEX {i['name']}")
    q("CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS FOR (r:Resource) REQUIRE r.uri IS UNIQUE")
    q("""CALL n10s.graphconfig.init({handleVocabUris: 'IGNORE', handleMultival: 'ARRAY',
          multivalPropList: ['http://www.w3.org/2004/02/skos/core#altLabel',
                             'http://www.w3.org/2004/02/skos/core#prefLabel'], keepLangTag: false})""")
    q("CALL n10s.onto.import.inline($t, 'Turtle')", t=ttl(core))
    q("CALL n10s.skos.import.inline($t, 'Turtle')", t=ttl(core))
    r = q("CALL n10s.rdf.import.inline($t, 'Turtle') YIELD triplesLoaded RETURN triplesLoaded",
          t=ttl("pack/data.ttl", "pack/bulletins.ttl"))
    return r[0]["triplesLoaded"]
