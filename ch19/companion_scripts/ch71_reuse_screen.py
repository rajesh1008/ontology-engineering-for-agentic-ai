"""Chapter 71: Kendall and McGuinness's reuse screen (section 5.3), run on four real vocabularies and the pack.
Gate 1 licence; gate 2 maintenance signals; gate 3 parses; gate 4 consistent under a complete reasoner (HermiT);
then metadata completeness (label, definition, source) and how many Saffron terms the candidate's labels touch."""
import os, re, tempfile, time, warnings
from rdflib import Graph, RDF, RDFS, OWL, SKOS, URIRef, Literal, Namespace
from rdflib.namespace import DCTERMS, DC
from owlready2 import World, sync_reasoner, OwlReadyInconsistentOntologyError
warnings.filterwarnings("ignore")
SDO = Namespace("https://schema.org/"); CC = Namespace("http://creativecommons.org/ns#")
CANDIDATES = [("PROV-O", "labs/ch71/prov-o.ttl", "http://www.w3.org/ns/prov#"),
              ("SKOS", "labs/ch71/skos.rdf", "http://www.w3.org/2004/02/skos/core#"),
              ("DUL 3.34", "labs/ch79/DUL-3.34.owl", "http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#"),
              ("schema.org", "/workspace/data-vocabs/schemaorg.ttl", "https://schema.org/"),
              ("Saffron pack", "pack/saffron-core.ttl", "https://example.org/saffron#")]
saf = Graph(); saf.parse("pack/saffron-core.ttl")
saf_terms = {re.sub(r"([a-z])([A-Z])", r"\1 \2", str(s).split("#")[-1]).lower()
             for s in set(saf.subjects(RDF.type, OWL.Class)) | set(saf.subjects(RDF.type, OWL.ObjectProperty))
             | set(saf.subjects(RDF.type, OWL.DatatypeProperty)) if "saffron" in str(s)}

def licence(g):
    hits = [(p, o) for p in (DCTERMS.license, DCTERMS.rights, DC.rights, CC.license, URIRef("http://purl.org/dc/elements/1.1/rights"))
            for o in g.objects(None, p)]
    if hits: return f"{hits[0][0].split('/')[-1]}: {str(hits[0][1])[:60]}"
    for s in g.subjects(RDF.type, OWL.Ontology):
        for o in g.objects(s, RDFS.comment):
            if re.search(r"licen[cs]e", str(o), re.I): return "in ontology comment only"
    return None

def consistent(g):
    from rdflib import XSD
    g = Graph() + g
    for s_, p_, o_ in list(g):     # HermiT's datatype map has dateTime but not date
        if o_ == XSD.date: g.remove((s_, p_, o_)); g.add((s_, p_, XSD.dateTime))
    path = os.path.join(tempfile.mkdtemp(), "c.owl"); g.serialize(path, format="xml")
    w = World(); o = w.get_ontology("file://" + path).load(); t0 = time.perf_counter()
    try:
        with o: sync_reasoner(w, debug=0)
        return f"consistent ({time.perf_counter()-t0:.1f}s)"
    except OwlReadyInconsistentOntologyError: return "INCONSISTENT"
    except Exception as e: return f"reasoner error: {type(e).__name__}"

for name, path, ns in CANDIDATES:
    g = Graph()
    try: g.parse(path); parsed = f"parses ({len(g)} triples)"
    except Exception as e: print(name, "does not parse:", e); continue
    terms = [s for s in set(g.subjects(RDF.type, OWL.Class)) | set(g.subjects(RDF.type, RDFS.Class))
             | set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, OWL.DatatypeProperty))
             | set(g.subjects(RDF.type, RDF.Property)) if str(s).startswith(ns)]
    lab = sum(1 for t in terms if (t, RDFS.label, None) in g or (t, SKOS.prefLabel, None) in g)
    PROV = Namespace("http://www.w3.org/ns/prov#")
    DEF_P = (RDFS.comment, SKOS.definition, PROV.definition, PROV.editorsDefinition)   # PROV-O's own annotation properties too
    dfn = sum(1 for t in terms if any((t, p, None) in g for p in DEF_P))
    dfn_generic = sum(1 for t in terms if (t, RDFS.comment, None) in g or (t, SKOS.definition, None) in g)
    src = sum(1 for t in terms if any((t, p, None) in g for p in (DCTERMS.source, DCTERMS.references, DC.source, PROV.dm, PROV.constraints, SDO.source)))   # each vocabulary has its own
    dby = sum(1 for t in terms if (t, RDFS.isDefinedBy, None) in g)
    dep = sum(1 for _ in g.subjects(OWL.deprecated, Literal(True))) + sum(1 for _ in g.subjects(SDO.supersededBy, None))
    ver = [str(o)[:40] for p in (OWL.versionInfo, OWL.versionIRI) for o in g.objects(None, p)][:1]
    words = set()
    for t in terms:
        for l in list(g.objects(t, RDFS.label)) + [Literal(str(t)[len(ns):])]:
            words.add(re.sub(r"([a-z])([A-Z])", r"\1 \2", str(l)).lower())
    touch = sorted(s for s in saf_terms if s in words)
    n = len(terms) or 1
    print(f"== {name}: {parsed}; {len(terms)} terms in its namespace")
    print(f"   licence: {licence(g) or 'NONE FOUND'}")
    print(f"   maintenance: version {ver[0] if ver else 'none'}; deprecated/superseded terms: {dep}")
    print(f"   reasoner: {consistent(g)}")
    print(f"   metadata: label {lab/n:.0%}, definition {dfn/n:.0%}{f' (generic rdfs:comment/skos:definition only: {dfn_generic/n:.0%})' if dfn != dfn_generic else ''}, definition source {src/n:.0%} (rdfs:isDefinedBy {dby/n:.0%})")
    if name != "Saffron pack":
        print(f"   Saffron terms whose name matches a {name} term exactly: {len(touch)}/{len(saf_terms)} {touch[:8]}")
