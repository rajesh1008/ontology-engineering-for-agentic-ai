"""Section 4.1 lab: triples, IRIs, literals, serializations, blank nodes and named graphs, measured on
Saffron's own files (fictional Saffron data; no language model; no network at run time).
A counts the atoms of the reference sheet and the Section 3.1 data and writes Chapter 3's distinctions as triples;
B shows that IRIs are names: prefix labels do not matter, one changed character does, and an ontology IRI,
  a version IRI and a file's bytes are three different things (BFO 2020, with records fetched before the run);
C compares typed, untyped, ill-typed and language-tagged literals;
D round-trips one slice through five syntaxes and checks three JSON-LD payloads by graph isomorphism;
E shows why a blank node cannot be updated from outside its document;
F puts facts, a staging claim and the vocabulary into named graphs and compares RDF 1.1 reification with RDF 1.2;
G runs the predicate intake gate on an extraction batch and a JSON-LD payload."""
import hashlib, logging
from rdflib import Graph, Dataset, Namespace, URIRef, Literal, BNode, RDF, RDFS, OWL, XSD
from rdflib.compare import isomorphic, to_isomorphic, graph_diff

logging.disable(logging.CRITICAL)          # rdflib logs a traceback for ill-typed literals; Part C reports them itself
SAF = Namespace("https://example.org/saffron#")
SVC = Namespace("https://example.org/saffron-service#")
OBO = Namespace("http://purl.obolibrary.org/obo/")
PROV = Namespace("http://www.w3.org/ns/prov#")
DCT = Namespace("http://purl.org/dc/terms/")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
GR = Namespace("https://example.org/saffron-graph/")
SHEET = "../ch02_s2_4_reference_sheet/reference_sheet.ttl"
DATA31 = "../ch03_s3_1_five_distinctions/saffron_3_1.ttl"
MODEL31 = "../ch03_s3_1_five_distinctions/revised_model.ttl"
BFO_PINNED = "../ch03_s3_4_foundation_hooks/vendor/bfo-core.ttl"
HOOK_BFO = "../ch03_s3_4_foundation_hooks/hooks/hook_bfo.ttl"
FX = "fixtures/"
PFX = [("saf:", str(SAF)), ("svc:", str(SVC)), ("obo:", str(OBO)), ("rdf:", str(RDF)), ("rdfs:", str(RDFS)),
       ("owl:", str(OWL)), ("xsd:", str(XSD)), ("prov:", str(PROV)), ("skos:", str(SKOS)), ("dct:", str(DCT)),
       ("gr:", str(GR)), ("qudt:", "http://qudt.org/schema/qudt/"), ("unit:", "http://qudt.org/vocab/unit/")]
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
def c(t):
    """Compact form for printing only; identity is always the full IRI."""
    if isinstance(t, BNode): return "_:b"
    if isinstance(t, Literal):
        s = '"%s"' % t
        if t.language: return s + "@" + t.language
        return s + ("^^" + c(t.datatype) if t.datatype else "")
    s = str(t)
    for p, ns in PFX:
        if s.startswith(ns) and s != ns: return p + s[len(ns):]
    return "<%s>" % s
def kind(t): return "IRI" if isinstance(t, URIRef) else "blank" if isinstance(t, BNode) else "literal"
def load(*fs, fmt=None):
    g = Graph()
    for f in fs: g.parse(f, format=fmt or ("json-ld" if f.endswith(".jsonld") else "nt" if f.endswith(".nt")
                                         else "xml" if f.endswith((".owl", ".rdf", ".body")) and "ttl" not in f else "turtle"))
    return g
def head(t): print("\n" + t + "\n" + "-" * len(t))

# ---------------------------------------------------------------- A
head("A. The atoms: what the reference sheet and the Section 3.1 data are made of")
sheet = load(SHEET); data = load(SHEET, DATA31); model = load(MODEL31)
for name, g in [("reference sheet", sheet), ("sheet + Section 3.1 data", data), ("Section 3.1 revised model", model)]:
    kinds = {pos: {} for pos in ("subject", "predicate", "object")}
    for tr in g:
        for pos, t in zip(("subject", "predicate", "object"), tr):
            kinds[pos][kind(t)] = kinds[pos].get(kind(t), 0) + 1
    print(f"{name}: {len(g)} triples; distinct subjects {len(set(g.subjects()))}, predicates {len(set(g.predicates()))}, "
          f"objects {len(set(g.objects()))}")
    for pos in ("subject", "predicate", "object"):
        print(f"  {pos:<9}", ", ".join(f"{k} {v}" for k, v in sorted(kinds[pos].items())))
dts = {}
for o in data.objects():
    if isinstance(o, Literal): dts[c(o.datatype) if o.datatype else ("rdf:langString" if o.language else "xsd:string (no datatype written)")] = dts.get(c(o.datatype) if o.datatype else ("rdf:langString" if o.language else "xsd:string (no datatype written)"), 0) + 1
print("literal objects by datatype (sheet + 3.1 data):", "; ".join(f"{k} {v}" for k, v in sorted(dts.items())))
tbox_preds = {RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range, OWL.disjointWith, OWL.hasKey}
def is_tbox(g, s, p, o):
    return p in tbox_preds or (p == RDF.type and str(o).startswith(str(OWL))) or p in (RDF.first, RDF.rest)
both = data + model
tb = sum(1 for tr in both if is_tbox(both, *tr)); print(f"TBox triples {tb}, ABox triples {len(both) - tb} (model + sheet + 3.1 data, {len(both)} in all)")
print("Triples about saf:cust_anita_k on the reference sheet, as N-Triples (full IRIs are the identity):")
for line in sorted(l for l in sheet.serialize(format="nt").splitlines() if l.startswith("<https://example.org/saffron#cust_anita_k>")):
    print("  " + line)
print("Chapter 3's distinctions, each written as one triple of the data:")
for label, (s, p) in [("kind (3.1.1)", (SAF["FL340-2291"], RDF.type)), ("part of, not subclass of (3.1.2)", (SAF.comp_2291, SAF.directPartOf)),
                      ("role in a dated relationship (3.1.3)", (SAF.cr_anita_k, SAF.party)), ("event with a date (3.1.4)", (SAF.visit_301, SAF.onDate)),
                      ("identity: the serial as a value (3.1.5)", (SAF["FL340-2291"], SAF.serial)), ("design vs unit (3.1.1)", (SAF["FL340-2291"], SAF.ofModel))]:
    o = sorted(data.objects(s, p))[0]
    print(f"  {label:<40} {c(s)} {c(p)} {c(o)} .")

# ---------------------------------------------------------------- B
head("B. IRIs are names, not pages")
g1, g2, g3 = load(FX + "anita_prefix_saf.ttl"), load(FX + "anita_prefix_s.ttl"), load(FX + "anita_http.ttl")
print("prefix saf: vs prefix s: (same namespace, other triple order): isomorphic", isomorphic(g1, g2), "| shared triples", len(g1 & g2))
print("saf: bound to https vs http namespace:                        isomorphic", isomorphic(g1, g3), "| shared triples", len(g1 & g3))
owner = lambda iri: len(list(sheet.triples((URIRef("https://example.org/saffron#cust_anita_k"), SAF.owns, URIRef(iri)))))
for iri in ["https://example.org/saffron#FL340-2291", "http://example.org/saffron#FL340-2291", "https://example.org/saffron#fl340-2291",
            "https://example.org/saffron#FL340%2D2291", "https://example.org/saffron-service#unit_FL_2291"]:
    print(f"  cust_anita_k owns <{iri}> ? {'yes' if owner(iri) else 'no'}")
print("svc:unit_FL_2291 and saf:FL340-2291 carry the same serial:",
      sorted(map(str, data.objects(SVC.unit_FL_2291, SAF.serial))) == sorted(map(str, data.objects(SAF["FL340-2291"], SAF.serial))),
      "| owl:sameAs stated:", (SVC.unit_FL_2291, OWL.sameAs, SAF["FL340-2291"]) in data, "| same RDF term:", SVC.unit_FL_2291 == SAF["FL340-2291"])
P = OBO.BFO_0000015
bfo = load(BFO_PINNED); hook = load(HOOK_BFO)
print(f"{P} in the pinned BFO 2020 file: label {c(bfo.value(P, RDFS.label))}; {len(list(bfo.triples((P, None, None))))} triples with it as subject, "
      f"{len(list(bfo.triples((None, None, P))))} as object; used as object in the Section 3.4 hook by",
      ", ".join(sorted(c(s) for s in hook.subjects(RDFS.subClassOf, P))))
print("Recorded HTTP behavior of the same names (fetched before the run; see FETCHED.txt):")
for f in ["fetched/bfo15.headers", "fetched/bfo_owl.headers", "fetched/bfo2020_ttl.headers"]:
    lines = [l.strip() for l in open(f, encoding="utf8") if l.lower().startswith(("http/", "location:"))]
    print("  " + f.split("/")[1].split(".")[0] + ":", " | ".join(lines[:3]))
rows = [("pinned copy (Section 3.4 lab)", BFO_PINNED, "turtle"), ("fetched via version IRI", "fetched/bfo2020_ttl.body", "turtle"),
        ("fetched via ontology IRI", "fetched/bfo_owl.body", "xml")]
gs = {}
for label, f, fmt in rows:
    g = Graph().parse(f, format=fmt); gs[label] = g
    o = next(g.subjects(RDF.type, OWL.Ontology))
    named = {x for x in g.subjects(RDF.type, OWL.Class) if isinstance(x, URIRef)}
    print(f"  {label:<30} ontology IRI {c(o)}; version IRI {c(g.value(o, OWL.versionIRI))}; {len(g)} triples; {len(named)} named classes; "
          f"label of BFO_0000015 {c(g.value(P, RDFS.label))}; sha256 {sha(f)[:12]}")
a_, b_ = gs["pinned copy (Section 3.4 lab)"], gs["fetched via version IRI"]
both_, only_a, only_b = graph_diff(to_isomorphic(a_), to_isomorphic(b_))
print(f"same version IRI, isomorphic graphs? {isomorphic(a_, b_)}: {len(both_)} triples shared, {len(only_a)} only in the pinned copy, {len(only_b)} only in the fetched file")
print("  predicates of the differing triples:", ", ".join(f"{c(p)} {n}" for p, n in sorted(
      {p: sum(1 for t in (only_a | only_b) if t[1] == p) for p in {t[1] for t in (only_a | only_b)}}.items(), key=lambda x: c(x[0]))))

# ---------------------------------------------------------------- C
head("C. Literals: lexical form, datatype, language")
typed = load(SHEET); plain = load(FX + "warranty_strings.ttl")
q = """PREFIX saf: <https://example.org/saffron#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?w ?until WHERE { ?w saf:validUntil ?until . FILTER(?until >= "2026-12-02"^^xsd:date) } ORDER BY ?w"""
for name, g in [("typed (reference sheet)", typed), ("untyped export", plain)]:
    r = [f"{c(w)} {u}" for w, u in g.query(q)]
    print(f"warranties in force on 2026-12-02, {name}: {len(r)}", ("-> " + "; ".join(r)) if r else "")
print("same lexical form, typed vs untyped, same RDF term?", Literal("2027-03-09", datatype=XSD.date) == Literal("2027-03-09"))
lab = load(FX + "labels.ttl")
a, b = lab.value(SAF.visit_303, SAF.durationHours), lab.value(SAF.visit_303, SAF.durationHoursAsBilled)
print(f'{c(a)} vs {c(b)}: same RDF term {a == b}; same value {a.eq(b)}; SPARQL "=" ->',
      list(lab.query('PREFIX saf: <https://example.org/saffron#> SELECT (?a = ?b AS ?x) WHERE { saf:visit_303 saf:durationHours ?a ; saf:durationHoursAsBilled ?b }'))[0][0])
bad = lab.value(SAF["W-std-9999"], SAF.validUntil)
print(f"{c(bad)}: parsed and kept {(SAF['W-std-9999'], SAF.validUntil, bad) in lab}; ill-typed {bad.ill_typed}; value {bad.value}")
labels = sorted(lab.objects(SAF.Refrigerator, SKOS.prefLabel), key=lambda x: x.language or "")
print("prefLabels of saf:Refrigerator:", ", ".join(c(x) for x in labels))
for tag in ["en", "hi", "mr"]:
    r = list(lab.query(f'PREFIX saf: <https://example.org/saffron#> PREFIX skos: <http://www.w3.org/2004/02/skos/core#> '
                       f'SELECT ?l WHERE {{ saf:Refrigerator skos:prefLabel ?l FILTER(langMatches(lang(?l), "{tag}")) }}'))
    print(f'  langMatches "{tag}": {", ".join(str(x[0]) for x in r)}')
alts = sorted(lab.objects(SAF.Refrigerator, SKOS.altLabel), key=str)
print("altLabels:", ", ".join(c(x) for x in sorted(alts, key=lambda x: (x.language or ""))),
      '| "fridge"@EN equals "fridge"@en:', Literal("fridge", lang="EN") == Literal("fridge", lang="en"),
      '| "fridge"@en equals "fridge":', Literal("fridge", lang="en") == Literal("fridge"))
try:
    Graph().parse(FX + "rdf12_direction.ttl", format="turtle"); print('RDF 1.2 directional string "..."@ur--rtl: parsed')
except Exception as e:
    print(f'RDF 1.2 directional string "..."@ur--rtl with rdflib: {type(e).__name__}')

# ---------------------------------------------------------------- D
head("D. One slice, five syntaxes, three JSON-LD payloads")
slice_ = Graph()
for s in [SAF.cust_anita_k, SAF["FL340-2291"], SAF["W-std-2291"]]:
    for tr in sheet.triples((s, None, None)): slice_.add(tr)
for p, ns in [("saf", SAF), ("xsd", XSD)]: slice_.bind(p, ns)
print(f"slice: {len(slice_)} triples about cust_anita_k, FL340-2291 and W-std-2291")
for fmt in ["turtle", "nt", "json-ld", "xml"]:
    text = slice_.serialize(format=fmt)
    back = Graph().parse(data=text, format=fmt)
    print(f"  {fmt:<8} {len(text.encode()):>5} bytes, {len(text.splitlines()):>3} lines; reparsed {len(back)} triples; isomorphic {isomorphic(slice_, back)}")
text = slice_.serialize(format="trig"); intog = Graph().parse(data=text, format="trig"); intods = Dataset(); intods.parse(data=text, format="trig")
named = [g for g in intods.graphs() if len(g)]
print(f"  trig     {len(text.encode()):>5} bytes, {len(text.splitlines()):>3} lines; into a plain Graph {len(intog)} triples; into a Dataset "
      f"{sum(len(g) for g in named)} triples in {len(named)} graph named by a {kind(named[0].identifier)}; isomorphic {isomorphic(slice_, named[0])}")
ref = load(FX + "anita_prefix_saf.ttl")
for f in ["anita_good.jsonld", "anita_string_object.jsonld", "anita_vocab_schema.jsonld"]:
    g = load(FX + f)
    print(f"{f}: {len(g)} triples; isomorphic with the Turtle {isomorphic(ref, g)}")
    for s_, p_, o_ in sorted(g, key=lambda t: str(t[1])):
        print(f"    {c(s_)} {c(p_)} {c(o_)}  [object is {kind(o_)}]")

# ---------------------------------------------------------------- E
head("E. Blank nodes: local names")
r1, r2 = load(FX + "visit_bnode.ttl"), load(FX + "visit_bnode.ttl")
b1 = sorted(str(o) for o in r1.objects(SAF.visit_301, SAF.duration)); b2 = sorted(str(o) for o in r2.objects(SAF.visit_301, SAF.duration))
print(f"two parses of the same file: {len(r1)} and {len(r2)} triples; blank-node labels equal {b1 == b2}; isomorphic {isomorphic(r1, r2)}; "
      f"union has {len(r1 + r2)} triples")
merged = load(FX + "visit_bnode.ttl", FX + "visit_bnode_correction.nt")
durs = sorted(int(merged.value(d, URIRef('http://qudt.org/schema/qudt/numericValue'))) for d in merged.objects(SAF.visit_301, SAF.duration))
print(f"a later write that says '_:b0' in its own document: visit_301 now has {len(durs)} durations {durs}")
sk1 = r1.skolemize(authority="https://example.org", basepath="/.well-known/genid/saffron/")
sk2 = r2.skolemize(authority="https://example.org", basepath="/.well-known/genid/saffron/")
o1 = sorted(sk1.objects(SAF.visit_301, None)); o2 = sorted(sk2.objects(SAF.visit_301, None))
print(f"skolemized: {len(o1)} objects of visit_301 are now IRIs ({sum(1 for o in o1 if str(o).startswith('https://example.org/.well-known/genid/saffron/'))} "
      f"under https://example.org/.well-known/genid/saffron/); blank nodes left {sum(1 for t in sk1 for x in t if isinstance(x, BNode))}; "
      f"skolemizing the second parse gives the same IRIs: {o1 == o2}")

# ---------------------------------------------------------------- F
head("F. Named graphs, and statements about statements")
ds = Dataset()
ds.graph(GR["tbox/3.1"]).parse(MODEL31, format="turtle")
ds.graph(GR.facts).parse(SHEET, format="turtle")
stg = ds.graph(GR.staging)
stg.add((SAF.cust_anita_p, SAF.owns, SAF["FL340-2291"]))
meta = ds.graph(GR.meta)
meta.add((GR.facts, PROV.wasDerivedFrom, URIRef("https://example.org/saffron-ref#sheet")))
meta.add((GR.staging, PROV.wasDerivedFrom, SAF.bulletin_501))
meta.add((GR.staging, DCT.created, Literal("2026-12-02", datatype=XSD.date)))
for g in sorted(ds.graphs(), key=lambda g: str(g.identifier)):
    if len(g): print(f"  graph {c(g.identifier):<16} {len(g):>3} triples")
qo = """PREFIX saf: <https://example.org/saffron#> SELECT ?g ?who WHERE { GRAPH ?g { ?who saf:owns saf:FL340-2291 } } ORDER BY ?g ?who"""
print("who owns FL340-2291, by graph:", "; ".join(f"{c(g)} {c(w)}" for g, w in ds.query(qo)))
qf = """PREFIX saf: <https://example.org/saffron#> SELECT ?who WHERE { GRAPH <https://example.org/saffron-graph/facts> { ?who saf:owns saf:FL340-2291 } }"""
print("the same question scoped to gr:facts:", ", ".join(c(w) for (w,) in ds.query(qf)))
for fmt in ["trig", "nquads"]:
    text = ds.serialize(format=fmt); back = Dataset(); back.parse(data=text, format=fmt)
    same = all(isomorphic(g, back.graph(g.identifier)) for g in ds.graphs() if len(g))
    print(f"  {fmt:<7} {len(text.splitlines()):>3} lines; quads {sum(len(g) for g in back.graphs())}; every named graph isomorphic after reparse {same}")
reif = load(FX + "reification_rdf11.ttl")
print(f"RDF 1.1 reification: {len(reif)} triples describe claim_502; is 'cust_anita_p owns FL340-2291' asserted in that graph? "
      f"{(SAF.cust_anita_p, SAF.owns, SAF['FL340-2291']) in reif}")
try:
    Graph().parse(FX + "rdf12_triple_term.ttl", format="turtle"); print("RDF 1.2 Turtle annotation: parsed")
except Exception as e:
    import re
    m = re.search(r"\((expected [^)]*)\)", str(e))
    print(f"RDF 1.2 Turtle (VERSION, ~ reifier, {{| annotation |}}) with rdflib: {type(e).__name__} on line 1, {m.group(1) if m else ''}")

# ---------------------------------------------------------------- G
head("G. The predicate intake gate")
allowed = [URIRef(l.strip()) for l in open(FX + "allowed_predicates_v1.txt", encoding="utf8") if l.strip() and not l.startswith("#")]
print(f"approved list v1: {len(allowed)} predicate IRIs; sha256 {sha(FX + 'allowed_predicates_v1.txt')[:12]}")
used = sorted(set(data.predicates()) - set(allowed), key=str)
print("predicates in sheet + 3.1 data not on the list:", ", ".join(c(p) for p in used))
def gate(g, source):
    out = []
    ns_ok = (str(SAF), str(RDF), str(RDFS), str(DCT))
    for s_, p_, o_ in sorted(g, key=lambda t: (str(t[0]), str(t[1]), str(t[2]))):
        if p_ in allowed: oc = "admitted"
        elif source == "payload" and not str(p_).startswith(ns_ok): oc = "context_minted_predicate"
        else: oc = "predicate_not_approved"
        out.append((oc, s_, p_, o_))
    return out
batch = load(FX + "incoming_batch.ttl"); payload = load(FX + "incoming_payload.jsonld")
res = gate(batch, "batch") + gate(payload, "payload")
for oc, s_, p_, o_ in res:
    print(f"  {oc:<25} {c(s_)} {c(p_)} {c(o_)}")
tally = {}
for oc, *_ in res: tally[oc] = tally.get(oc, 0) + 1
print("tally:", ", ".join(f"{k} {v}" for k, v in sorted(tally.items())), f"(of {len(res)})")
tpl = "PREFIX saf: <https://example.org/saffron#> SELECT ?u WHERE { saf:cust_anita_k saf:owns ?u } ORDER BY ?u"
raw = batch + payload; adm = Graph()
for oc, s_, p_, o_ in res:
    if oc == "admitted": adm.add((s_, p_, o_))
print("template 'what does cust_anita_k own?' over the raw batch:", ", ".join(c(u) for (u,) in raw.query(tpl)),
      "| over admitted triples:", ", ".join(c(u) for (u,) in adm.query(tpl)), "| on the sheet:", ", ".join(c(u) for (u,) in sheet.query(tpl)))
