"""Chapter 81 lab: turn the triage table into a waiver file, apply the three fixes, and re-scan.
Saffron is fictional. Run from code/lab-pack:  python labs/ch81_triage.py
"""
import io, runpy, sys, contextlib
from itertools import combinations
from pathlib import Path
import owlrl
from rdflib import Graph, Namespace, RDF, OWL, URIRef, Literal
from rdflib.namespace import DCTERMS
ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
SRC = ROOT / "labs/lab11/saffron-core-0.5.0.ttl"

def scan(path):
    old = sys.argv; sys.argv = ["ch81_pitfalls.py", str(path)]
    with contextlib.redirect_stdout(io.StringIO()):
        ns = runpy.run_path(str(ROOT / "labs/ch81_pitfalls.py"))
    sys.argv = old
    return {(k.split()[0], h) for k, v in ns["hits"].items() for h in v}

# The triage table of this chapter, as data. Every waiver carries its reason and a review date.
FIX_P10 = {"Appliance/ProductModel", "Appliance/Part"}
REVIEW = "2027-03-01"
before = scan(SRC)
waivers = {}
for code, h in sorted(before):
    if code == "P10" and h not in FIX_P10: waivers[(code, h)] = "no CQ or tool at risk; add when a story needs it"
    if code == "P11" and h in ("validFrom", "validUntil", "name", "status"): waivers[(code, h)] = "shared by several classes; shapes enforce use"
    if code == "P11" and h == "ownedBy": waivers[(code, h)] = "owl:inverseOf saf:owns; domain and range follow"
print(f"1. Scan of {SRC.name}: {len(before)} hits; waived by the triage table: {len(waivers)} (review by {REVIEW}); to fix: "
      f"{sorted(f'{c} {h}' for c, h in before if (c, h) not in waivers)}")

g = Graph().parse(SRC)
g.add((SAF.Appliance, OWL.disjointWith, SAF.ProductModel)); g.add((SAF.Appliance, OWL.disjointWith, SAF.Part))
onto = next(g.subjects(RDF.type, OWL.Ontology))
g.add((onto, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by/4.0/")))
fixed = ROOT / "labs/ch81/saffron-core-0.5.0-fixed.ttl"; g.serialize(fixed, format="turtle")
after = scan(fixed)
print(f"\n2. After the three fixes ({fixed.name}): {len(after)} hits; not waived: {sorted(f'{c} {h}' for c, h in after if (c, h) not in waivers) or 'none'}")

print("\n3. What the Appliance/ProductModel fix buys: a ticket raised against a model, not a unit")
for label, tbox in (("0.5.0 as published", SRC), ("0.5.0 with the fix", fixed)):
    d = Graph().parse(tbox)
    d.add((SAF.ticket_X, RDF.type, SAF.ServiceTicket)); d.add((SAF.ticket_X, SAF.concerns, SAF.GH200))
    d.add((SAF.GH200, RDF.type, SAF.ProductModel))
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(d)
    clash = [str(c).split("#")[-1] for a, b in d.subject_objects(OWL.disjointWith) for c in (a,)
             if (SAF.GH200, RDF.type, a) in d and (SAF.GH200, RDF.type, b) in d]
    print(f"   {label:<20} GH200 inferred an Appliance: {(SAF.GH200, RDF.type, SAF.Appliance) in d}; "
          f"disjointness clash: {'yes (' + ', '.join(clash) + ')' if clash else 'none'}")

print("\n4. Next release: someone adds saf:market for 'Gold in Ireland' with a label only")
g2 = Graph().parse(fixed)
g2.add((SAF.market, RDF.type, OWL.DatatypeProperty)); g2.add((SAF.market, URIRef("http://www.w3.org/2000/01/rdf-schema#label"), Literal("market")))
nxt = ROOT / "labs/ch81/saffron-core-next.ttl"; g2.serialize(nxt, format="turtle")
new = scan(nxt)
print(f"   {len(new)} hits; not waived: {sorted(f'{c} {h}' for c, h in new if (c, h) not in waivers) or 'none'}")
