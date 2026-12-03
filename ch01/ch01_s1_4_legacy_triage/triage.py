"""Section 1.4 lab: triage inherited ontology files before anyone trusts them.
Fictional Saffron files. Run: python triage.py inherited/*.daml inherited/*.owl inherited/*.ttl"""
import sys, rdflib
from rdflib import Graph, RDF, OWL
from rdflib.util import guess_format

FAMILIES = {                                   # namespace -> language family
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#": "RDF",
    "http://www.w3.org/2000/01/rdf-schema#": "RDFS",
    "http://www.w3.org/2002/07/owl#": "OWL",
    "http://www.daml.org/2001/03/daml+oil#": "DAML+OIL (legacy)",
    "http://www.w3.org/2004/02/skos/core#": "SKOS",
    "http://www.w3.org/ns/shacl#": "SHACL",
}
OWL2_ONLY = [OWL.hasKey, OWL.propertyChainAxiom, OWL.qualifiedCardinality, OWL.NamedIndividual]
DAML = rdflib.Namespace("http://www.daml.org/2001/03/daml+oil#")
LANGUAGE_DOCS = {"http://www.daml.org/2001/03/daml+oil"}   # importing the language itself
LOCAL_CATALOG = {}                             # approved local copies of imported ontologies

def parse(path):
    """Step 0: the extension is a hint, not a fact. Try the guess, then the others."""
    guess = guess_format(path) or "unknown"
    for fmt in [guess, "xml", "turtle"]:
        try:
            g = Graph(); g.parse(path, format=fmt); return g, guess, fmt
        except Exception:
            continue
    return None, guess, None

def triage(path):
    g, guess, fmt = parse(path)
    print(f"== {path}")
    if g is None:
        print("   syntax: unparseable -> REFUSE: not RDF"); return
    print(f"   syntax: extension suggests {guess}; parsed as {fmt}; {len(g)} triples")
    used = {str(t) for trip in g for t in trip if isinstance(t, rdflib.URIRef)}
    fams = sorted({f for ns, f in FAMILIES.items() if any(u.startswith(ns) for u in used)})
    imports = [str(o) for p in (OWL.imports, DAML.imports) for o in g.objects(None, p)]
    print(f"   (1) imports: {imports or 'none'}")
    ver = [str(o) for p in (OWL.versionIRI, OWL.versionInfo, DAML.versionInfo) for o in g.objects(None, p)]
    print(f"   (2) version: {ver or 'NONE'}")
    print(f"   (3) language families used: {', '.join(fams)}")
    owl2 = sorted({str(p).split('#')[1] for p in OWL2_ONLY if (None, p, None) in g or (None, RDF.type, p) in g})
    print(f"       OWL 2-only constructs: {owl2 or 'none'}")
    owl_used = sum(1 for t in g if any(str(x).startswith(str(OWL)) for x in t))
    print(f"       triples an OWL tool would read as OWL: {owl_used} of {len(g)}")
    issues = []
    if "DAML+OIL (legacy)" in fams:
        issues.append("legacy DAML+OIL vocabulary: needs a reviewed translation, not a namespace swap")
    if "SHACL" in fams and "OWL" in fams:
        issues.append("mixed content: shapes inside the ontology file; move them to a shapes graph")
    if guess == "unknown":
        issues.append(f"unrecognized extension: record the real syntax ({fmt})")
    elif guess != fmt:
        issues.append(f"extension says {guess} but content is {fmt}: record the real syntax")
    for iri in imports:
        if iri not in LANGUAGE_DOCS and iri not in LOCAL_CATALOG:
            issues.append(f"import closure incomplete: no approved local copy of {iri}")
    if not ver:
        issues.append("no version: cannot pin it")
    verdict = "UNAPPROVED INPUT" if issues else "READY FOR REVIEW"
    print(f"   (4)-(5) verdict: {verdict}")
    for i in issues:
        print(f"       - {i}")

if __name__ == "__main__":
    print(f"Python {sys.version.split()[0]} | rdflib {rdflib.__version__}")
    for p in sys.argv[1:]:
        triage(p)
