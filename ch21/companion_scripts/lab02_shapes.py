"""Lab 2, part A: validate the pack, grow the shapes, read the report as data, test a proposed booking."""
from rdflib import Graph, Namespace, Literal, RDF
from rdflib.namespace import XSD
from pyshacl import validate

SAF = Namespace("https://example.org/saffron#")
SH = Namespace("http://www.w3.org/ns/shacl#")
def load(*files):
    g = Graph()
    for f in files: g.parse(f)
    return g

onto = load("pack/saffron-core.ttl")
data = load("pack/data.ttl", "pack/bulletins.ttl")

def check(data_graph, shapes_graph):
    conforms, report, _ = validate(data_graph, shacl_graph=shapes_graph, ont_graph=onto,
                                   inference="rdfs", allow_warnings=True)
    return conforms, report

# Step 1: the 0.3 shapes against the 0.4 pack
conforms, report = check(data, load("pack/shapes.ttl"))
print("Step 1 - baseline shapes, conforms:", conforms)

# Step 2: add the 0.4 shapes and validate again
shapes = load("pack/shapes.ttl", "labs/lab02/shapes-additions.ttl")
conforms, report = check(data, shapes)
print("Step 2 - extended shapes, conforms:", conforms)

# Step 3: the report is an RDF graph, so we can query it
SUMMARY = """
PREFIX sh: <http://www.w3.org/ns/shacl#>
SELECT ?severity (COUNT(?r) AS ?n) (SAMPLE(?msg) AS ?example) WHERE {
  ?r a sh:ValidationResult ; sh:resultSeverity ?severity ; sh:resultMessage ?msg .
} GROUP BY ?severity ORDER BY ?severity"""
print("Step 3 - results by severity:")
for row in report.query(SUMMARY):
    print(f"  {row.severity.split('#')[1]:<10}{int(row.n):>3}   e.g. {row.example}")

BY_MESSAGE = """
PREFIX sh: <http://www.w3.org/ns/shacl#>
SELECT ?msg (COUNT(DISTINCT ?focus) AS ?nodes) WHERE {
  ?r sh:resultSeverity sh:Violation ; sh:focusNode ?focus ; sh:resultMessage ?msg }
GROUP BY ?msg ORDER BY DESC(?nodes)"""
print("  Violations grouped by message:")
for row in report.query(BY_MESSAGE):
    print(f"    {int(row.nodes):>3} nodes  {row.msg}")

# Step 3b: pyshacl's ont_graph copies only RDFS/OWL axioms into the data graph.
# SKOS facts such as skos:inScheme are data, so the vocabulary must travel with the data.
data = data + onto
conforms, report = check(data, shapes)
print("Step 3b - vocabulary added to the data graph, conforms:", conforms)
for row in report.query(SUMMARY):
    print(f"  {row.severity.split('#')[1]:<10}{int(row.n):>3}")
for row in report.query(BY_MESSAGE):
    print(f"    {int(row.nodes):>3} nodes  {row.msg}")

# Step 4: a proposed booking is a trial graph, validated before anything is written
def propose(ticket, tech, day):
    trial = Graph()
    for t in data: trial.add(t)
    v = SAF[f"proposed_{ticket}_{tech}"]
    trial.add((v, RDF.type, SAF.ServiceVisit))
    trial.add((v, SAF.attends, SAF[ticket]))
    trial.add((v, SAF.assignedTo, SAF[tech]))
    trial.add((v, SAF.visitDate, Literal(day, datatype=XSD.date)))
    ok, rep = check(trial, shapes)
    q = """PREFIX sh: <http://www.w3.org/ns/shacl#>
           SELECT ?sev ?msg WHERE { ?r sh:focusNode ?f ; sh:resultSeverity ?sev ; sh:resultMessage ?msg }"""
    found = [(str(r.sev).split("#")[1], str(r.msg)) for r in rep.query(q, initBindings={"f": v})]
    blocking = [m for s, m in found if s == "Violation"]
    print(f"  {tech} on {ticket}, {day}: {'REFUSE' if blocking else 'ALLOW'}")
    for s, m in found: print(f"     {s}: {m}")

print("Step 4 - proposed bookings for Asha's gas hob (ticket_103):")
propose("ticket_103", "tech_dev", "2026-12-03")
propose("ticket_103", "tech_meera", "2026-12-03")
print("Proposed booking for ticket_106 (AquaWave, warranty lapsed):")
propose("ticket_106", "tech_nikhil", "2026-12-01")
propose("ticket_106", "tech_kiran", "2026-12-01")
