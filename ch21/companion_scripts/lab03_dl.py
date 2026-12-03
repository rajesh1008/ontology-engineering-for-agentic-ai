"""Lab 3, part B: description-logic reasoning with HermiT and Pellet (owlready2, needs Java)."""
import os, tempfile, time, warnings
from rdflib import Graph, Literal, XSD
import owlready2
from owlready2 import (World, Thing, Not, AllDifferent, sync_reasoner, sync_reasoner_pellet,
                       OwlReadyInconsistentOntologyError)
warnings.filterwarnings("ignore")
BASE = "https://example.org/saffron#"

def owl2_file(extra_ttl=""):
    """Merge the pack into one RDF/XML file. HermiT accepts only the OWL 2 datatype map,
    which has xsd:dateTime but not xsd:date, so dates become midnight UTC date-times."""
    g = Graph()
    for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]: g.parse(f)
    if extra_ttl: g.parse(data="@prefix saf: <%s> .\n@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n%s" % (BASE, extra_ttl), format="turtle")
    for s, p, o in list(g):
        if o == XSD.date:
            g.remove((s, p, o)); g.add((s, p, XSD.dateTime))
        elif isinstance(o, Literal) and o.datatype == XSD.date:
            g.remove((s, p, o)); g.add((s, p, Literal(f"{o}T00:00:00Z", datatype=XSD.dateTime)))
    path = os.path.join(tempfile.mkdtemp(), "pack.owl")
    g.serialize(path, format="xml")
    return path

def fresh(extra_ttl=""):
    w = World()
    return w, w.get_ontology("file://" + owl2_file(extra_ttl)).load()

def run(label, world, onto, reasoner=sync_reasoner, **kw):
    t0 = time.perf_counter()
    try:
        with onto: reasoner(world, debug=0, **kw)
        verdict = "consistent"
    except OwlReadyInconsistentOntologyError:
        verdict = "INCONSISTENT"
    print(f"{label}: {verdict} ({time.perf_counter() - t0:.1f}s)")
    return verdict

# B1. The pack as shipped, with both reasoners
w, o = fresh(); run("B1 pack, HermiT", w, o)
try:
    w, o = fresh(); run("B1 pack, Pellet", w, o, sync_reasoner_pellet)
except owlready2.OwlReadyJavaError as e:
    print("B1 pack, Pellet: could not run ->", [l for l in str(e).splitlines() if "UnsupportedClassVersionError" in l][0][:150])

# B2. Put back the 0.3 domain axiom that Lab 2's diff showed was removed
w, o = fresh("saf:validFrom rdfs:domain saf:Warranty .")
run("B2 with 'validFrom rdfs:domain Warranty'", w, o)

# B3. No unique-name assumption: one appliance, two models, ofModel is functional
w, o = fresh("saf:unit_FL340_9999 a saf:Appliance ; saf:ofModel saf:FrostLine340 , saf:FrostLine520 .")
run("B3a appliance with two models", w, o)
# owlready2 does not copy HermiT's same-individual conclusions back, so ask OWL 2 RL (rule prp-fp) to show them
import owlrl
from rdflib import Namespace, OWL
S = Namespace(BASE)
g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl"]: g.parse(f)
g.parse(data=f"@prefix saf: <{BASE}> . saf:unit_FL340_9999 a saf:Appliance ; "
             "saf:ofModel saf:FrostLine340 , saf:FrostLine520 .", format="turtle")
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False).expand(g)
print("     OWL RL infers FrostLine340 owl:sameAs FrostLine520:", (S.FrostLine340, OWL.sameAs, S.FrostLine520) in g)
print("     FrostLine340 now has names:", sorted(str(x) for x in g.objects(S.FrostLine340, S.name)))
w, o = fresh("saf:unit_FL340_9999 a saf:Appliance ; saf:ofModel saf:FrostLine340 , saf:FrostLine520 .")
with o: AllDifferent(list(o.search(type=o.search_one(iri=BASE + "ProductModel"))))
run("B3b same, plus AllDifferent on product models", w, o)

# B4. An unsatisfiable class does not make the ontology inconsistent
w, o = fresh()
Appliance, Technician = o.search_one(iri=BASE + "Appliance"), o.search_one(iri=BASE + "Technician")
with o:
    class SelfRepairingAppliance(Thing):
        namespace = o
        equivalent_to = [Appliance & Technician]
run("B4 ontology with SelfRepairingAppliance", w, o)
print("     unsatisfiable classes:", [c.name for c in w.inconsistent_classes()])

# B5. Open world: who is NOT certified for the GH-200?
def not_gh200(closure_for_ravi):
    w, o = fresh()
    T = o.search_one(iri=BASE + "Technician"); cf = o.search_one(iri=BASE + "certifiedFor")
    gh = o.search_one(iri=BASE + "GH200"); fl = o.search_one(iri=BASE + "FrostLine340")
    with o:
        class NotGH200Technician(Thing):
            namespace = o
            equivalent_to = [T & Not(cf.value(gh))]
        if closure_for_ravi:
            ravi = o.search_one(iri=BASE + "tech_ravi")
            ravi.is_a.append(cf.only(owlready2.OneOf([fl])))          # Ravi is certified for nothing else
            AllDifferent(list(o.search(type=o.search_one(iri=BASE + "ProductModel"))))
    run(f"B5 {'with' if closure_for_ravi else 'without'} a closure axiom for Ravi", w, o)
    print("     inferred NotGH200Technician:", sorted(x.name for x in NotGH200Technician.instances()))
not_gh200(False); not_gh200(True)

# B6. The closed-world answer, from SPARQL over the same data
g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl"]: g.parse(f)
q = """PREFIX saf: <https://example.org/saffron#>
SELECT ?t WHERE { ?t a saf:Technician . FILTER NOT EXISTS { ?t saf:certifiedFor saf:GH200 } }"""
print("B6 SPARQL NOT EXISTS:", sorted(str(r.t).split("#")[1] for r in g.query(q)))
