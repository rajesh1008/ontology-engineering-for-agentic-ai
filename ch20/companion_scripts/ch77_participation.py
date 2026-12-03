"""Chapter 77: the visit as an event with participants and a time. Four participation checks on the pack's 14 visits."""
import warnings
from collections import defaultdict
from rdflib import Graph
warnings.filterwarnings("ignore")
g = Graph()
for f in ("pack/saffron-core.ttl", "pack/data.ttl"): g.parse(f)
P = "PREFIX saf: <https://example.org/saffron#> "
rows = list(g.query(P + """SELECT ?v ?d ?tech ?tk ?o ?cust ?ccity ?app ?status (GROUP_CONCAT(STRAFTER(STR(?tc),'#');separator=',') AS ?tcities) WHERE {
  ?v a saf:ServiceVisit ; saf:visitDate ?d ; saf:assignedTo ?tech ; saf:attends ?tk .
  ?tk saf:openedOn ?o ; saf:raisedBy ?cust ; saf:concerns ?app ; saf:status ?status . ?cust saf:livesIn ?ccity .
  OPTIONAL { ?tech saf:servesCity ?tc } } GROUP BY ?v ?d ?tech ?tk ?o ?cust ?ccity ?app ?status ORDER BY ?d"""))
loc = lambda u: str(u).split("#")[-1]
print(f"1. {len(rows)} visits; participants recorded per visit: technician (assignedTo), ticket (attends);"
      " customer and appliance only through the ticket")
before = [(loc(r.v), str(r.d), str(r.o)) for r in rows if str(r.d) < str(r.o)]
print(f"2. visits dated before their ticket was opened: {len(before)} {before}")
lag = sorted((r.d.toPython() - r.o.toPython()).days for r in rows)
print(f"   days from opening to visit: min {lag[0]}, median {lag[len(lag)//2]}, max {lag[-1]}")
away = [(loc(r.v), loc(r.tech), loc(r.ccity), str(r.tcities)) for r in rows if loc(r.ccity) not in str(r.tcities).split(",")]
print(f"3. technician does not serve the customer's city: {len(away)} {away}")
day = defaultdict(list)
for r in rows: day[(loc(r.tech), str(r.d))].append((loc(r.v), loc(r.ccity)))
clash = {k: v for k, v in day.items() if len(v) > 1}
print(f"4. one technician, two visits on the same day: {len(clash)} {clash}")
st = defaultdict(int)
for r in rows: st[str(r.status)] += 1
print(f"5. status of the attended ticket: {dict(st)}")
unvisited = list(g.query(P + 'SELECT (COUNT(?t) AS ?n) WHERE { ?t saf:status "resolved" FILTER NOT EXISTS { ?v saf:attends ?t } }'))[0][0]
print(f"   resolved tickets with no visit at all: {unvisited}")
today = "2026-11-28"
sched = [(loc(r.v), str(r.d)) for r in rows if str(r.status) == "scheduled"]
print(f"6. visits on 'scheduled' tickets (planned, not yet happened?) as of {today}: "
      f"{len(sched)}; dated in the past: {[x for x in sched if x[1] < today]}")
why = list(g.query(P + """SELECT ?t (COUNT(DISTINCT ?tech) AS ?n) WHERE { ?t saf:status "resolved" ; saf:concerns/saf:ofModel ?m ; saf:raisedBy/saf:livesIn ?c .
  FILTER NOT EXISTS { ?v saf:attends ?t }
  OPTIONAL { ?tech saf:servesCity ?c ; saf:certifiedFor ?m } } GROUP BY ?t"""))
print(f"7. the {len(why)} resolved tickets with no visit, by number of technicians who serve the city and hold the model: "
      f"{dict(sorted(((int(r.n), sum(1 for x in why if int(x.n) == int(r.n))) for r in why)))}")
