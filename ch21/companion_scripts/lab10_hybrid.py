"""Lab 10: hybrid retrieval in Neo4j - vector + full-text + graph filters and expansion (bge-small, local)."""
import re, sys; sys.path.insert(0, "labs")
from fastembed import TextEmbedding
from neo_common import q, load_pack, drv
from llm_common import bulletins

DOCS = bulletins()
emb = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir="models")

def setup(core="pack/saffron-core.ttl"):
    """Reload the pack into Neo4j, embed the bulletins and build the vector and full-text indexes."""
    print("loaded", load_pack(core), "triples")
    vecs = list(emb.embed([f"{d['meta']['title']}. {d['text']}" for d in DOCS.values()]))
    for (bid, d), v in zip(DOCS.items(), vecs):
        q("MATCH (b:ServiceBulletin {name: $id}) SET b.text = $t WITH b CALL db.create.setNodeVectorProperty(b, 'embedding', $v)",
          id=bid, t=d["text"], v=[float(x) for x in v])
    q("""CREATE VECTOR INDEX bulletin_vec IF NOT EXISTS FOR (b:ServiceBulletin) ON (b.embedding)
    OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}}""")
    q("CREATE FULLTEXT INDEX bulletin_text IF NOT EXISTS FOR (b:ServiceBulletin) ON EACH [b.title, b.text]")
    q("CALL db.awaitIndexes(120)")
    print("Step 1 - embedded", len(vecs), "bulletins, dim", len(vecs[0]), "| indexes:",
          [r["name"] for r in q("SHOW INDEXES YIELD name, type WHERE type IN ['VECTOR','FULLTEXT'] RETURN name")])


# question, serial of the customer's appliance (None if unknown), expected bulletin
QS = [
    ("My fridge is warm since we moved house last night", "FL340-2291", "SB-15"),
    ("There is ice building up on the back wall inside the fridge", None, "SB-06"),
    ("The washing machine makes a grinding noise when it empties", "AW7-9159", "SB-02"),
    ("The washing machine makes a grinding noise when it empties", "AW9-7737", "SB-13"),
    ("The burner on my hob clicks but will not light", "SN-441", "SB-11"),
    ("My oven will not light", None, "SB-12"),
    ("The air conditioner is blowing warm air", None, "SB-04"),
    ("Plates are still wet at the end of the cycle", None, "SB-07"),
    ("The door of the washer stays locked after the programme", None, "SB-05"),
    ("I can smell gas in the kitchen", "SN-441", "SB-08"),
    ("Fridge stopped cooling after the electricity went off", "FL340-2291", "SB-01"),
    ("Who pays if gas work is needed on a Standard plan?", None, "SB-09"),
]

def vector(qtext, k=5):
    v = [float(x) for x in next(emb.query_embed(qtext))]
    return [r["id"] for r in q("CALL db.index.vector.queryNodes('bulletin_vec', $k, $v) YIELD node RETURN node.name AS id", k=k, v=v)]
def fulltext(qtext, k=5):
    lucene = " ".join(re.findall(r"[a-zA-Z]{3,}", qtext))          # words only: no Lucene syntax from users
    return [r["id"] for r in q("CALL db.index.fulltext.queryNodes('bulletin_text', $t) YIELD node RETURN node.name AS id LIMIT $k", t=lucene, k=k)]
def rrf(*lists, k=60):
    """Reciprocal rank fusion: score = sum of 1/(k + rank)."""
    s = {}
    for lst in lists:
        for i, d in enumerate(lst): s[d] = s.get(d, 0) + 1 / (k + i + 1)
    return sorted(s, key=s.get, reverse=True)
def graph_filter(ids, serial):
    """Keep current bulletins; swap superseded ones for their replacement; if the appliance is known, keep
    bulletins for its model (or model-free policy notes) and drop the rest."""
    if serial and not q("MATCH (a:Appliance {serialNumber: $s}) RETURN a LIMIT 1", s=serial):
        raise ValueError(f"UNKNOWN_SERIAL {serial}: refusing to answer without the model filter")
    rows = q("""UNWIND $ids AS id MATCH (b:ServiceBulletin {name: id})
    OPTIONAL MATCH (b)-[:isReplacedBy*1..5]->(r) WHERE r.status = 'current'
    WITH id, coalesce(r, b) AS live
    OPTIONAL MATCH (a:Appliance {serialNumber: $s})-[:ofModel]->(m)
    WITH id, live, m, COUNT { (live)-[:appliesToModel]->() } AS nModels
    WHERE m IS NULL OR nModels = 0 OR (live)-[:appliesToModel]->(m)
    RETURN live.name AS id""", ids=ids, s=serial or "")
    return list(dict.fromkeys(r["id"] for r in rows))

METHODS = {
    "vector": lambda qt, s: vector(qt),
    "fulltext": lambda qt, s: fulltext(qt),
    "hybrid": lambda qt, s: rrf(vector(qt, 8), fulltext(qt, 8))[:5],
    "hybrid+graph": lambda qt, s: graph_filter(rrf(vector(qt, 8), fulltext(qt, 8)), s)[:5],
}
WRONG = {"SB-03"}  # superseded
def wrong_model(ids, serial):
    if not serial: return [i for i in ids if i in WRONG]
    ok = {r["id"] for r in q("""MATCH (a:Appliance {serialNumber: $s})-[:ofModel]->(m) MATCH (b:ServiceBulletin)
         WHERE (b)-[:appliesToModel]->(m) OR NOT (b)-[:appliesToModel]->() RETURN b.name AS id""", s=serial)}
    return [i for i in ids if i not in ok or i in WRONG]

if __name__ == "__main__":
    setup()
    print("Step 2 - per question (top 3):")
    score = {m: {"hit1": 0, "hit3": 0, "mrr": 0.0, "bad3": 0} for m in METHODS}
    for qt, serial, want in QS:
        line = []
        for m, fn in METHODS.items():
            ids = fn(qt, serial)
            rank = ids.index(want) + 1 if want in ids else None
            sc = score[m]
            sc["hit1"] += rank == 1; sc["hit3"] += bool(rank and rank <= 3); sc["mrr"] += 1 / rank if rank else 0
            bad = wrong_model(ids[:3], serial); sc["bad3"] += bool(bad)
            line.append(f"{m}={ids[:3]}{'!' if bad else ''}")
        print(f"  [{want}] {qt[:52]!r} serial={serial}\n      " + "  ".join(line))
    print("Step 3 - summary over", len(QS), "questions ('bad@3' = a superseded or wrong-model bulletin in the top 3):")
    for m, sc in score.items():
        print(f"  {m:13} hit@1={sc['hit1']:2}  hit@3={sc['hit3']:2}  MRR={sc['mrr'] / len(QS):.2f}  bad@3={sc['bad3']}")

    print("Step 3b - a serial that is not in the graph (AW9-4410):")
    try:
        METHODS["hybrid+graph"]("The washing machine makes a grinding noise when it empties", "AW9-4410")
    except ValueError as e:
        print("  ", e)

    # Step 4: graph expansion after retrieval - what the agent gets besides text
    print("Step 4 - expansion for the top hybrid+graph hit of 'The burner on my hob clicks but will not light' (SN-441):")
    top = METHODS["hybrid+graph"]("The burner on my hob clicks but will not light", "SN-441")[0]
    for r in q("""MATCH (b:ServiceBulletin {name: $id})
    OPTIONAL MATCH (b)-[:recommendsPart]->(p) OPTIONAL MATCH (b)-[:addressesFault]->(f)
    OPTIONAL MATCH (old)-[:isReplacedBy]->(b)
    MATCH (a:Appliance {serialNumber: 'SN-441'})-[:coveredBy]->(w)
    RETURN b.name AS bulletin, collect(DISTINCT p.partNumber) AS parts, collect(DISTINCT f.name) AS faults,
           collect(DISTINCT old.name) AS replaces, w.plan AS plan, toString(w.validUntil) AS cover_until,
           [(w)-[:coversWorkType]->(c) | c.name] AS covers""", id=top):
        print("  ", r)
    drv.close()
