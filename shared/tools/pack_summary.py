"""Print what is in the lab pack: triples, and individuals per class."""
from collections import Counter
from rdflib import Graph, RDF, OWL, Namespace
SAF = Namespace("https://example.org/saffron#")
g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]:
    g.parse(f)
print("Triples:", len(g))
print("Classes declared:", len(set(g.subjects(RDF.type, OWL.Class))))
counts = Counter(o for o in g.objects(None, RDF.type) if str(o).startswith(str(SAF)))
for cls, n in sorted(counts.items(), key=lambda x: (-x[1], str(x[0]))):
    if cls in (SAF.CategoryScheme, SAF.FaultScheme, SAF.WorkTypeScheme): continue
    print(f"  {cls.split('#')[1]:<18}{n:>4}")
