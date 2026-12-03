"""Lab 7: query tuning, search and security basics on Neo4j Community (after Misquitta & Willemsen ch5-7)."""
import sys, time; sys.path.insert(0, "labs")
from neo4j import GraphDatabase, Query, READ_ACCESS
from neo_common import q, load_pack, drv

print("loaded", load_pack(), "triples")

# 0. Scale up: 200,000 synthetic appliances (label LoadTest) so plans have something to chew on
t0 = time.time()
with drv.session() as s:
    s.run("""MATCH (m:ProductModel) WITH collect(m) AS models
    UNWIND range(1, 200000) AS i
    CALL (i, models) { WITH models[i % size(models)] AS m
      CREATE (a:Appliance:LoadTest {serialNumber: 'LT-' + toString(100000 + i)})-[:ofModel]->(m)
    } IN TRANSACTIONS OF 20000 ROWS""").consume()
print("Step 0 - appliances now:", q("MATCH (a:Appliance) RETURN count(a) AS n")[0]["n"],
      f"(load took {time.time() - t0:.1f}s)")

def profile(cypher, **params):
    """Run PROFILE and return operators (top-down), total db hits and rows."""
    with drv.session() as s:
        summ = s.run("PROFILE " + cypher, params).consume()
    ops, hits = [], 0
    def walk(p, depth=0):
        nonlocal hits
        hits += p.get("dbHits", 0)
        ops.append(("  " * depth) + p["operatorType"].split("@")[0] + f" rows={p.get('rows')} hits={p.get('dbHits')}")
        for c in p.get("children", []): walk(c, depth + 1)
    walk(summ.profile)
    return ops, hits, summ.result_available_after + summ.result_consumed_after

# 1. Anchors: the same lookup three ways
for title, cy in [("no label", "MATCH (a) WHERE a.serialNumber = $s RETURN a.uri"),
                  ("label only", "MATCH (a:Appliance) WHERE a.serialNumber = $s RETURN a.uri")]:
    ops, hits, ms = profile(cy, s="SN-441")
    print(f"Step 1 - {title}: total db hits {hits}, {ms} ms"); [print("     ", o) for o in ops]
q("CREATE INDEX appliance_serial IF NOT EXISTS FOR (a:Appliance) ON (a.serialNumber)")
q("CALL db.awaitIndexes(60)")
ops, hits, ms = profile("MATCH (a:Appliance) WHERE a.serialNumber = $s RETURN a.uri", s="SN-441")
print(f"Step 1 - label + index: total db hits {hits}, {ms} ms"); [print("     ", o) for o in ops]

# 2. Degree: counting appliances per model by expansion vs by stored degree
for title, cy in [("expand and count", "MATCH (m:ProductModel)<-[:ofModel]-(a) WITH m, count(a) AS n WHERE n > 25000 RETURN m.name, n"),
                  ("COUNT{} (getDegree)", "MATCH (m:ProductModel) WHERE COUNT { (m)<-[:ofModel]-() } > 25000 RETURN m.name, COUNT { (m)<-[:ofModel]-() } AS n")]:
    ops, hits, ms = profile(cy)
    print(f"Step 2 - {title}: total db hits {hits}, {ms} ms; operators:", [o.strip().split()[0] for o in ops])
print("        answer:", q("MATCH (m:ProductModel) WHERE COUNT { (m)<-[:ofModel]-() } > 25000 RETURN m.name AS model, COUNT { (m)<-[:ofModel]-() } AS n ORDER BY model"))

# 3. Eagerness: plans that must materialise everything first
with drv.session() as s:
    plan = s.run("EXPLAIN MATCH (a:Appliance:LoadTest) SET a.checked = true WITH a MATCH (b:Appliance) WHERE b.checked RETURN count(b)").consume().plan
def opnames(p): return [p["operatorType"].split("@")[0]] + [x for c in p.get("children", []) for x in opnames(c)]
print("Step 3 - read-after-write plan contains:", [o for o in opnames(plan) if "Eager" in o])
with drv.session() as s:
    plan = s.run("EXPLAIN MATCH (m:ProductModel)<-[:ofModel]-(a) RETURN m.name, collect(a.serialNumber)[0..3] ORDER BY m.name").consume().plan
print("        aggregation plan contains:", [o for o in opnames(plan) if "Eager" in o or "Sort" in o])

# 4. Injection: an agent tool that builds Cypher from user text
evil = "nobody' OR true WITH DISTINCT 1 AS x MATCH (c:Customer) RETURN c.name AS leaked //"
concat = "MATCH (a:Appliance) WHERE a.serialNumber = '" + evil + "' RETURN a.serialNumber AS leaked"
leaked = q(concat)
print("Step 4 - concatenated query returned", len(leaked), "rows, e.g.", [r["leaked"] for r in leaked[:3]])
print("        parameterised query returned", q("MATCH (a:Appliance) WHERE a.serialNumber = $s RETURN a.serialNumber", s=evil))

# 5. Read-only sessions and timeouts for agent tools
with drv.session(default_access_mode=READ_ACCESS) as s:
    try:
        s.execute_read(lambda tx: tx.run("CREATE (:Note {text: 'agent was here'})").consume())
        print("Step 5 - write in read session: allowed (!)")
    except Exception as e:
        print("Step 5 - write in read transaction refused:", type(e).__name__, "-", str(e).split("message: ")[-1][:70])
heavy = Query("MATCH (a:Appliance:LoadTest), (b:Appliance:LoadTest) WHERE a.serialNumber < b.serialNumber RETURN count(*)", timeout=1.0)
t0 = time.time()
with drv.session() as s:
    try:
        s.run(heavy).consume(); print("        heavy query finished")
    except Exception as e:
        print(f"        heavy cartesian query stopped after {time.time() - t0:.1f}s:", type(e).__name__, "-", getattr(e, "code", ""))

# 6. Users on Community: authentication yes, custom roles no
for stmt in ["CREATE USER agent_reader IF NOT EXISTS SET PASSWORD 'reader-pw-2026' CHANGE NOT REQUIRED",
             "CREATE ROLE agent_read_only IF NOT EXISTS"]:
    try:
        with drv.session(database="system") as s: s.run(stmt).consume()
        print("Step 6 - OK:    ", stmt[:40])
    except Exception as e:
        print("Step 6 - FAILED:", stmt[:40], "->", str(e).split("message: ")[-1].split("}")[0][:90])
reader = GraphDatabase.driver("bolt://localhost:7687", auth=("agent_reader", "reader-pw-2026"), notifications_min_severity="OFF")
try:
    reader.execute_query("CREATE (:Note {text: 'written by agent_reader'})")
    print("        agent_reader could write:", reader.execute_query("MATCH (n:Note) RETURN count(n) AS n").records[0]["n"], "note(s)")
except Exception as e:
    print("        agent_reader write refused:", str(e)[:90])
reader.close()
q("MATCH (n:Note) DELETE n")
with drv.session(database="system") as s: s.run("DROP USER agent_reader IF EXISTS").consume()

# 7. Search: TEXT index for CONTAINS, full-text for words, and the identifier trap
q("CREATE TEXT INDEX bulletin_title_text IF NOT EXISTS FOR (b:ServiceBulletin) ON (b.title)")
q("CREATE FULLTEXT INDEX bulletin_ft IF NOT EXISTS FOR (b:ServiceBulletin) ON EACH [b.title]")
q("CREATE FULLTEXT INDEX serial_std IF NOT EXISTS FOR (a:Appliance) ON EACH [a.serialNumber]")
q("CALL db.awaitIndexes(120)")
print("Step 7 - CONTAINS 'igniter' (case-sensitive):", [r["t"] for r in q("MATCH (b:ServiceBulletin) WHERE b.title CONTAINS 'igniter' RETURN b.name + ': ' + b.title AS t")])
print("        CONTAINS 'Igniter':", [r["t"] for r in q("MATCH (b:ServiceBulletin) WHERE b.title CONTAINS 'Igniter' RETURN b.name + ': ' + b.title AS t")])
for term in ["igniter", "ignitor~", "gas smel~"]:
    print(f"        full-text '{term}':", [(r["n"], round(r["score"], 2)) for r in q("CALL db.index.fulltext.queryNodes('bulletin_ft', $t) YIELD node, score RETURN node.name AS n, score LIMIT 4", t=term)])
SERIAL_TERMS = ["SN\\-441", "441", "sn\\-441", "GH200\\-*"]
def serial_search(idx):
    for term in SERIAL_TERMS:
        rows = q("CALL db.index.fulltext.queryNodes($i, $t) YIELD node RETURN node.serialNumber AS s LIMIT 5", i=idx, t=term)
        print(f"        {idx} {term!r}: {len(rows)} hit(s)", [r["s"] for r in rows][:3])
serial_search("serial_std")
q("""CREATE FULLTEXT INDEX serial_ws IF NOT EXISTS FOR (a:Appliance) ON EACH [a.serialNumber]
OPTIONS {indexConfig: {`fulltext.analyzer`: 'whitespace'}}""")
print("        after CREATE ... IF NOT EXISTS serial_ws:", [r["name"] for r in q("SHOW FULLTEXT INDEXES YIELD name WHERE name STARTS WITH 'serial' RETURN name")])
q("DROP INDEX serial_std")
q("""CREATE FULLTEXT INDEX serial_ws FOR (a:Appliance) ON EACH [a.serialNumber]
OPTIONS {indexConfig: {`fulltext.analyzer`: 'whitespace'}}""")
q("CALL db.awaitIndexes(120)")
serial_search("serial_ws")

# 8. Which indexes earn their keep?
for r in q("SHOW INDEXES YIELD name, type, readCount WHERE type <> 'LOOKUP' RETURN name, type, readCount ORDER BY name"):
    print("Step 8 -", r)

with drv.session() as s:
    s.run("MATCH (a:LoadTest) CALL (a) { DETACH DELETE a } IN TRANSACTIONS OF 20000 ROWS").consume()
print("cleanup - LoadTest nodes left:", q("MATCH (a:LoadTest) RETURN count(a) AS n")[0]["n"])
drv.close()
