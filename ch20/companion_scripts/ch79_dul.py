"""See labs/ch79/ATTRIBUTION.md for the DUL 3.34 attribution and licence note."""
"""Chapter 79: what a thin hook to DUL costs and buys. Loads DUL 3.34 (copy from github.com/odpa/patterns-repository,
EEP/DUL.owl, pinned in labs/ch79/; the canonical IRI returned HTTP 500 when this lab was written), the Saffron core and data, and the
mapping labs/ch79/saffron-dul-map.ttl; computes the OWL 2 RL closure (owlrl); checks DUL's disjointness axioms;
then repeats with one plausible-looking wrong mapping.   Run from code/lab-pack:  python labs/ch79_dul.py"""
import owlrl
from rdflib import Graph, Namespace, RDF, OWL, RDFS
DUL = Namespace("http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#"); SAF = "https://example.org/saffron#"
dul = Graph().parse("labs/ch79/DUL-3.34.owl")   # pinned copy
print(f"DUL 3.34: {len(dul)} triples, {len(set(dul.subjects(RDF.type, OWL.Class)))} classes, "
      f"{len(set(dul.subjects(RDF.type, OWL.ObjectProperty)))} object properties")
base = Graph().parse("pack/saffron-core.ttl") + Graph().parse("pack/data.ttl")
loc = lambda x: str(x).split("#")[-1]
def run(label, mapping):
    g = base + mapping + dul
    individuals = {s for s, o in base.subject_objects(RDF.type) if str(s).startswith(SAF) and str(o).startswith(SAF) and (o, RDF.type, OWL.Class) in base}
    before = {i: {o for o in base.objects(i, RDF.type)} for i in individuals}
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    after = {i: {o for o in g.objects(i, RDF.type) if str(o).startswith(str(DUL))} for i in individuals}
    clashes = sorted({(loc(i), loc(a), loc(b)) for a, b in dul.subject_objects(OWL.disjointWith)
                      for i in individuals if (i, RDF.type, a) in g and (i, RDF.type, b) in g})
    print(f"\n== {label}: {len(g)} triples after closure ({len(base)} Saffron triples before)")
    print(f"   Saffron individuals: {len(individuals)}; DUL types gained per individual: "
          f"min {min(len(v) for v in after.values())}, max {max(len(v) for v in after.values())}")
    ex = next(i for i in individuals if loc(i) == "ticket_104")
    print(f"   e.g. ticket_104 is now: {sorted(loc(t) for t in after[ex])}")
    print(f"   DUL disjointness violations: {clashes if clashes else 'none'}")
    ticket_is_event = [loc(i) for i in individuals if (i, RDF.type, DUL.Event) in g and (i, RDF.type, URIRefT) in g]
    print(f"   negative test 'no ServiceTicket is a dul:Event': {'FAIL ' + str(len(ticket_is_event)) + ' tickets' if ticket_is_event else 'PASS'}")
from rdflib import URIRef
URIRefT = URIRef(SAF + "ServiceTicket")
good = Graph().parse("labs/ch79/saffron-dul-map.ttl")
run("thin hook (reviewed mapping)", good)
bad = Graph().parse("labs/ch79/saffron-dul-map.ttl")
bad.remove((URIRefT, RDFS.subClassOf, DUL.InformationObject)); bad.add((URIRefT, RDFS.subClassOf, DUL.Event))
run("same hook, but 'a ticket is an event' (a plausible-looking mistake)", bad)
