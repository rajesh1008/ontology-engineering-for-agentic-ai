"""Chapter 91 lab: a Protégé-tour checklist, run on the official pack without the GUI.

Counts classes, properties, individuals, annotation vs object/datatype properties,
version, imports, punning, and classes with no official label or definition.
Saffron is fictional. Run from code/lab-pack:

    .venv/bin/python labs/ch91_tbox_audit.py
"""
from pathlib import Path
from rdflib import Graph, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS, DCTERMS
ROOT = Path(__file__).resolve().parents[1]
SAF = "https://example.org/saffron#"
OUT = ROOT / "outputs" / "ch91_tbox_audit.txt"
g=Graph(); g.parse(ROOT/"pack/saffron-core.ttl")
lines=[]; P=lambda s="": (print(s), lines.append(s))
P("ch91_tbox_audit — official TBox checklist on saffron-core.ttl, without Protégé")
P(f"triples: {len(g)}")
vers=list(g.objects(None, OWL.versionInfo))
imps=list(g.subject_objects(OWL.imports))
P(f"owl:versionInfo: {vers}")
P(f"owl:imports: {len(imps)} {imps or '(none — a 0.4.0 measured fact)'}")
classes=set(g.subjects(RDF.type, OWL.Class))|set(g.subjects(RDF.type, RDFS.Class))
objp=set(g.subjects(RDF.type, OWL.ObjectProperty))
datp=set(g.subjects(RDF.type, OWL.DatatypeProperty))
annp=set(g.subjects(RDF.type, OWL.AnnotationProperty))
inds=set(s for s,p,o in g.triples((None,RDF.type,None))
         if o not in (OWL.Class,RDFS.Class,OWL.ObjectProperty,OWL.DatatypeProperty,OWL.AnnotationProperty,OWL.Ontology,OWL.Restriction,OWL.NamedIndividual))
# named individuals
named=set(g.subjects(RDF.type, OWL.NamedIndividual))
# punning: IRI used as more than one of class/property/individual
def loc(x):
    s=str(x); return s.rsplit("#",1)[-1] if "#" in s else s
roles={}
for iri, role in [(c,"Class") for c in classes]+[(p,"ObjectProperty") for p in objp]+[(p,"DatatypeProperty") for p in datp]+[(p,"AnnotationProperty") for p in annp]+[(i,"Individual") for i in named]:
    roles.setdefault(iri,set()).add(role)
pun=[(loc(i), sorted(r)) for i,r in roles.items() if len(r)>1]
P(f"owl:Class (and rdfs:Class): {len(classes)}")
P(f"object properties: {len(objp)}; datatype properties: {len(datp)}; annotation properties: {len(annp)}")
P(f"owl:NamedIndividual: {len(named)}")
P(f"punning IRIs (more than one of class/property/individual): {len(pun)}")
for p in pun:
    P(f"  {p}")
# label / definition coverage on classes and properties
def labels(s):
    return list(g.objects(s, RDFS.label))+list(g.objects(s, SKOS.prefLabel))
def defs(s):
    return list(g.objects(s, RDFS.comment))+list(g.objects(s, SKOS.definition))
terms=sorted(classes|objp|datp, key=str)
no_label=[loc(t) for t in terms if not labels(t)]
no_def=[loc(t) for t in terms if not defs(t)]
P(f"classes+properties: {len(terms)}; with no rdfs:label or skos:prefLabel: {len(no_label)}; with no rdfs:comment or skos:definition: {len(no_def)}")
P(f"  unlabelled sample: {no_label[:12]}")
P(f"  undefined sample (first 12 of {len(no_def)}): {no_def[:12]}")
# deprecated
dep=list(g.subject_objects(OWL.deprecated))+list(g.subject_objects(OWL.deprecatedProperty)) if hasattr(OWL,'deprecatedProperty') else list(g.subject_objects(OWL.deprecated))
P(f"owl:deprecated assertions: {len(dep)}")
P("A Protégé tour that does not tick these counts has not yet inspected the official file, however carefully the GUI was clicked.")
OUT.write_text("\n".join(lines)+"\n")
P(f"\nwrote {OUT}")
