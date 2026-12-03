"""Lab 5: the Saffron pack in Neo4j with neosemantics (n10s). Clears the database first."""
from neo4j import GraphDatabase
drv = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "saffron-lab-pw"),
                           notifications_min_severity="OFF")
def q(cypher, **params):
    return [r.data() for r in drv.execute_query(cypher, params).records]
def preview(rdf):
    """Return (labels, properties) of the nodes n10s WOULD create, without writing anything."""
    rec = drv.execute_query("CALL n10s.rdf.preview.inline($t, 'Turtle') YIELD nodes, relationships "
                            "RETURN nodes, relationships", {"t": rdf}).records[0]
    return [(sorted(n.labels), dict(n)) for n in rec["nodes"]], [r.type for r in rec["relationships"]]
def ttl(*files): return "\n".join(open(f).read() for f in files)
DATA = ttl("pack/data.ttl", "pack/bulletins.ttl")

# 1. Clean slate. n10s needs a uniqueness constraint on Resource.uri before any import.
q("MATCH (n) DETACH DELETE n")
q("CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS FOR (r:Resource) REQUIRE r.uri IS UNIQUE")

# 2. Preview, without writing, how one ticket would look under two naming policies
sample = """@prefix saf: <https://example.org/saffron#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:ticket_103 a saf:ServiceTicket ; saf:status "open" ; saf:openedOn "2026-11-28"^^xsd:date ; saf:concerns saf:unit_SN_441 ."""
for policy in ["SHORTEN", "IGNORE"]:
    q("MATCH (c:_GraphConfig) DELETE c")
    q("CALL n10s.graphconfig.init({handleVocabUris: $p})", p=policy)
    nodes, rels = preview(sample)
    labels, props = [n for n in nodes if n[0]][0]
    print(f"{policy:<8} labels={labels} props={sorted(props)} rels={rels}")
q("MATCH (c:_GraphConfig) DELETE c")

# 3. Multivalued literals: the default keeps one value; ARRAY keeps them all
f12 = """@prefix saf: <https://example.org/saffron#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> .
saf:F12 skos:altLabel "fridge warm"@en , "no cooling"@en ."""
for mode in ["OVERWRITE", "ARRAY"]:
    q("MATCH (c:_GraphConfig) DELETE c")
    q("CALL n10s.graphconfig.init({handleVocabUris: 'IGNORE', handleMultival: $m, keepLangTag: false})", m=mode)
    nodes, _ = preview(f12)
    print(f"handleMultival={mode:<9} F12.altLabel -> {nodes[0][1].get('altLabel')}")

# 4. The real import: IGNORE namespaces, ARRAY only for the SKOS labels that can repeat
q("MATCH (c:_GraphConfig) DELETE c")
q("""CALL n10s.graphconfig.init({handleVocabUris: 'IGNORE', handleMultival: 'ARRAY',
      multivalPropList: ['http://www.w3.org/2004/02/skos/core#altLabel',
                         'http://www.w3.org/2004/02/skos/core#prefLabel'], keepLangTag: false})""")
onto = q("CALL n10s.onto.import.inline($t, 'Turtle') YIELD terminationStatus, triplesLoaded "
         "RETURN terminationStatus, triplesLoaded", t=ttl("pack/saffron-core.ttl"))
skos = q("CALL n10s.skos.import.inline($t, 'Turtle') YIELD terminationStatus, triplesLoaded "
         "RETURN terminationStatus, triplesLoaded", t=ttl("pack/saffron-core.ttl"))
data = q("CALL n10s.rdf.import.inline($t, 'Turtle') YIELD terminationStatus, triplesLoaded, triplesParsed "
         "RETURN terminationStatus, triplesLoaded, triplesParsed", t=DATA)
print("onto import:", onto[0], "\nskos import:", skos[0], "\ndata import:", data[0])
print("F12 after import:", q("MATCH (f {uri: $u}) RETURN labels(f) AS labels, f.name AS name, f.prefLabel AS pref, f.altLabel AS alt",
                             u="https://example.org/saffron#F12")[0])
print("Refrigerator ->", q("MATCH ({uri: $u})-[r]->(b) RETURN type(r) AS rel, b.name AS target",
                          u="https://example.org/saffron#Refrigerator"))
print("labels:", {r["l"]: r["n"] for r in q("MATCH (n) UNWIND labels(n) AS l RETURN l, count(*) AS n ORDER BY l")})

# 5. What types did the dates and strings get?
print(q("MATCH (t:ServiceTicket {uri: $u}) RETURN valueType(t.openedOn) AS openedOn, valueType(t.status) AS status",
        u="https://example.org/saffron#ticket_103")[0])

# 6. A competency question in Cypher, with dates: who may do the gas job on ticket 103 on 3 December?
print(q("""
MATCH (t:ServiceTicket {uri: $u})-[:concerns]->(:Appliance)-[:ofModel]->(m:ProductModel),
      (t)-[:raisedBy]->(cust)-[:livesIn]->(city:City),
      (t)-[:requiresWorkType]->(wt),
      (tech:Technician)-[:certifiedFor]->(m), (tech)-[:servesCity]->(city)
OPTIONAL MATCH (c:Certification)-[:holder]->(tech), (c)-[:scope]->(wt)
WITH tech, c, date($day) AS day
RETURN tech.name AS technician, c.name AS cert, c.validUntil AS until,
       (c IS NOT NULL AND c.validFrom <= day <= c.validUntil) AS eligible
ORDER BY technician""", u="https://example.org/saffron#ticket_103", day="2026-12-03"))

# 7. Category inference over the imported SKOS hierarchy: which models are 'Cooling' products?
print(q("""MATCH (cat:Class {name: 'Cooling'})
CALL n10s.inference.nodesInCategory(cat, {inCatRel: 'hasCategory', subCatRel: 'SCO'}) YIELD node
RETURN collect(node.name) AS cooling_models"""))
print(q("""MATCH (m:ProductModel)-[:hasCategory]->(c:Class {name: 'Cooling'})
RETURN collect(m.name) AS direct_only"""))

# 8. Bulletins in the graph: current guidance for the hob's fault, and the superseded one it replaced
print(q("""MATCH (t:ServiceTicket {uri: $u})-[:hasFault]->(f), (t)-[:concerns]->()-[:ofModel]->(m)
MATCH (b:ServiceBulletin)-[:addressesFault]->(f), (b)-[:appliesToModel]->(m)
OPTIONAL MATCH (b)-[:isReplacedBy]->(newer)
RETURN b.name AS bulletin, b.status AS status, newer.name AS replaced_by ORDER BY bulletin""",
        u="https://example.org/saffron#ticket_103"))

# 9. Retract triples: certificate C-91 is withdrawn (a fictional event)
retract = """@prefix saf: <https://example.org/saffron#> .
saf:cert_C91 saf:holder saf:tech_meera ."""
print(q("CALL n10s.rdf.delete.inline($t, 'Turtle') YIELD terminationStatus, triplesDeleted "
        "RETURN terminationStatus, triplesDeleted", t=retract)[0])
print(q("MATCH (:Technician {name:'Meera Joshi'})<-[:holder]-(c) RETURN count(c) AS meera_certs")[0])

# 10. Export back to RDF and look at what came out
out = q("""CALL n10s.rdf.export.cypher('MATCH (t:Technician {name: "Dev Malhotra"})-[r:servesCity]->(c) RETURN t, r, c', {})
YIELD subject, predicate, object RETURN subject, predicate, object ORDER BY predicate LIMIT 4""")
for t in out: print("   ", t["subject"], t["predicate"], t["object"])

# 11. Core SHACL inside Neo4j. With IGNORE, shapes use n10s's neutral namespace for labels and properties.
shapes = """@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix neo: <neo4j://graph.schema#> .
neo:CertShape a sh:NodeShape ; sh:targetClass neo:Certification ;
  sh:property [ sh:path neo:holder ; sh:minCount 1 ; sh:maxCount 1 ] .
neo:TicketShape a sh:NodeShape ; sh:targetClass neo:ServiceTicket ;
  sh:property [ sh:path neo:status ; sh:in ("open" "scheduled" "resolved" "cancelled") ] ."""
q("CALL n10s.validation.shacl.import.inline($s, 'Turtle')", s=shapes)
q("MATCH (t:ServiceTicket {uri: $u}) SET t.status = 'pending'", u="https://example.org/saffron#ticket_101")
for r in q("CALL n10s.validation.shacl.validate() YIELD focusNode, resultPath, propertyShape, offendingValue "
           "RETURN focusNode, resultPath, propertyShape, offendingValue ORDER BY focusNode"):
    print("   ", r)
drv.close()
