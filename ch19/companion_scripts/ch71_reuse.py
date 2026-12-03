"""Chapter 71 worked example: Step 4 (reuse) measured against the real schema.org vocabulary.
Input: /workspace/data-vocabs/schemaorg.ttl, downloaded from https://schema.org/version/latest/schemaorg-current-https.ttl
Run from code/lab-pack:  python labs/ch71_reuse.py"""
import re
from rdflib import Graph, RDF, RDFS, Namespace, URIRef
SCHEMA = Namespace("https://schema.org/")
s = Graph().parse("/workspace/data-vocabs/schemaorg.ttl")
core = Graph().parse("labs/lab11/saffron-core-0.5.0.ttl")
from rdflib import OWL
loc = lambda t: str(t).rsplit("/", 1)[-1].split("#")[-1]
classes = {c for c in s.subjects(RDF.type, RDFS.Class) if str(c).startswith(str(SCHEMA))}; props = {p for p in s.subjects(RDF.type, RDF.Property) if str(p).startswith(str(SCHEMA))}
ver = next((str(o) for o in s.objects(None, URIRef("https://schema.org/schemaVersion"))), "?")
print(f"schema.org file: {len(s)} triples, {len(classes)} types, {len(props)} properties (option 1, import all, brings all of it)\n")

def candidates(term):
    words = re.findall(r"[A-Z][a-z]+", term) or [term]
    exact = [c for c in classes if loc(c).lower() == term.lower()]
    part = [c for c in classes if c not in exact and any(w.lower() == x.lower() for w in words for x in re.findall(r"[A-Z][a-z]+", loc(c)))]
    part = list({loc(c): c for c in part}.values()); return exact, sorted(part, key=lambda c: (len(loc(c)), loc(c)))[:4]
print("1. Candidate types for each Saffron class (by name)")
for c in sorted(core.subjects(RDF.type, OWL.Class), key=str):
    ex, part = candidates(loc(c))
    print(f"   saf:{loc(c):<18} exact: {[loc(x) for x in ex] or '-'}   partial: {[loc(x) for x in part]}")

def props_of(t):
    """properties whose domainIncludes is t or one of its superclasses"""
    sup = {t} | set(s.transitive_objects(t, RDFS.subClassOf))
    return sorted(loc(p) for p in props if set(s.objects(p, SCHEMA.domainIncludes)) & sup)
print("\n2. Read before reusing: what the candidates actually say")
for t in ["WarrantyPromise", "Certification", "ProductModel", "IndividualProduct", "Person"]:
    T = SCHEMA[t]; comment = str(next(s.objects(T, RDFS.comment), "")).replace("\n", " ")
    part = [loc(x) for x in s.objects(T, SCHEMA.isPartOf)]
    print(f"   schema:{t}{' [' + ', '.join(part) + ']' if part else ''}: {comment[:150]}")
for p in ["serialNumber", "warranty", "durationOfWarranty", "warrantyScope", "isVariantOf", "model"]:
    P = SCHEMA[p]
    print(f"   schema:{p:<18} domainIncludes {sorted(loc(x) for x in s.objects(P, SCHEMA.domainIncludes))}  rangeIncludes {sorted(loc(x) for x in s.objects(P, SCHEMA.rangeIncludes))}")

print("\n3. Check the chapter's own reuse decision: saf:Customer rdfs:subClassOf schema:Person")
cdef = next(core.objects(URIRef("https://example.org/saffron#Customer"), URIRef("http://www.w3.org/2004/02/skos/core#definition")))
pdef = next(core.objects(URIRef("https://example.org/saffron#Party"), URIRef("http://www.w3.org/2004/02/skos/core#definition")))
print(f"   saf:Customer: '{cdef}'  (subclass of saf:Party: '{pdef}')")
print(f"   schema:Person and schema:Organization share a superclass other than Thing? "
      f"{sorted(loc(x) for x in (set(s.transitive_objects(SCHEMA.Person, RDFS.subClassOf)) & set(s.transitive_objects(SCHEMA.Organization, RDFS.subClassOf))) - {SCHEMA.Person, SCHEMA.Organization, SCHEMA.Thing}) or 'none'}")
print(f"   properties whose rangeIncludes has both Person and Organization (schema.org's own 'party' pattern): "
      f"{len([p for p in props if {SCHEMA.Person, SCHEMA.Organization} <= set(s.objects(p, SCHEMA.rangeIncludes))])}, e.g. "
      f"{sorted(loc(p) for p in props if {SCHEMA.Person, SCHEMA.Organization} <= set(s.objects(p, SCHEMA.rangeIncludes)))[:6]}")
