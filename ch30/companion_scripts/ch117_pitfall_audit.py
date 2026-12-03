"""Chapter 117 lab: audit the book's own Saffron pack against the twelve pitfalls that a script can see.
Saffron is fictional. Run from code/lab-pack:  python labs/ch117_pitfall_audit.py
"""
import re, yaml
from collections import defaultdict
from pathlib import Path
from rdflib import Graph, Namespace, RDF, OWL, Literal, URIRef
from rdflib.namespace import SKOS, DCTERMS, XSD
from pyshacl import validate

ROOT = Path(__file__).resolve().parents[1]; P = ROOT / "pack"
SAF = Namespace("https://example.org/saffron#")
tbox = Graph().parse(P / "saffron-core.ttl")
data = Graph().parse(P / "data.ttl"); data.parse(P / "bulletins.ttl")
shapes = Graph().parse(P / "shapes.ttl")
short = lambda u: str(u).split("#")[-1]
terms = sorted({s for t in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty) for s in tbox.subjects(RDF.type, t)
                if str(s).startswith(str(SAF))}, key=str)
print(f"TBox: {len(terms)} named classes and properties in saffron-core.ttl")

print("\nPitfall 2 - no competency questions")
cqs = yaml.safe_load(open(P / "cqs.yaml"))["cqs"]
used = set()
for c in cqs: used |= set(re.findall(r"saf:([A-Za-z_][\w]*)", c["sparql"]))
covered = [t for t in terms if short(t) in used]
print(f"  {len(cqs)} CQs; {sum(c.get('expect') is not None for c in cqs)} with an expected answer in cqs.yaml")
print(f"  terms touched by at least one CQ: {len(covered)}/{len(terms)}")
print(f"  untouched (first 12): {[short(t) for t in terms if t not in covered][:12]}")

print("\nPitfall 3 - definitions nobody owns")
defs = [t for t in terms if (t, SKOS.definition, None) in tbox]
onto = next(tbox.subjects(RDF.type, OWL.Ontology))
print(f"  terms with skos:definition: {len(defs)}/{len(terms)}")
print(f"  ownership recorded: ontology-level dct:creator = {tbox.value(onto, DCTERMS.creator)!r}; per-term owner: "
      f"{sum(1 for t in terms if (t, DCTERMS.creator, None) in tbox or (t, SAF.owner, None) in tbox)} terms")

print("\nPitfall 4 - confusing inference with validation")
bad = Graph(); [bad.add(t) for t in data]
bad.add((SAF.ticket_999, RDF.type, SAF.ServiceTicket)); bad.add((SAF.ticket_999, SAF.concerns, SAF.cust_asha))
bad.add((SAF.ticket_999, SAF.raisedBy, SAF.cust_asha)); bad.add((SAF.ticket_999, SAF.status, Literal("open")))
runs = (("ticket_999, SHACL, no inference", "none", SAF.ticket_999), ("ticket_999, SHACL after RDFS inference", "rdfs", SAF.ticket_999),
        ("cust_asha, SHACL after RDFS inference", "rdfs", SAF.cust_asha))
for label, inf, focus in runs:
    conf, g, _ = validate(bad, shacl_graph=shapes, ont_graph=tbox, inference=inf, advanced=True, focus_nodes=[focus])
    msgs = sorted({str(o) for o in g.objects(None, URIRef("http://www.w3.org/ns/shacl#resultMessage"))})
    print(f"  {label:<40} conforms={conf}  {msgs}")
print("  (rdfs:range saf:Appliance lets the reasoner conclude Asha is an appliance: the ticket check passes, and the error resurfaces as a customer without a serial number)")
print()
print("Pitfall 7 - ignoring identity")
by_name = defaultdict(list)
for s, n in data.subject_objects(SAF.name): by_name[str(n).strip().lower()].append(short(s))
dups = {n: v for n, v in by_name.items() if len(v) > 1}
print(f"  individuals with a saf:name: {sum(len(v) for v in by_name.values())}; names shared by two or more: {dups or 'none'}")

print("\nPitfall 8 - ignoring time")
for cls in (SAF.Warranty, SAF.Certification):
    xs = list(data.subjects(RDF.type, cls))
    miss = [short(x) for x in xs if data.value(x, SAF.validFrom) is None or data.value(x, SAF.validUntil) is None]
    print(f"  {short(cls):<14} {len(xs)} instances; missing a validity window: {miss or 'none'}")
timeless = sorted({short(p) for p in (SAF.livesIn, SAF.owns, SAF.certifiedFor, SAF.servesCity) if (None, p, None) in data})
print(f"  relationships stated with no time at all: {timeless}")

print("\nPitfall 9 - untested releases")
ci = [p for p in ("../../.github/workflows", ".github/workflows", ".gitlab-ci.yml", "Makefile") if (ROOT / p).exists()]
tests = sorted(p.name for p in ROOT.rglob("test_*.py") if ".venv" not in p.parts)
print(f"  CI configuration found: {ci or 'none'}; test files: {tests or 'none'}")
