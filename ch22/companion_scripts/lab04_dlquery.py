"""Lab 4 (Chapter 91), the DL Query tab reproduced in code: the same Manchester-syntax class expressions,
answered by HermiT through Owlready2, so the answers can be recorded and diffed."""
import os, tempfile, warnings, types
from rdflib import Graph, Literal, XSD
from owlready2 import World, sync_reasoner, Not, Thing
warnings.filterwarnings("ignore")
g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl"]: g.parse(f)
for s, p, o in list(g):
    if o == XSD.date: g.remove((s, p, o)); g.add((s, p, XSD.dateTime))
    elif isinstance(o, Literal) and o.datatype == XSD.date:
        g.remove((s, p, o)); g.add((s, p, Literal(f"{o}T00:00:00Z", datatype=XSD.dateTime)))
path = os.path.join(tempfile.mkdtemp(), "pack.owl"); g.serialize(path, format="xml")
w = World(); onto = w.get_ontology("file://" + path).load()
saf = w.get_namespace("https://example.org/saffron#")
with onto:
    queries = {
      "Party and (owns some Appliance)": saf.Party & saf.owns.some(saf.Appliance),
      "Technician and (certifiedFor value FrostLine340)": saf.Technician & saf.certifiedFor.value(saf.FrostLine340),
      "Warranty and not ExtendedWarranty": saf.Warranty & Not(saf.ExtendedWarranty),
      "Warranty": saf.Warranty,
    }
    named = {}
    for i, (label, expr) in enumerate(queries.items()):
        Q = types.new_class(f"Q{i}", (Thing,)); Q.equivalent_to = [expr]; named[label] = Q
    sync_reasoner(w, infer_property_values=False, debug=0)
for label, Q in named.items():
    inst = sorted(x.name for x in Q.instances())
    print(f"{label}: {len(inst)}" + (f"  e.g. {inst[:6]}" if inst else ""))
# The same complement under the closed-world reading SPARQL uses (negation as failure)
cw = list(g.query("""PREFIX saf: <https://example.org/saffron#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?w WHERE { ?w a/rdfs:subClassOf* saf:Warranty . FILTER NOT EXISTS { ?w a saf:ExtendedWarranty } }"""))
print(f"SPARQL, closed world: Warranty and not ExtendedWarranty: {len(cw)}")
