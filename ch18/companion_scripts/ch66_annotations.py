"""Chapter 66: Kendall and McGuinness's Table 4.1 (terminology annotations mapped to standard vocabularies) as an audit
of the Saffron pack: for each annotation in the table that has a standard property (SKOS, Dublin Core), how many of
Saffron's own classes and properties carry it? Then one complete terminology record for saf:Warranty in those terms,
parsed to check it is valid Turtle.   Run from code/lab-pack:  python labs/ch66_annotations.py"""
from rdflib import Graph, Namespace, RDF, RDFS, OWL, SKOS, DCTERMS
S = Namespace("https://example.org/saffron#")
g = Graph().parse("pack/saffron-core.ttl")
terms = sorted({t for typ in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty) for t in g.subjects(RDF.type, typ) if str(t).startswith(str(S))}, key=str)
TABLE = [  # (element in Table 4.1, standard property the table points to, or an equivalent the pack might use)
    ("Preferred label", [SKOS.prefLabel, RDFS.label]), ("Alternate label", [SKOS.altLabel]),
    ("Definition", [SKOS.definition]), ("Identifier", [DCTERMS.identifier]),
    ("Scope note", [SKOS.scopeNote]), ("Example", [SKOS.example]),
    ("References", [DCTERMS.references]), ("Change note", [SKOS.changeNote]),
    ("Source / origin", [DCTERMS.source]), ("Steward / status (no SKOS/DC term)", [])]
print(f"Saffron terms audited: {len(terms)}")
for name, props in TABLE:
    n = sum(1 for t in terms if any(g.value(t, p) is not None for p in props))
    print(f"   {name:36} {n:2}/{len(terms)}" + ("   (Table 4.1 cites FIBO/FND or OMG terms; choose one)" if not props else ""))
missing_def = [str(t).split("#")[-1] for t in terms if g.value(t, SKOS.definition) is None]
print(f"terms without a definition: {len(missing_def)}: {missing_def[:8]}{' ...' if len(missing_def) > 8 else ''}")
record = """@prefix saf: <https://example.org/saffron#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:Warranty skos:prefLabel "warranty"@en ; skos:altLabel "guarantee"@en , "cover"@en , "membership"@en ;
  skos:definition "A dated agreement under which Saffron repairs one appliance for named kinds of work at no charge to the owner."@en ;
  skos:scopeNote "Use for the agreement, not for the document that states it (see ServiceBulletin and Chapter 77) and not for a plan tier."@en ;
  skos:example "w_5530: Standard plan for unit_BM_5530, 2026-05-21 to 2027-05-20."@en ;
  dct:identifier "SAF-T-0007" ; dct:source "Saffron service terms v3 (fictional), clause 2.1" ;
  skos:changeNote "2026-11-28: altLabel 'plan' removed; it names a PlanTier (Gold, Standard), not the agreement."@en ;
  dct:modified "2026-11-28"^^xsd:date ."""
r = Graph().parse(data=record, format="turtle")
print(f"terminology record for saf:Warranty: {len(r)} triples, {len(set(r.predicates()))} distinct annotation properties, parses: yes")
