"""Chapter 65: two 'before you begin' checks from Kendall and McGuinness (2019, ch. 2), run on Saffron (fictional).
A. Abstraction layers: which of their four architecture layers does each namespace Saffron uses belong to?
B. Coverage: every capability and every information element is addressed by at least one use case; information
   elements appear as actors; use cases cite their references; every CQ in the registry belongs to a use case.
Run from code/lab-pack:  python labs/ch65_architecture.py"""
import yaml
from rdflib import Graph, URIRef, RDF, OWL
from rdflib.namespace import SKOS

g = Graph().parse("pack/saffron-core.ttl") + Graph().parse("pack/data.ttl")
LAYER = {  # namespace -> layer, following K&M's finance example (DC, SKOS, PROV-O in layer 1; dates/geo in layer 2)
    "http://purl.org/dc/terms/": "1 metadata and provenance", "http://www.w3.org/2004/02/skos/core#": "1 metadata and provenance",
    "http://www.w3.org/ns/prov#": "1 metadata and provenance",
    "http://www.w3.org/2001/XMLSchema#": "2 domain-independent (dates, places...)", "http://www.w3.org/2006/time#": "2 domain-independent (dates, places...)",
    "https://example.org/saffron#": "4 problem-specific"}
SKIP = ("http://www.w3.org/1999/02/22-rdf-syntax-ns#", "http://www.w3.org/2000/01/rdf-schema#", "http://www.w3.org/2002/07/owl#")
def ns(u): s = str(u); return s[: max(s.rfind("#"), s.rfind("/")) + 1]
HEADER = {URIRef("https://example.org/saffron"), URIRef("https://example.org/saffron/0.3.0")}  # ontology and version IRIs
distinct = {}
for t in g:
    for x in t:
        if isinstance(x, URIRef) and x not in HEADER and not str(x).startswith(SKIP) and (t[1] != RDF.type or x != t[0]):
            distinct.setdefault((LAYER.get(ns(x), "? unclassified"), ns(x)), set()).add(x)
print("A. Namespaces in saffron-core 0.4.0 + data, by Kendall-McGuinness layer (distinct terms used)")
for layer in ["1 metadata and provenance", "2 domain-independent (dates, places...)", "3 domain standards (FIBO, UMLS, ...)", "4 problem-specific", "? unclassified"]:
    rows = [(n, len(v)) for (l, n), v in distinct.items() if l == layer]
    print(f"  Layer {layer}: " + (", ".join(f"{n} ({c})" for n, c in sorted(rows)) if rows else "nothing"))
saf_classes = sorted(str(c).split("#")[1] for c in g.subjects(RDF.type, OWL.Class) if str(c).startswith("https://example.org/saffron#"))
print(f"  saf: classes ({len(saf_classes)}): {', '.join(saf_classes)}")

ba = yaml.safe_load(open("labs/ch65/business-architecture.yaml")); reg = yaml.safe_load(open("pack/cqs.yaml"))
ucs = ba["use_cases"]
print("\nB. Coverage of the business architecture by use cases")
for cap in ba["capabilities"]:
    by = [u.split()[0] for u, d in ucs.items() if cap in d["capabilities"]]
    print(f"  capability {cap:38} {'covered by ' + ', '.join(by) if by else 'NOT COVERED by any use case'}")
for el, cls in ba["information_elements"].items():
    by = [u.split()[0] for u, d in ucs.items() if el in d["actors"]]
    kind = OWL.Class if cls and not cls.startswith("scheme:") else SKOS.ConceptScheme
    local = cls.split(":")[-1] if cls else None
    defined = cls and (URIRef("https://example.org/saffron#" + local), RDF.type, kind) in g
    print(f"  information {el:18} actor in: {', '.join(by) or '-':14} carried by: {cls if defined else ('MISSING ' + cls if cls else 'nothing chosen')}")
for u, d in ucs.items():
    if not d["references"]: print(f"  {u}: cites NO reference material")
used = {c for d in ucs.values() for c in d["cqs"]}
print(f"  CQs in the registry that no use case owns: {[c['id'] for c in reg['cqs'] if c['id'] not in used]}")
