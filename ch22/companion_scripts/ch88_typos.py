"""Lab 1 extra: the trap that parses. Four one-character typos in a scratch copy of data.ttl (pack/ untouched):
does rdflib complain, what happens to the competency questions and shapes, and what does a ten-line lint find?"""
import difflib, re, warnings, yaml
from rdflib import Graph, URIRef, RDF
from pyshacl import validate
warnings.filterwarnings("ignore")
SAF = "https://example.org/saffron#"
text = open("pack/data.ttl").read()
typos = [("saf:ticket_106 a saf:ServiceTicket", "saf:openedOn", "saf:openedon"),
         ("saf:tech_meera a saf:Technician", "saf:certifiedFor", "saf:certifedFor"),
         ("saf:ticket_119 a saf:ServiceTicket", "a saf:ServiceTicket", "a saf:ServiceTicekt"),
         ("saf:cert_C91 a saf:Certification", "saf:scope", "saf:Scope")]
bad = text
for anchor, old, new in typos:
    line = next(l for l in bad.splitlines() if l.startswith(anchor))
    assert line.count(old) >= 1
    bad = bad.replace(line, line.replace(old, new, 1))
core = Graph().parse("pack/saffron-core.ttl"); bull = Graph().parse("pack/bulletins.ttl"); shapes = Graph().parse("pack/shapes.ttl")
reg = yaml.safe_load(open("pack/cqs.yaml"))
def load(ttl):
    g = Graph(); g += core; g += bull; g.parse(data=ttl, format="turtle"); return g
good, typo = load(text), load(bad)
print(f"1. Parse: shipped {len(good)} triples; with 4 typos {len(typo)} triples; errors raised: none")
print("\n2. Competency questions (n answers, shipped -> with typos)")
for cq in reg["cqs"]:
    a = sorted(str(r[0]) for r in good.query(reg["prefix"] + cq["sparql"]))
    b = sorted(str(r[0]) for r in typo.query(reg["prefix"] + cq["sparql"]))
    lost = sorted(set(a) - set(b))
    print(f"   {cq['id']}: {len(a)} -> {len(b)}" + (f"   lost {lost}" if lost else ""))
v = lambda g: validate(g, shacl_graph=shapes, advanced=True)[2].count("Constraint Violation")
print(f"\n3. Shapes: violations shipped {v(good)}, with typos {v(typo)}")
declared = {str(s) for s in core.subjects() if str(s).startswith(SAF)}
data_only = load(bad)
print("\n4. Lint: saf: terms used as a predicate or a type that the core does not declare, with the nearest declared name")
for t in sorted({str(p) for p in data_only.predicates()} | {str(o) for o in data_only.objects(None, RDF.type)}):
    if t.startswith(SAF) and t not in declared:
        near = difflib.get_close_matches(t.split("#")[1], [d.split("#")[1] for d in declared], n=1, cutoff=0.6)
        print(f"   {t.split('#')[1]:16s} -> did you mean {near[0] if near else '?'}")
