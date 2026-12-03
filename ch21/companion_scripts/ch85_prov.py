"""Chapter 85 lab: provenance (PROV-O) for agent answers, built from Lab 8's real guarded run.
Answers, bulletins and Saffron are fictional teaching data. Run from code/lab-pack:  python labs/ch85_prov.py
"""
import re
from datetime import datetime, timezone
from pathlib import Path
from rdflib import Graph, Namespace, RDF, Literal, URIRef
from rdflib.namespace import PROV, XSD, DCTERMS
ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#"); ANS = Namespace("https://example.org/saffron/answers#")
out = ROOT / "outputs/lab08_graphrag.txt"
txt = out.read_text()
run_time = datetime.fromtimestamp(out.stat().st_mtime, timezone.utc).replace(microsecond=0)
P = Graph(); P.bind("prov", PROV); P.bind("ans", ANS); P.bind("saf", SAF)
act = ANS.lab08_guarded_run
P.add((act, RDF.type, PROV.Activity)); P.add((act, PROV.endedAtTime, Literal(run_time.isoformat(), datatype=XSD.dateTime)))
P.add((act, PROV.wasAssociatedWith, ANS.guarded_wiring)); P.add((ANS.guarded_wiring, RDF.type, PROV.SoftwareAgent))
rows = re.findall(r"^\s+(Q\d) \[guarded\] content=(PASS|FAIL) cites=\[([^\]]*)\] ctx=\[([^\]]*)\]", txt, re.M)
ids = lambda s: [x.strip(" '") for x in s.split(",") if x.strip()]
for q, verdict, cites, ctx in rows:
    a = ANS[f"answer_{q}"]
    P.add((a, RDF.type, PROV.Entity)); P.add((a, PROV.wasGeneratedBy, act)); P.add((a, ANS.contentCheck, Literal(verdict)))
    for b in ids(ctx): P.add((a, ANS.hadInContext, SAF[b.replace("-", "_")])); P.add((act, PROV.used, SAF[b.replace("-", "_")]))
    for b in ids(cites): P.add((a, PROV.wasDerivedFrom, SAF[b.replace("-", "_")]))
print(f"1. PROV graph from {out.name}: {len(rows)} answers, {len(P)} triples; activity ended {run_time.isoformat()} (file time, UTC)")
for q, verdict, cites, ctx in rows:
    extra = sorted(set(ids(ctx)) - set(ids(cites))); invented = sorted(set(ids(cites)) - set(ids(ctx)))
    print(f"   {q} {verdict}: derivedFrom {ids(cites)}; in context but not cited: {extra or '-'}; cited but not in context: {invented or '-'}")

B = Graph().parse(ROOT / "pack/bulletins.ttl")
print("\n2. Impact query: SB-11 is revised. Which answers must be re-checked?")
q = """SELECT ?a ?how WHERE { { ?a prov:wasDerivedFrom ?b BIND("cited" AS ?how) } UNION
       { ?a ans:hadInContext ?b FILTER NOT EXISTS { ?a prov:wasDerivedFrom ?b } BIND("context only" AS ?how) } } ORDER BY ?a"""
for r in P.query(q, initNs={"prov": PROV, "ans": ANS}, initBindings={"b": SAF.SB_11}):
    print(f"   {str(r.a).split('#')[-1]}  ({r.how})")
print("\n3. Answers resting on a bulletin that is not current in bulletins.ttl")
for a, b in sorted(P.subject_objects(PROV.wasDerivedFrom)):
    st = B.value(b, SAF.status)
    if str(st) != "current": print(f"   {str(a).split('#')[-1]} <- {str(b).split('#')[-1]} ({st})")
else_none = all(str(B.value(b, SAF.status)) == "current" for b in P.objects(None, PROV.wasDerivedFrom))
print(f"   {'none: every cited bulletin is current' if else_none else ''}")
print("\n4. The FAIL answer's lineage (what a reviewer opens first)")
for a in P.subjects(ANS.contentCheck, Literal("FAIL")):
    for b in P.objects(a, PROV.wasDerivedFrom):
        print(f"   {str(a).split('#')[-1]} <- {str(b).split('#')[-1]}: {B.value(b, DCTERMS.title)} | appliesToModel "
              f"{[str(m).split('#')[-1] for m in B.objects(b, SAF.appliesToModel)]} | addressesFault {[str(m).split('#')[-1] for m in B.objects(b, SAF.addressesFault)]}")
P.serialize(ROOT / "outputs/ch85_answers_prov.ttl", format="turtle")
print(f"\n   wrote outputs/ch85_answers_prov.ttl")
