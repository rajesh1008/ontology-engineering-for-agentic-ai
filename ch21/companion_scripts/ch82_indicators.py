"""Chapter 82: three of Hammar's model indicators, measured for one decision - write a local certification
Situation (as in labs/ch78_nary.py) or reuse dul:Situation by importing DUL 3.34 (pinned in labs/ch79/).
Indicators: transitive imports, extra commitments (classes and axioms that arrive with the reused term), and
resulting performance (OWL 2 RL closure size and time on the same two certificates).
Run from code/lab-pack:  python labs/ch82_indicators.py"""
import time, owlrl
from rdflib import Graph, Namespace, RDF, RDFS, OWL, BNode
DUL = Namespace("http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#"); E = Namespace("https://example.org/nary#")
dul = Graph().parse("labs/ch79/DUL-3.34.owl")
print(f"transitive imports declared by DUL 3.34: {len(list(dul.objects(None, OWL.imports)))}")
# signature that dul:Situation drags in: follow subClassOf, restriction fillers/properties, domain/range, disjointness
def neighbourhood(start):
    seen, todo = set(), [start]
    while todo:
        x = todo.pop()
        if x in seen: continue
        seen.add(x)
        for p in (RDFS.subClassOf, OWL.equivalentClass, OWL.disjointWith):
            for o in dul.objects(x, p):
                if isinstance(o, BNode):
                    for q in (OWL.onProperty, OWL.someValuesFrom, OWL.allValuesFrom, OWL.onClass):
                        todo += [v for v in dul.objects(o, q) if not isinstance(v, BNode)]
                else: todo.append(o)
        if (x, RDF.type, OWL.ObjectProperty) in dul:
            for p in (RDFS.domain, RDFS.range, RDFS.subPropertyOf, OWL.inverseOf):
                todo += [o for o in dul.objects(x, p) if not isinstance(o, BNode)]
    return seen
sig = neighbourhood(DUL.Situation)
classes = {s for s in sig if (s, RDF.type, OWL.Class) in dul}; props = sig - classes
logical = sum(1 for s in sig for p in (RDFS.subClassOf, OWL.equivalentClass, OWL.disjointWith, RDFS.domain, RDFS.range, RDFS.subPropertyOf, OWL.inverseOf) for _ in dul.objects(s, p))
print(f"terms reached from dul:Situation through its axioms: {len(classes)} classes, {len(props)} properties, "
      f"{logical} logical axioms on them (DUL total: {len(set(dul.subjects(RDF.type, OWL.Class)))} classes)")
print(f"   superclasses of dul:Situation: {sorted(str(o).split('#')[-1] for o in dul.objects(DUL.Situation, RDFS.subClassOf) if not isinstance(o, BNode))}")
data = Graph().parse(data="""@prefix e: <https://example.org/nary#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
e:C-17 a e:CertificationSituation ; e:hasAgent e:Meera ; e:hasScope e:GasIntervention ; e:validFrom "2025-01-10"^^xsd:date ; e:validThrough "2026-01-09"^^xsd:date .
e:C-31 a e:CertificationSituation ; e:hasAgent e:Meera ; e:hasScope e:GasIntervention ; e:validFrom "2026-02-01"^^xsd:date ; e:validThrough "2027-01-31"^^xsd:date .""", format="turtle")
local = Graph().parse(data="""@prefix e: <https://example.org/nary#> . @prefix owl: <http://www.w3.org/2002/07/owl#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
e:CertificationSituation a owl:Class . e:hasAgent a owl:ObjectProperty ; rdfs:domain e:CertificationSituation .
e:hasScope a owl:ObjectProperty ; rdfs:domain e:CertificationSituation .""", format="turtle")
hook = Graph().parse(data="""@prefix e: <https://example.org/nary#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix dul: <http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#> .
e:CertificationSituation rdfs:subClassOf dul:Situation . e:hasAgent rdfs:subPropertyOf dul:isSettingFor .
e:hasScope rdfs:subPropertyOf dul:isSettingFor .""", format="turtle")
for label, g in (("local module", data + local), ("local + DUL hook", data + local + hook + dul)):
    n0 = len(g); t = time.perf_counter(); owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g); dt = time.perf_counter() - t
    types = sorted(str(o).split('#')[-1] for o in g.objects(E["C-17"], RDF.type) if str(o).startswith(str(DUL)))
    print(f"{label:17} {n0:5} triples -> {len(g):6} after closure in {dt:5.2f} s; DUL types on C-17: {types or 'none'}")
