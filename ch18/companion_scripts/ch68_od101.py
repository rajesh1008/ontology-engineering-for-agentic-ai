"""Chapter 68: Noy and McGuinness's class-hierarchy guidelines (Ontology Development 101, sections 4.1-4.4) as checks.
Applied to Saffron's core (fictional, 13 classes) and to schema.org (a large real vocabulary).
Input for schema.org: /workspace/data-vocabs/schemaorg.ttl, downloaded from
https://schema.org/version/latest/schemaorg-current-https.ttl (see Chapter 71).
Run from code/lab-pack:  python labs/ch68_od101.py"""
from collections import defaultdict
from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef
SDO = Namespace("https://schema.org/")

def audit(name, classes, parent_pairs, says_something):
    kids = defaultdict(set); parents = defaultdict(set)
    for c, p in parent_pairs:
        if c in classes and p in classes: kids[p].add(c); parents[c].add(p)
    def ancestors(c, seen=None):
        seen = set() if seen is None else seen
        for p in parents[c]:
            if p not in seen: seen.add(p); ancestors(p, seen)
        return seen
    cycles = sorted(str(c) for c in classes if c in ancestors(c))
    one = sorted(p for p in kids if len(kids[p]) == 1)
    many = sorted(((p, len(kids[p])) for p in kids if len(kids[p]) > 12), key=lambda x: -x[1])
    silent = sorted(c for c in classes if parents[c] and not says_something(c))
    short = lambda u: str(u).split("/")[-1].split("#")[-1]
    print(f"== {name}: {len(classes)} classes, {sum(len(v) for v in kids.values())} direct subclass links")
    print(f"   4.1 cycles in the hierarchy: {len(cycles)}")
    print(f"   4.2 classes with exactly one direct subclass: {len(one)}  e.g. " +
          ", ".join(f"{short(p)} > {short(next(iter(kids[p])))}" for p in one[:6]))
    print(f"   4.2 classes with more than a dozen direct subclasses: {len(many)}  largest: " +
          ", ".join(f"{short(p)} ({n})" for p, n in many[:6]))
    print(f"   4.4 subclasses with nothing of their own to say (no property has them as domain): {len(silent)} of "
          f"{sum(1 for c in classes if parents[c])}" + (f"  e.g. {', '.join(short(c) for c in silent[:8])}" if silent else ""))
    return kids, one, many, silent

# Saffron
core = Graph().parse("pack/saffron-core.ttl")
SAF = "https://example.org/saffron#"
classes = {c for c in core.subjects(RDF.type, OWL.Class) if str(c).startswith(SAF)}
domains = set(core.objects(None, RDFS.domain))
audit("Saffron core 0.4.0", classes, core.subject_objects(RDFS.subClassOf), lambda c: c in domains)

# schema.org: types are rdfs:Class; properties name their classes with schema:domainIncludes (Chapter 71)
s = Graph().parse("/workspace/data-vocabs/schemaorg.ttl")
types = {c for c in s.subjects(RDF.type, RDFS.Class) if str(c).startswith(str(SDO)) and (c, RDF.type, SDO.DataType) not in s}
dom = set(s.objects(None, SDO.domainIncludes))
kids, one, many, silent = audit("schema.org", types, s.subject_objects(RDFS.subClassOf), lambda c: c in dom)
mb = SDO.MedicalBusiness
print(f"   e.g. MedicalBusiness direct subclasses: {len(kids[mb])}; LocalBusiness direct subclasses: {len(kids[SDO.LocalBusiness])}")
