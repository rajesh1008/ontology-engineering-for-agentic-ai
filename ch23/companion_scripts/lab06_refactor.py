"""Lab 6: modelling and refactoring the Saffron graph in Neo4j (patterns after Misquitta & Willemsen ch3-4)."""
import sys; sys.path.insert(0, "labs")
from neo_common import q, load_pack, drv
print("loaded", load_pack(), "triples")

# 1. Look before you refactor: degree of every node type, and the biggest hubs
print("Step 1 - top hubs by degree:")
for r in q("""MATCH (n) WHERE NOT n:_GraphConfig
WITH n, COUNT { (n)--() } AS deg
RETURN coalesce(n.name, n.uri) AS node, [l IN labels(n) WHERE l <> 'Resource'] AS labels, deg
ORDER BY deg DESC LIMIT 5"""):
    print("  ", r)

# 2. Refactor a relationship type in three stages: concerns -> FOR_APPLIANCE
CQ = """MATCH (t:ServiceTicket {uri: $u})-[:%s]->(a)-[:ofModel]->(m) RETURN a.serialNumber AS serial, m.name AS model"""
U103 = "https://example.org/saffron#ticket_103"
before = q(CQ % "concerns", u=U103)
q("MATCH (t:ServiceTicket)-[old:concerns]->(a:Appliance) MERGE (t)-[:FOR_APPLIANCE]->(a)")       # stage 1: both exist
both = q("MATCH (:ServiceTicket)-[r]->(:Appliance) RETURN type(r) AS type, count(*) AS n ORDER BY type")
after = q(CQ % "FOR_APPLIANCE", u=U103)                                                        # stage 2: queries move
print("Step 2 - stage 1 coexistence:", both, "| same answer after switching query:", before == after, after)
q("MATCH (:ServiceTicket)-[old:concerns]->(:Appliance) DELETE old")                             # stage 3: old goes
print("        stage 3 remaining types:", q("MATCH (:ServiceTicket)-[r]->(:Appliance) RETURN collect(DISTINCT type(r)) AS t")[0])

# 3. Create a node from a property: the certification issuer is a shared entity, not a string
q("CREATE CONSTRAINT issuer_name IF NOT EXISTS FOR (i:Issuer) REQUIRE i.name IS UNIQUE")
q("""MATCH (c:Certification) WHERE c.issuer IS NOT NULL
MERGE (i:Issuer {name: c.issuer}) MERGE (c)-[:ISSUED_BY]->(i) REMOVE c.issuer""")
print("Step 3 - issuers:", q("""MATCH (i:Issuer)<-[:ISSUED_BY]-(c)-[:holder]->(t)
RETURN i.name AS issuer, collect(t.name) AS holders ORDER BY issuer"""))

# 4. Create a node from a relationship: replacedPart becomes a PartFitting event with its own facts
q("""MATCH (v:ServiceVisit)-[r:replacedPart]->(p:Part)
CREATE (f:PartFitting {quantity: 1, source: 'migrated from replacedPart'})
MERGE (v)-[:INCLUDED]->(f) MERGE (f)-[:OF_PART]->(p) DELETE r""")
# a new fact that only the node can carry: the drain pump on visit_ ... came from a recalled batch (fictional)
print("Step 4 - fittings:", q("""MATCH (v:ServiceVisit)-[:INCLUDED]->(f:PartFitting)-[:OF_PART]->(p)
RETURN p.partNumber AS part, count(f) AS fittings ORDER BY fittings DESC, part LIMIT 4"""))
q("""MATCH (:ServiceVisit)-[:INCLUDED]->(f:PartFitting)-[:OF_PART]->(:Part {partNumber: 'P-DP-07'})
WITH f LIMIT 1 SET f.batch = 'DP-2026-07B'""")
print("        recall query:", q("""MATCH (t:ServiceTicket)<-[:attends]-(v)-[:INCLUDED]->(f:PartFitting {batch: 'DP-2026-07B'})
MATCH (t)-[:FOR_APPLIANCE]->(a) RETURN a.serialNumber AS serial, v.visitDate AS fitted"""))

# 5. Separate the object from its state: ticket status history
q("""MATCH (t:ServiceTicket)
CREATE (s:TicketState {status: t.status, from: t.openedOn})
MERGE (t)-[:CURRENT_STATE]->(s) MERGE (t)-[:HAD_STATE]->(s) REMOVE t.status""")
def change_status(uri, status, day):
    q("""MATCH (t:ServiceTicket {uri: $u})-[c:CURRENT_STATE]->(old)
    SET old.until = date($d)
    CREATE (new:TicketState {status: $s, from: date($d)})
    MERGE (t)-[:HAD_STATE]->(new) MERGE (t)-[:CURRENT_STATE]->(new) DELETE c""", u=uri, s=status, d=day)
change_status(U103, "scheduled", "2026-11-29")
change_status(U103, "resolved", "2026-12-03")
AS_OF = """MATCH (t:ServiceTicket {uri: $u})-[:HAD_STATE]->(s)
WHERE s.from <= date($d) AND (s.until IS NULL OR date($d) < s.until) RETURN s.status AS status"""
for d in ["2026-11-28", "2026-12-01", "2026-12-05"]:
    print(f"Step 5 - ticket_103 status as of {d}:", q(AS_OF, u=U103, d=d)[0]["status"])
print("        history:", q("""MATCH (t:ServiceTicket {uri: $u})-[:HAD_STATE]->(s)
RETURN s.status AS status, toString(s.from) AS from, toString(s.until) AS until ORDER BY s.from""", u=U103))

# 6. Direction: store one direction, traverse both. Materialising an inverse doubles the edges.
print("Step 6 - owns edges:", q("MATCH ()-[r:owns]->() RETURN count(r) AS n")[0],
      "| Asha's hob owner via reverse traversal:",
      q("MATCH (a:Appliance {serialNumber: 'SN-441'})<-[:owns]-(c) RETURN c.name AS owner")[0])

# 7. What Community Edition will and will not enforce
for stmt in ["CREATE CONSTRAINT ticket_state IF NOT EXISTS FOR (s:TicketState) REQUIRE s.status IS NOT NULL",
             "CREATE CONSTRAINT part_number IF NOT EXISTS FOR (p:Part) REQUIRE p.partNumber IS UNIQUE"]:
    try:
        q(stmt); print("Step 7 - OK:   ", stmt[18:70])
    except Exception as e:
        print("Step 7 - FAILED:", stmt[18:70], "->", [l for l in str(e).splitlines() if "requires" in l][0][:80])
drv.close()
