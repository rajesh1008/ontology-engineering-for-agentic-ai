"""Chapter 70: do the artefacts of different steps use the same vocabulary?
Collects every saf: term each artefact uses and checks it against what saffron-core.ttl declares."""
import re, yaml, warnings
from rdflib import Graph, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS
warnings.filterwarnings("ignore")
SAF = "https://example.org/saffron#"
core = Graph().parse("pack/saffron-core.ttl")
declared = {s for s in core.subjects() if isinstance(s, URIRef) and str(s).startswith(SAF)}
kind = {}
for s in declared:
    ts = set(core.objects(s, RDF.type))
    kind[s] = ("class" if OWL.Class in ts or RDFS.Class in ts else
               "property" if ts & {OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property, OWL.AnnotationProperty} else
               "concept" if SKOS.Concept in ts or SKOS.ConceptScheme in ts else "individual")

def terms_in_graph(path):
    g = Graph().parse(path); used = {}
    for s, p, o in g:
        for pos, t in (("subject", s), ("predicate", p), ("object", o)):
            if isinstance(t, URIRef) and str(t).startswith(SAF):
                if pos == "object" and p == RDF.type: pos = "type"
                used.setdefault(t, set()).add(pos)
    return used, g

reg = yaml.safe_load(open("pack/cqs.yaml"))
cq_terms = {}
for cq in reg["cqs"]:
    for local in re.findall(r"saf:([A-Za-z_][\w-]*)", cq["sparql"]):
        cq_terms.setdefault(URIRef(SAF + local), set()).add(cq["id"])

data_used, data = terms_in_graph("pack/data.ttl")
bull_used, _ = terms_in_graph("pack/bulletins.ttl")
sh_used, shapes = terms_in_graph("pack/shapes.ttl")
SH = "http://www.w3.org/ns/shacl#"
# in shapes, only targets and paths are vocabulary; subjects are shape names
sh_vocab = {o for p in (URIRef(SH + "path"), URIRef(SH + "targetClass"), URIRef(SH + "class")) for o in shapes.objects(None, p)
            if isinstance(o, URIRef) and str(o).startswith(SAF)}
sh_vocab |= {URIRef(SAF + m) for m in re.findall(r"saf:([A-Za-z_][\w-]*)", " ".join(str(o) for o in shapes.objects(None, URIRef(SH + "select"))))}

def schema_terms(used):   # classes used as types, and predicates; individuals minted by the data are not vocabulary
    return {t for t, pos in used.items() if pos & {"type", "predicate"}}

arts = {"Step 3 CQs (cqs.yaml)": set(cq_terms), "Step 8 data (data.ttl)": schema_terms(data_used),
        "Step 8 bulletins": schema_terms(bull_used), "Step 9 shapes (shapes.ttl)": sh_vocab}
print(f"core declares {len(declared)} saf: terms: " + ", ".join(f"{k} {sum(1 for v in kind.values() if v == k)}" for k in ("class", "property", "concept", "individual")))
print("\n1. Vocabulary each artefact uses that the core does not declare")
for name, ts in arts.items():
    und = sorted(t.split('#')[-1] for t in ts if t not in declared and not (t in data_used and "subject" in data_used.get(t, set())))
    print(f"   {name:28s} uses {len(ts):3d}; undeclared {len(und)}: {und}")
props = {t for t, k in kind.items() if k == "property"}; classes = {t for t, k in kind.items() if k == "class"}
used_any = set().union(*arts.values())
print("\n2. Declared vocabulary no artefact uses")
print("   classes:", sorted(t.split('#')[-1] for t in classes - used_any))
print("   properties:", sorted(t.split('#')[-1] for t in props - used_any))
print("\n3. Vocabulary the data uses that no CQ asks about and no shape checks")
dark = sorted(t.split('#')[-1] for t in arts["Step 8 data (data.ttl)"] if t not in cq_terms and t not in sh_vocab)
print(f"   {len(dark)}: {dark}")
print("\n4. Vocabulary a CQ asks about that no shape checks")
print("  ", sorted(f"{t.split('#')[-1]} ({','.join(sorted(c))})" for t, c in cq_terms.items() if t in props and t not in sh_vocab))

print("\n5. Why section 4 matters: drop openedOn from ticket_106 and rerun CQ4 and the shapes")
from pyshacl import validate
bull = Graph().parse("pack/bulletins.ttl")
def run(g):
    cq4 = next(c for c in reg["cqs"] if c["id"] == "CQ4")
    ans = sorted(str(r[0]) for r in g.query(reg["prefix"] + cq4["sparql"]))
    rep = validate(g, shacl_graph=shapes, advanced=True)[2]
    return ans, rep.count("Constraint Violation")
g = Graph(); g += core; g += data; g += bull
before = run(g)
g.remove((URIRef(SAF + "ticket_106"), URIRef(SAF + "openedOn"), None))
after = run(g)
print(f"   before: CQ4 n={len(before[0])}, shape violations {before[1]}")
print(f"   after:  CQ4 n={len(after[0])}, shape violations {after[1]}; ticket_106 in CQ4: {'ticket_106' in after[0]}")
