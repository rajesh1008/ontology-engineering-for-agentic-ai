"""Chapter 103 lab: Northline Engineering (fictional). An ontology of software engineering (maintainers, skills,
task kinds) joined to an operational graph of the estate (services, incidents, problems, changes).
Run from code/lab-pack:  python labs/ch103_northline.py
Part F uses the shared Neo4j and CLEARS its database first, like every lab in this pack."""
import datetime as dt
from rdflib import Graph, Namespace
import owlrl
from pyshacl import validate

NL = Namespace("https://example.org/northline#")
AS_OF = dt.date(2026, 11, 28)
g = Graph(); g.parse("labs/ch103/northline.ttl")
P = "PREFIX nl: <https://example.org/northline#>\nPREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n"
def sel(q, **b): return list(g.query(P + q, initBindings=b))
def n(x): return str(x).split("#")[-1]
print(f"Loaded {len(g)} triples (as of {AS_OF})\n")

print("A. Blast radius: what is affected if ledger-db degrades? (transitive dependsOn, read backwards)")
for r in sel("""SELECT ?svc ?name (COUNT(DISTINCT ?inc) AS ?incidents) WHERE {
    ?svc nl:dependsOn+ nl:ledger_db ; nl:name ?name . OPTIONAL { ?inc nl:affects ?svc } } GROUP BY ?svc ?name ORDER BY ?name"""):
    print(f"  {r.name:<18} incidents on record: {r.incidents}")

print("\nB. Incidents are not problems")
naive = sel("SELECT (COUNT(?x) AS ?c) WHERE { ?x a ?t . VALUES ?t { nl:Incident nl:Problem } }")[0].c
print(f"  'Things that went wrong' if both classes are lumped together: {naive}")
for r in sel("""SELECT ?p ?s (COUNT(?i) AS ?k) WHERE { ?p a nl:Problem ; nl:summary ?s . ?i nl:causedBy ?p } GROUP BY ?p ?s"""):
    print(f"  Problem {n(r.p)} explains {r.k} incident(s): {r.s}")
for r in sel("SELECT ?i ?s WHERE { ?i a nl:Incident ; nl:summary ?s FILTER NOT EXISTS { ?i nl:causedBy ?p } }"):
    print(f"  Incident {n(r.i)} has no problem record yet: {r.s}")

print("\nC. Who should take MR-311? (competency question from the maintenance ontology)")
rows = sel("""SELECT ?m ?name
   (COUNT(DISTINCT ?t) AS ?tech) (COUNT(DISTINCT ?a) AS ?act) (COUNT(DISTINCT ?c1) AS ?same) (COUNT(DISTINCT ?c2) AS ?near) WHERE {
   ?m a nl:Maintainer ; nl:name ?name .
   OPTIONAL { nl:MR_311 nl:needsTechnology ?t . ?m nl:knowsTechnology ?t }
   OPTIONAL { nl:MR_311 nl:needsActivity ?a . ?m nl:knowsActivity ?a }
   OPTIONAL { nl:MR_311 nl:concerns ?sys . ?c1 nl:by ?m ; nl:modifies ?sys }
   OPTIONAL { nl:MR_311 nl:concerns ?sys2 . ?c2 nl:by ?m ; nl:modifies ?nb . ?nb nl:dependsOn ?sys2 }
 } GROUP BY ?m ?name""")
need = len(sel("SELECT ?t WHERE { nl:MR_311 nl:needsTechnology ?t }"))
scored = sorted(((2*int(r.tech) + int(r.act) + int(r.same) + 0.5*int(r.near), r) for r in rows), key=lambda x: -x[0])
print(f"  score = 2 x needed technologies known (of {need}) + 1 x activity + 1 per change on payments-api + 0.5 per change on a direct dependant")
for s, r in scored:
    print(f"  {s:4.1f}  {r.name:<14} tech {r.tech}/{need}  activity {r.act}  changes here {r.same}  on dependants {r.near}")
prop = sel("SELECT ?n WHERE { nl:MR_311 nl:proposedAssignee/nl:name ?n }")[0].n
print(f"  Proposed assignee on the ticket: {prop}")

print("\nD. Overdue work: a query that reads the method level and the endeavour level together")
for r in sel("""SELECT ?task ?kind ?max ?start ?end ?who WHERE {
     ?task a ?kind ; nl:started ?start ; nl:assignedTo/nl:name ?who . ?kind a nl:TaskKind ; nl:maxDurationDays ?max .
     OPTIONAL { ?task nl:completed ?end } } ORDER BY ?task"""):
    end = r.end.toPython() if r.end else AS_OF
    days = (end - r.start.toPython()).days
    state = "done" if r.end else "open"
    flag = "OVERDUE" if days > int(r.max) else "ok"
    print(f"  {n(r.task)}  {n(r.kind):<15} {state:<4} {days} d (limit {r.max})  {who if (who:=str(r.who)) else ''}  -> {flag}")

print("\nE. Two ways to state 'every maintainer knows at least one technology'")
before = len(g)
h = Graph(); [h.add(t) for t in g]
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(h)
erin_tech = list(h.objects(NL.erin, NL.knowsTechnology))
print(f"  OWL axiom + OWL RL reasoner: {len(h)-before} triples inferred; Erin's technologies afterwards: {erin_tech}; no error raised")
ok, _, text = validate(g, shacl_graph=Graph().parse("labs/ch103/northline-shapes.ttl"))
print(f"  SHACL shapes: conforms = {ok}")
for line in text.splitlines():
    s = line.strip()
    if s.startswith(("Focus Node", "Message")): print("   ", s)

print("\nF. The same estate as a property graph, with facts on the edges (Neo4j; database cleared first)")
from neo4j import GraphDatabase
drv = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "saffron-lab-pw"), notifications_min_severity="OFF")
def cy(cypher, **p): return [r.data() for r in drv.execute_query(cypher, p).records]
cy("MATCH (n) DETACH DELETE n")
edges = [("checkout-service", "payments-api", "2025-03-01", 1800, 800), ("checkout-service", "user-service", "2024-06-10", 2400, 300),
         ("payments-api", "ledger-db", "2024-01-15", 2100, 1500), ("payments-api", "payment-events", "2026-11-12", 1900, 200),
         ("user-service", "users-db", "2024-01-15", 2600, 500), ("notification-service", "payment-events", "2025-09-01", 400, 1000)]
for a, b, since, cpm, tmo in edges:
    cy("MERGE (x:Component {name:$a}) MERGE (y:Component {name:$b}) "
       "CREATE (x)-[:DEPENDS_ON {since: date($s), callsPerMin: $cpm, timeoutMs: $tmo}]->(y)", a=a, b=b, s=since, cpm=cpm, tmo=tmo)
for day in ("2026-11-05", "2026-11-28"):
    rows = cy("""MATCH p=(:Component {name:'checkout-service'})-[:DEPENDS_ON*]->(d)
                 WHERE all(r IN relationships(p) WHERE r.since <= date($day))
                 RETURN d.name AS dep, reduce(t=0, r IN relationships(p) | t + r.timeoutMs) AS worstCaseMs ORDER BY dep""", day=day)
    print(f"  checkout-service dependencies on {day}: " + ", ".join(f"{r['dep']} ({r['worstCaseMs']} ms)" for r in rows))
print("  edges loaded:", cy("MATCH ()-[r:DEPENDS_ON]->() RETURN count(r) AS c")[0]["c"])
drv.close()
