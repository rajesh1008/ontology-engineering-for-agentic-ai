"""Chapter 76 lab: the steps of a visit as a sequence of sub-events, versus the free-text work log.
The three visit logs are fictional. Run from code/lab-pack:  python labs/ch76_steps.py"""
import re
from datetime import datetime
from pathlib import Path
from rdflib import Graph, Namespace, RDF, Literal
from rdflib.namespace import XSD
from pyshacl import validate
ROOT = Path(__file__).resolve().parents[1]
V = Namespace("https://example.org/visit#")
lines = [l.split(" | ") for l in (ROOT / "labs/ch76/visit_logs.txt").read_text().splitlines() if l and not l.startswith("#")]
# The step vocabulary: a small, closed list of step kinds, each recognised from the free text by a rule a person reviewed.
KINDS = [("Arrive", r"\barrived\b"), ("Isolate", r"\bisolat"), ("Open", r"\bopened\b"), ("Repair", r"\b(replaced|tightened|cleaned)\b"),
         ("Restore", r"\b(restored|back on)\b"), ("LeakTest", r"leak test ok"), ("Leave", r"\bleft\b")]
G = Graph(); G.bind("v", V)
unclassified = []
for visit in sorted({l[0] for l in lines}):
    steps = []
    for vid, hhmm, text in (l for l in lines if l[0] == visit):
        for kind, rx in KINDS:
            if re.search(rx, text):
                s = V[f"{visit}_{len(steps) + 1}"]; steps.append(s)
                G.add((s, RDF.type, V.Step)); G.add((s, V.kind, V[kind])); G.add((s, V.subEventOf, V[visit]))
                G.add((s, V.at, Literal(f"2026-11-27T{hhmm}:00", datatype=XSD.dateTime))); G.add((s, V.note, Literal(text)))
        if not any(re.search(rx, text) for _, rx in KINDS): unclassified.append((visit, text))
    G.add((V[visit], RDF.type, V.GasVisit)); G.add((V[visit], V.firstStep, steps[0])); G.add((V[visit], V.lastStep, steps[-1]))
    for a, b in zip(steps, steps[1:]): G.add((a, V.next, b))
print(f"1. {len(lines)} log lines -> {len(set(G.subjects(RDF.type, V.Step)))} typed steps in {len(set(G.subjects(RDF.type, V.GasVisit)))} visits; "
      f"lines with no step kind: {unclassified or 'none'}")
for visit in sorted(G.subjects(RDF.type, V.GasVisit), key=str):
    s, seq = G.value(visit, V.firstStep), []
    while s is not None: seq.append(str(G.value(s, V.kind)).split("#")[-1]); s = G.value(s, V.next)
    print(f"   {str(visit).split('#')[-1]}: {' > '.join(seq)}")

PFX = "PREFIX v: <https://example.org/visit#> "
print("\n2. CQ: was the gas isolated before the burner was opened?")
q = PFX + """SELECT ?visit (BOUND(?i) AS ?ok) WHERE { ?o v:subEventOf ?visit ; v:kind v:Open .
   OPTIONAL { ?i v:subEventOf ?visit ; v:kind v:Isolate ; v:next+ ?o } } ORDER BY ?visit"""
for r in G.query(q): print(f"   {str(r.visit).split('#')[-1]}: {'yes' if r.ok.toPython() else 'NO - burner opened before isolation'}")
hits = sorted({l[0] for l in lines if "isolat" in l[2]})
print(f"   free-text answer: a substring search for 'isolat' matches {hits} -- it cannot say whether isolation came first")
print("\n3. CQ: which visits restored gas without a recorded leak test after it?")
q = PFX + """SELECT ?visit WHERE { ?r v:subEventOf ?visit ; v:kind v:Restore .
   FILTER NOT EXISTS { ?t v:subEventOf ?visit ; v:kind v:LeakTest . { ?r v:next* ?t } } } ORDER BY ?visit"""
print(f"   {[str(r.visit).split('#')[-1] for r in G.query(q)]}")
print("\n4. CQ: minutes from isolation to restoration (gas off), per visit")
for visit in sorted(G.subjects(RDF.type, V.GasVisit), key=str):
    t = {str(G.value(s, V.kind)).split('#')[-1]: G.value(s, V.at).toPython() for s in G.subjects(V.subEventOf, visit)}
    if "Isolate" in t and "Restore" in t: print(f"   {str(visit).split('#')[-1]}: {int((t['Restore'] - t['Isolate']).total_seconds() // 60)} min")

SH = """@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix v: <https://example.org/visit#> .
v:GasVisitShape a sh:NodeShape ; sh:targetClass v:GasVisit ;
  sh:sparql [ sh:message "Burner opened with no earlier isolation step." ;
    sh:select "SELECT $this WHERE { ?o v:subEventOf $this ; v:kind v:Open . FILTER NOT EXISTS { ?i v:subEventOf $this ; v:kind v:Isolate ; v:next+ ?o } }" ] ;
  sh:sparql [ sh:message "Gas restored with no leak test recorded after it." ;
    sh:select "SELECT $this WHERE { ?r v:subEventOf $this ; v:kind v:Restore . FILTER NOT EXISTS { ?t v:subEventOf $this ; v:kind v:LeakTest . ?r v:next* ?t } }" ] ."""
conf, rg, _ = validate(G, shacl_graph=Graph().parse(data=SH, format="turtle"), advanced=True)
SHN = Namespace("http://www.w3.org/ns/shacl#")
print(f"\n5. SHACL on the step graph: conforms = {conf}")
for r in sorted(rg.subjects(RDF.type, SHN.ValidationResult), key=lambda r: str(rg.value(r, SHN.focusNode))):
    print(f"   {str(rg.value(r, SHN.focusNode)).split('#')[-1]}: {rg.value(r, SHN.resultMessage)}")
