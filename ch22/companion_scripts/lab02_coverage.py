"""Lab 2, coverage: which classes and properties of the Saffron core does any SHACL shape actually constrain?
Counts targets (sh:targetClass, implicit class targets, sh:targetSubjectsOf/ObjectsOf) and constrained paths
(sh:path) in pack/shapes.ttl alone and with labs/lab02/shapes-additions.ttl."""
from rdflib import Graph, RDF, RDFS, OWL, Namespace
SH = Namespace("http://www.w3.org/ns/shacl#"); SAF = "https://example.org/saffron#"
core = Graph(); core.parse("pack/saffron-core.ttl")
classes = {c for c in core.subjects(RDF.type, OWL.Class) if str(c).startswith(SAF)}
props = {p for t in (OWL.ObjectProperty, OWL.DatatypeProperty) for p in core.subjects(RDF.type, t) if str(p).startswith(SAF)}
def coverage(files):
    g = Graph()
    for f in files: g.parse(f)
    targets = set(g.objects(None, SH.targetClass)) | {s for s in g.subjects(RDF.type, SH.NodeShape) if s in classes}
    paths = set(g.objects(None, SH.path)) | set(g.objects(None, SH.targetSubjectsOf)) | set(g.objects(None, SH.targetObjectsOf))
    sparql = len(list(g.objects(None, SH.sparql)))
    import re
    text = " ".join(str(q) for c_ in g.objects(None, SH.sparql) for q in g.objects(c_, SH.select))
    in_sparql = {x for x in props if re.search(r"saf:" + x.split("#")[1] + r"\b", text)}
    return targets & classes, paths & props, sparql, len(set(g.subjects(RDF.type, SH.NodeShape))), in_sparql
for label, files in [("pack/shapes.ttl", ["pack/shapes.ttl"]),
                     ("+ lab02 additions", ["pack/shapes.ttl", "labs/lab02/shapes-additions.ttl"])]:
    c, p, sp, ns, q = coverage(files)
    print(f"{label}: {ns} node shapes, {sp} SPARQL constraints")
    print(f"   classes targeted   {len(c)}/{len(classes)}; untargeted: {sorted(x.split('#')[1] for x in classes - c)}")
    print(f"   properties on a path {len(p)}/{len(props)}; used only inside SPARQL constraints: {len((q - p))}; "
          f"in no shape at all: {len(props - p - q)}")
    if label.startswith("+"):
        print(f"   only inside SPARQL: {sorted(x.split('#')[1] for x in q - p)}")
        print(f"   in no shape at all: {sorted(x.split('#')[1] for x in props - p - q)}")

# Close one gap: purchaseDate is in no shape, and Lab 1 found tickets opened before their appliance was bought.
from pyshacl import validate
NEW = """@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix saf: <https://example.org/saffron#> .
saf:TicketAfterPurchaseShape a sh:NodeShape ; sh:targetClass saf:ServiceTicket ;
  sh:sparql [ sh:severity sh:Warning ;
    sh:message "Ticket opened on {?opened} for an appliance purchased on {?bought}." ;
    sh:select \"\"\"PREFIX saf: <https://example.org/saffron#>
      SELECT $this ?opened ?bought WHERE { $this saf:openedOn ?opened ; saf:concerns ?a . ?a saf:purchaseDate ?bought .
        FILTER(?opened < ?bought) }\"\"\" ] ."""
data = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl"]: data.parse(f)
shapes = Graph(); shapes.parse(data=NEW, format="turtle")
conforms, rg, _ = validate(data, shacl_graph=shapes, advanced=True)
res = sorted({(str(rg.value(r, SH.focusNode)).split("#")[1], str(rg.value(r, SH.resultMessage)))
              for r in rg.subjects(RDF.type, SH.ValidationResult)})
print(f"new shape TicketAfterPurchaseShape: conforms={conforms}; {len(res)} results")
for f, m in res: print(f"   {f}: {m}")
