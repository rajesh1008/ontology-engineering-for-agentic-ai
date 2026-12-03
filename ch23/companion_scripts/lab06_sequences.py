"""Lab 6 (Chapter 93), part B: node fanout on the imported pack, then a technician's day route stored two ways
(position property vs linked list, after Misquitta and Willemsen ch. 4). Fictional route data."""
import sys
sys.path.insert(0, "labs")
from neo_common import q, load_pack
load_pack()
print("B1 fanout after the n10s import (instance nodes only):")
for r in q("""MATCH (n:Resource) WHERE n.uri STARTS WITH 'https://example.org/saffron#' AND size(labels(n)) > 1
  WITH [l IN labels(n) WHERE l <> 'Resource'][0] AS label, n
  WITH label, avg(size(keys(n)) - 1) AS props, avg(COUNT { (n)--() }) AS rels, count(*) AS nodes
  WHERE nodes >= 4 AND NOT label IN ['Class', 'Relationship', 'Property'] RETURN label, nodes, round(props, 1) AS props, round(rels, 1) AS rels ORDER BY rels DESC"""):
    print(f"   {r['label']:<16} nodes={r['nodes']:>3}  properties/node={r['props']:>4}  relationships/node={r['rels']:>5}")

q("MATCH (n) DETACH DELETE n")
stops = ["ticket_103", "ticket_101", "ticket_118", "ticket_121", "ticket_125", "ticket_131"]
# Model A: position on the relationship
q("CREATE (r:Route {id:'meera-2026-12-03'}) WITH r UNWIND range(0, size($s)-1) AS i "
  "CREATE (r)-[:HAS_STOP {position: i+1}]->(:Stop {ticket: $s[i]})", s=stops)
# Model B: linked list of route items with a pointer to the last one
q("""CREATE (r:RouteB {id:'meera-2026-12-03'}) WITH r
  UNWIND range(0, size($s)-1) AS i CREATE (:Item {ticket: $s[i], i: i})""", s=stops)
q("""MATCH (r:RouteB), (first:Item {i: 0}) CREATE (r)-[:FIRST_ITEM]->(first)
  WITH r MATCH (a:Item), (b:Item) WHERE b.i = a.i + 1 CREATE (a)-[:NEXT]->(b)
  WITH r MATCH (last:Item) WHERE NOT (last)-[:NEXT]->() CREATE (r)-[:LAST_ITEM]->(last)""")
la = q("""MATCH (r:Route)-[h:HAS_STOP]->(s) WHERE h.position = COUNT { (r)-[:HAS_STOP]->() } RETURN s.ticket AS t""")
lb = q("MATCH (:RouteB)-[:LAST_ITEM]->(s) RETURN s.ticket AS t")
print(f"B2 last stop: model A {la[0]['t']} (reads every stop); model B {lb[0]['t']} (one hop)")
# Insert an urgent gas job after the first stop
ins = q("""MATCH (r:Route)-[h:HAS_STOP]->() WHERE h.position >= 2 SET h.position = h.position + 1
  WITH r, count(h) AS shifted CREATE (r)-[:HAS_STOP {position: 2}]->(:Stop {ticket: 'ticket_140'})
  RETURN shifted""")
c = q("""MATCH (a:Item {i: 0})-[n:NEXT]->(b) DELETE n
  CREATE (a)-[:NEXT]->(x:Item {ticket: 'ticket_140'})-[:NEXT]->(b) RETURN 1 AS done""")
print(f"B3 insert after stop 1: model A rewrote {ins[0]['shifted']} position properties + 1 new; "
      f"model B deleted 1 and created 2 relationships")
oa = [r["t"] for r in q("MATCH (:Route)-[h:HAS_STOP]->(s) RETURN s.ticket AS t ORDER BY h.position")]
ob = q("""MATCH (:RouteB)-[:FIRST_ITEM]->(f) MATCH p = (f)-[:NEXT*0..]->(x) WHERE NOT (x)-[:NEXT]->()
  RETURN [n IN nodes(p) | n.ticket] AS t""")[0]["t"]
print(f"B4 order after insert, model A: {oa}")
print(f"   order after insert, model B: {ob}; same: {oa == ob}")
q("MATCH (n) DETACH DELETE n")
