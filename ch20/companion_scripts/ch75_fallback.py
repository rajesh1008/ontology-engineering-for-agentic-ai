"""Chapter 75: a shared pattern as an 'interoperability fallback' (Janowicz, Gangemi, Hitzler, Krisnadhi, Presutti,
Introduction to Hitzler et al. 2016), rebuilt on three fictional Saffron-world providers.
Each provider keeps its own ontology but specialises the same small core: an attendance event with an agent,
an appliance, a place and a time. Queries that use only the core work across all three; queries that need a
local term work only where that term exists."""
from rdflib import Graph
CORE = """@prefix core: <https://example.org/core/attendance#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
core:Attendance a owl:Class . core:Agent a owl:Class . core:Thing a owl:Class . core:Place a owl:Class .
core:byAgent a owl:ObjectProperty . core:onThing a owl:ObjectProperty . core:atPlace a owl:ObjectProperty .
core:onDate a owl:DatatypeProperty ."""
PROVIDERS = {
 "Saffron desk": """@prefix core: <https://example.org/core/attendance#> . @prefix s: <https://example.org/saffron#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
s:ServiceVisit rdfs:subClassOf core:Attendance . s:Technician rdfs:subClassOf core:Agent .
s:Appliance rdfs:subClassOf core:Thing . s:City rdfs:subClassOf core:Place .
s:assignedTo rdfs:subPropertyOf core:byAgent . s:visitDate rdfs:subPropertyOf core:onDate .
s:about rdfs:subPropertyOf core:onThing . s:inCity rdfs:subPropertyOf core:atPlace .
s:v1 a s:ServiceVisit ; s:assignedTo s:meera ; s:about s:SN_441 ; s:inCity s:pune ; s:visitDate "2026-12-03"^^xsd:date ;
     s:workType s:GasIntervention .
s:v2 a s:ServiceVisit ; s:assignedTo s:dev ; s:about s:FL_2291 ; s:inCity s:pune ; s:visitDate "2026-12-04"^^xsd:date ;
     s:workType s:GeneralRepair .""",
 "Contractor timesheets": """@prefix core: <https://example.org/core/attendance#> . @prefix c: <https://example.org/contractor#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
c:Shift rdfs:subClassOf core:Attendance . c:Operative rdfs:subClassOf core:Agent . c:Site rdfs:subClassOf core:Place .
c:worker rdfs:subPropertyOf core:byAgent . c:day rdfs:subPropertyOf core:onDate . c:site rdfs:subPropertyOf core:atPlace .
c:unit rdfs:subPropertyOf core:onThing .
c:s7 a c:Shift ; c:worker c:op_22 ; c:site c:pune_depot ; c:unit c:SN_441 ; c:day "2026-12-03"^^xsd:date ; c:hours 3.5 .
c:s8 a c:Shift ; c:worker c:op_22 ; c:site c:nashik_depot ; c:day "2026-12-05"^^xsd:date ; c:hours 6.0 .""",
 "Manufacturer registry": """@prefix core: <https://example.org/core/attendance#> . @prefix m: <https://example.org/maker#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
m:WarrantyRepair rdfs:subClassOf core:Attendance . m:Product rdfs:subClassOf core:Thing .
m:product rdfs:subPropertyOf core:onThing . m:repairedOn rdfs:subPropertyOf core:onDate .
m:r55 a m:WarrantyRepair ; m:product m:SN_441 ; m:repairedOn "2026-12-03"^^xsd:date ; m:claimNumber "WR-55" ."""}

def run(g, q):
    return list(g.query(q))
CORE_Q = """PREFIX core: <https://example.org/core/attendance#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?e ?d WHERE { ?e a/rdfs:subClassOf* core:Attendance ; ?p ?d . ?p rdfs:subPropertyOf* core:onDate .
  FILTER(STR(?d) = "2026-12-03") }"""
AGENT_Q = """PREFIX core: <https://example.org/core/attendance#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?e ?a WHERE { ?e a/rdfs:subClassOf* core:Attendance ; ?p ?a . ?p rdfs:subPropertyOf* core:byAgent }"""
LOCAL_Q = """PREFIX s: <https://example.org/saffron#> SELECT ?e WHERE { ?e s:workType s:GasIntervention }"""
union = Graph(); union.parse(data=CORE, format="turtle")
print("query                                   " + "  ".join(f"{n:>22}" for n in PROVIDERS) + "   union")
rows = {"Q1 attendances on 2026-12-03 (core)": CORE_Q, "Q2 attendances with an agent (core)": AGENT_Q,
        "Q3 gas interventions (Saffron term)": LOCAL_Q}
graphs = {}
for n, ttl in PROVIDERS.items():
    g = Graph(); g.parse(data=CORE, format="turtle"); g.parse(data=ttl, format="turtle"); graphs[n] = g
    union.parse(data=ttl, format="turtle")
for label, q in rows.items():
    counts = [len(run(graphs[n], q)) for n in PROVIDERS]
    print(f"{label:<40}" + "  ".join(f"{c:>22}" for c in counts) + f"   {len(run(union, q)):>5}")
print("Q1 answers in the union:", sorted(str(r[0]).split('/')[-1] for r in run(union, CORE_Q)))
print("same serial seen by all three, never linked:", sorted({str(o) for o in union.objects() if str(o).endswith('SN_441')}))
