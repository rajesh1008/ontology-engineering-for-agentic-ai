"""Chapter 85: ontology-level metadata. Checks each Saffron release header for the fields that publication
checkers in the FAIR tradition (for example FOOPS!) and the LOT publication activity look for.
Run from code/lab-pack:  python labs/ch85_header.py"""
from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef
DCT = Namespace("http://purl.org/dc/terms/"); VANN = Namespace("http://purl.org/vocab/vann/")
FIELDS = [("title or label", [DCT.title, RDFS.label]), ("description", [DCT.description, RDFS.comment]),
          ("creator", [DCT.creator]), ("licence", [DCT.license]), ("version IRI", [OWL.versionIRI]),
          ("version info", [OWL.versionInfo]), ("prior version", [OWL.priorVersion]),
          ("created / modified date", [DCT.created, DCT.modified, DCT.issued]),
          ("preferred prefix", [VANN.preferredNamespacePrefix]), ("preferred namespace", [VANN.preferredNamespaceUri])]
for path in ["pack/saffron-v0.3.ttl", "pack/saffron-core.ttl", "labs/lab11/saffron-core-0.5.0.ttl"]:
    g = Graph().parse(path); o = next(g.subjects(RDF.type, OWL.Ontology))
    have = [name for name, ps in FIELDS if any(g.value(o, p) is not None for p in ps)]
    print(f"{path}: {len(have)}/{len(FIELDS)}   missing: {[n for n, _ in FIELDS if n not in have]}")
