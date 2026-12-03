"""Lab 2, part B: apply a patch as SPARQL Update, diff graph versions, and re-validate."""
from rdflib import Graph
from rdflib.compare import to_isomorphic, graph_diff
from pyshacl import validate

def load(*files):
    g = Graph()
    for f in files: g.parse(f)
    return g

def show_diff(label, old, new, limit=6):
    both, only_old, only_new = graph_diff(to_isomorphic(old), to_isomorphic(new))
    print(f"{label}: {len(only_old)} triples removed, {len(only_new)} added, {len(both)} unchanged")
    for sign, g in (("-", only_old), ("+", only_new)):
        for s, p, o in sorted(g)[:limit]:
            print(f"   {sign} {s.n3(new.namespace_manager)} {p.n3(new.namespace_manager)} {o.n3(new.namespace_manager)}")

# 1. What changed between ontology 0.3.0 and 0.4.0?
old, new = load("pack/saffron-v0.3.ttl"), load("pack/saffron-core.ttl")
both, only_old, only_new = graph_diff(to_isomorphic(old), to_isomorphic(new))
print(f"Ontology 0.3.0 -> 0.4.0: {len(only_old)} removed, {len(only_new)} added")
for s, p, o in sorted(only_old):
    print(f"   - {s.n3(new.namespace_manager)} {p.n3(new.namespace_manager)} {o.n3(new.namespace_manager)}")

# 2. Apply the shapes patch, exactly as written in the patch file
before = load("pack/shapes.ttl", "labs/lab02/shapes-additions.ttl")
after = Graph()
for t in before: after.add(t)
after.update(open("labs/lab02/patch-0.4.1-serials.ru").read())
show_diff("Shapes patch 0.4.1", before, after)
after.serialize("outputs/shapes-0.4.1.ttl", format="turtle")

# 3. Re-validate with the patched shapes
onto = load("pack/saffron-core.ttl")
data = load("pack/data.ttl", "pack/bulletins.ttl") + onto
conforms, report, _ = validate(data, shacl_graph=after, ont_graph=onto, inference="rdfs", allow_warnings=True)
print("Patched shapes, conforms (warnings and infos allowed):", conforms)
