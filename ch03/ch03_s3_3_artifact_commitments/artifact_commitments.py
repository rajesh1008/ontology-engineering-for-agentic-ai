"""Section 3.3 lab: classify Saffron artifacts by subject and expressive richness, then show that each
type commits a consumer to different things and needs a different review (fictional data; no language model).
A measures each artifact's constructs and namespaces and compares them with its declared type;
B re-measures the lab-pack core 0.4.0; C runs one competency question per artifact type against each artifact;
D applies each type's own review standard; E turns a browsing tree into subclass axioms;
F compares no import, a term-only profile, an axiom-preserving profile and a full import of PROV-O;
G checks a business-rules sheet for rules that nothing implements."""
import csv, hashlib, re
from itertools import product
from rdflib import Graph, Namespace, RDF, RDFS, OWL, BNode, Literal, URIRef
from rdflib.collection import Collection
from owlrl import DeductiveClosure, OWLRL_Semantics

SAF = Namespace("https://example.org/saffron#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
PROV = Namespace("http://www.w3.org/ns/prov#")
TASK = Namespace("https://example.org/task-scheduling#")
APP = Namespace("https://example.org/saffron-app#")
SHEET = "../ch02_s2_4_reference_sheet/reference_sheet.ttl"
DOMAIN = "../ch03_s3_2_ontoclean_review/revised_model.ttl"
NS = [("saf:", str(SAF)), ("svc:", "https://example.org/saffron-service#"), ("gl:", "https://example.org/saffron-glossary#"),
      ("task:", str(TASK)), ("app:", str(APP)), ("hc:", "https://example.org/harbour-clinic#"),
      ("ref:", "https://example.org/saffron-ref#"), ("skos:", str(SKOS)), ("prov:", str(PROV)),
      ("dct:", "http://purl.org/dc/terms/"), ("owl:", str(OWL)), ("rdfs:", str(RDFS)), ("rdf:", str(RDF)),
      ("xsd:", "http://www.w3.org/2001/XMLSchema#"), ("ontology-iri:", "https://example.org/"), ("ontology-iri:", "http://www.w3.org/ns/prov-o")]
def pfx(u):
    for p, ns in NS:
        if str(u).startswith(ns): return p
    return "other:"
n = lambda u: next((p + str(u)[len(ns):] for p, ns in NS if str(u).startswith(ns)), str(u))
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
def load(*files):
    g = Graph()
    for f in files: g.parse(f, format="xml" if f.endswith(".rdf") else "turtle")
    return g

# ---------- OWL 2 RL closure with prp-key applied by hand (owlrl 7.6.2 skips the last key property: U48)
def prp_key(g):
    added = 0
    for c, lst in list(g.subject_objects(OWL.hasKey)):
        props = list(Collection(g, lst)); keyed = {}
        for x in g.subjects(RDF.type, c):
            if isinstance(x, BNode): continue
            for combo in product(*[sorted(g.objects(x, p)) for p in props]):
                keyed.setdefault(combo, set()).add(x)
        for xs in keyed.values():
            for a in xs:
                for b in xs:
                    if a != b and (a, OWL.sameAs, b) not in g: g.add((a, OWL.sameAs, b)); added += 1
    return added
def closure(g):
    g = Graph() + g
    keys = list(g.triples((None, OWL.hasKey, None)))
    while True:
        for t in keys: g.remove(t)
        DeductiveClosure(OWLRL_Semantics).expand(g)
        for t in keys: g.add(t)
        if not prp_key(g): return g
def clashes(g):
    """Clashes found by query (U52: owlrl's messages can undercount)."""
    out = set()
    for c1, c2 in g.subject_objects(OWL.disjointWith):
        for x in set(g.subjects(RDF.type, c1)) & set(g.subjects(RDF.type, c2)):
            if not isinstance(x, BNode) and c1 != c2: out.add((n(x), " and ".join(sorted([n(c1), n(c2)]))))
    for ad in g.subjects(RDF.type, OWL.AllDisjointClasses):
        ms = list(Collection(g, g.value(ad, OWL.members)))
        for i, c1 in enumerate(ms):
            for c2 in ms[i + 1:]:
                for x in set(g.subjects(RDF.type, c1)) & set(g.subjects(RDF.type, c2)):
                    if not isinstance(x, BNode): out.add((n(x), " and ".join(sorted([n(c1), n(c2)]))))
    return sorted(out)

# ---------- A. what each artifact is made of
LEVELS = ["controlled list", "glossary", "thesaurus", "formal taxonomy", "formal instances",
          "properties (frames)", "value restrictions", "general logical constraints"]
def constructs(g):
    c = {"concepts": len(set(g.subjects(RDF.type, SKOS.Concept))),
         "definitions": len(list(g.triples((None, SKOS.definition, None)))),
         "broader/related": sum(len(list(g.triples((None, p, None)))) for p in (SKOS.broader, SKOS.narrower, SKOS.related)),
         "subClassOf": len(list(g.triples((None, RDFS.subClassOf, None)))),
         "instances": len({s for s, o in g.subject_objects(RDF.type) if not str(o).startswith((str(OWL), str(RDFS), str(RDF), str(SKOS)))}),
         "properties": len(set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, OWL.DatatypeProperty))),
         "domain/range": len(list(g.triples((None, RDFS.domain, None)))) + len(list(g.triples((None, RDFS.range, None)))),
         "restrictions": len(set(g.subjects(RDF.type, OWL.Restriction))) + len(set(g.subjects(RDF.type, OWL.FunctionalProperty))),
         "constraints": len(list(g.triples((None, OWL.disjointWith, None)))) + len(set(g.subjects(RDF.type, OWL.AllDisjointClasses)))
                        + len(list(g.triples((None, OWL.inverseOf, None)))) + len(list(g.triples((None, OWL.hasKey, None)))),
         "imports": len(list(g.triples((None, OWL.imports, None))))}
    score = [c["concepts"] or c["instances"], c["definitions"], c["broader/related"], c["subClassOf"], 0,
             c["properties"], c["restrictions"], c["constraints"]]
    level = max(i for i, v in enumerate(score) if v) if any(score) else 0
    return c, LEVELS[level]
def namespaces(g):
    used = {}
    for t in g:
        for x in t:
            if isinstance(x, URIRef): used[pfx(x)] = used.get(pfx(x), 0) + 1
    return {k: v for k, v in used.items() if k not in ("rdf:", "rdfs:", "owl:", "xsd:")}
print("=== A. Subject and expressive richness: declared vs measured")
MAN = list(csv.DictReader(open("manifest.csv")))
for m in MAN:
    g = load(m["file"]); c, level = constructs(g)
    shown = ", ".join(f"{k} {v}" for k, v in c.items() if v)
    flag = "" if level == m["declared_richness"] else f"   <-- declared '{m['declared_richness']}'"
    ns = ", ".join(f"{k}{v}" for k, v in sorted(namespaces(g).items()))
    print(f"  {m['artifact']} [{m['declared_subject']}]: {len(g)} triples; measured: {level}{flag}")
    print(f"    {shown}")
    print(f"    namespaces (IRI mentions, without rdf/rdfs/owl/xsd): {ns}")

# ---------- B. the lab-pack core, re-measured
print("\n=== B. The lab-pack core 0.4.0, re-measured")
CORE = "pack/saffron-core.ttl"
core = load(CORE)
text = open(CORE, encoding="utf8").read()
declared = re.findall(r"^@prefix\s+(\w*:)", text, re.M)
mentions = {}
for t in core:
    for x in t:
        if isinstance(x, URIRef): mentions[pfx(x)] = mentions.get(pfx(x), 0) + 1
        elif isinstance(x, Literal) and x.datatype: mentions[pfx(x.datatype)] = mentions.get(pfx(x.datatype), 0) + 1
print(f"  file sha256 {sha(CORE)[:16]}...; {len(core)} triples; prefixes declared: {' '.join(declared)}")
print("  (ontology-iri: counts the file's own ontology and prior-version IRIs, which sit outside the saf: namespace)")
print("  IRI mentions by namespace (subjects, predicates, objects, literal datatypes): "
      + ", ".join(f"{k} {v}" for k, v in sorted(mentions.items(), key=lambda kv: -kv[1])))
onto = next(core.subjects(RDF.type, OWL.Ontology))
hdr = {n(p): str(o) for p, o in core.predicate_objects(onto) if p != RDF.type}
print(f"  ontology {onto}: owl:imports {len(list(core.objects(onto, OWL.imports)))}; header: " + "; ".join(f"{k}={v}" for k, v in sorted(hdr.items())))
missing = [k for k in ("owl:versionIRI", "dct:license") if k not in hdr]
print(f"  header fields missing: {', '.join(missing)}")
prior = core.value(onto, OWL.priorVersion)
old = load("pack/saffron-v0.3.ttl"); old_onto = next(old.subjects(RDF.type, OWL.Ontology))
print(f"  owl:priorVersion {prior}: declared as an ontology or version IRI by a pack file? "
      f"{'yes' if (prior, RDF.type, OWL.Ontology) in old or (None, OWL.versionIRI, prior) in old else 'no'}"
      f" (saffron-v0.3.ttl declares {old_onto}, versionInfo {old.value(old_onto, OWL.versionInfo)}, versionIRI {old.value(old_onto, OWL.versionIRI)})")
sheet = load(SHEET)
double = sorted(n(c) for c in set(core.subjects(RDF.type, SKOS.Concept)) if (None, RDF.type, c) in sheet)
print(f"  IRIs that are SKOS concepts in the core and classes of individuals on the reference sheet: {', '.join(double) or 'none'}")

# ---------- C. one competency question per artifact type, asked of every artifact
print("\n=== C. Competency questions: number of answers from the reference sheet plus each artifact (after OWL 2 RL closure)")
P = "PREFIX saf: <https://example.org/saffron#> PREFIX skos: <http://www.w3.org/2004/02/skos/core#> PREFIX task: <https://example.org/task-scheduling#> PREFIX app: <https://example.org/saffron-app#> "
CQS = [("CQ1 Which statuses may a ticket take?", "SELECT ?v WHERE { ?s skos:inScheme saf:TicketStatusList ; skos:notation ?v }"),
       ("CQ2 What does 'in force' mean?", 'SELECT ?d WHERE { ?c skos:prefLabel "in force"@en ; skos:definition ?d }'),
       ("CQ3 Which labels may a caller use for faults under Cooling faults?", "SELECT ?l WHERE { ?c skos:broader saf:CoolingFaults ; skos:prefLabel|skos:altLabel ?l }"),
       ("CQ4 Which appliances does cust_anita_k own?", "SELECT ?x WHERE { saf:cust_anita_k saf:owns ?x . ?x a saf:Appliance }"),
       ("CQ5 Which records can the scheduler treat as requests?", "SELECT ?x WHERE { ?x a task:Request }"),
       ("CQ6 Which parameters does book_visit take?", "SELECT ?p WHERE { app:book_visit app:parameter ?p }")]
cols = [m for m in MAN if m["file"] != CORE]
short = {"ticket statuses": "list", "service-desk glossary": "gloss", "fault thesaurus": "thes", "parts catalog tree": "tree",
         "domain theory (Section 3.2)": "domain", "scheduling task model": "task", "booking application": "app"}
print("  " + " " * 66 + " ".join(f"{short[m['artifact']]:>6}" for m in cols) + "  sheet only")
merged = {m["artifact"]: closure(sheet + load(m["file"])) for m in cols}
base = closure(sheet)
for q, s in CQS:
    row = [len(list(merged[m["artifact"]].query(P + s))) for m in cols]
    print(f"  {q:<66}" + " ".join(f"{v:>6}" for v in row) + f"  {len(list(base.query(P + s))):>10}")

# ---------- D. each type has its own standard of review
print("\n=== D. Review standards by artifact type")
st = load("status_list.ttl"); used = load("../ch03_s3_2_ontoclean_review/saffron_3_2.ttl")
on_list = set(st.subjects(SKOS.inScheme, SAF.TicketStatusList))
vals = sorted({n(o) for o in used.objects(None, SAF.status)})
print(f"  controlled list: {len(on_list)} values; status values used by the Section 3.2 lab data: {', '.join(vals)}; "
      f"not on the list: {', '.join(v for v in vals if SAF[v.split(':')[1]] not in on_list) or 'none'}")
gl = load("glossary.ttl")
for c in sorted(gl.subjects(RDF.type, SKOS.Concept)):
    labels = [l for l in gl.objects(c, SKOS.prefLabel)]
    defs = [str(d) for d in gl.objects(c, SKOS.definition)]
    probs = []
    if len(defs) != 1: probs.append(f"{len(defs)} definitions")
    langs = [l.language for l in labels]
    if len(langs) != len(set(langs)): probs.append(f"S14: {len(labels)} preferred labels in one language ({', '.join(sorted(map(str, labels)))})")
    if any(re.search(rf"\b{re.escape(str(l))}\b", d, re.I) for l in labels for d in defs): probs.append("circular: the definition uses the term")
    if probs: print(f"  glossary {n(c)}: {'; '.join(probs)}")
th = load("fault_thesaurus.ttl"); thi = closure(th + load("vendor/skos.rdf"))
skos_n = len(load("vendor/skos.rdf")); before = len(closure(th)); added = len(thi) - before
s27 = sorted({" related ".join(sorted([n(a), n(b)])) for a, b in thi.subject_objects(SKOS.related)
              if (a, SKOS.broaderTransitive, b) in thi or (b, SKOS.broaderTransitive, a) in thi})
print(f"  thesaurus: closure {before} triples without SKOS, {len(thi)} with skos.rdf ({skos_n} triples) imported; about the thesaurus's own concepts: narrower {len(list(thi.triples((None, SKOS.narrower, None))))}, "
      f"broaderTransitive {len(list(thi.triples((None, SKOS.broaderTransitive, None))))}, "
      f"rdfs:label {len([1 for s_, o_ in thi.subject_objects(RDFS.label) if str(s_).startswith(str(SAF))])}; "
      f"clashes after import: {len(clashes(thi))}")
print(f"    S27 violations found by query: {', '.join(s27) or 'none'}; S27 stated as an OWL axiom in skos.rdf? "
      f"{'yes' if list(load('vendor/skos.rdf').triples((SKOS.related, OWL.propertyDisjointWith, None))) else 'no (rdfs:comment only)'}")
dom = closure(sheet + load(DOMAIN))
print(f"  domain theory: consistent with the reference sheet? {'yes' if not clashes(dom) else clashes(dom)}; "
      f"appliances on the sheet: {len(set(dom.subjects(RDF.type, SAF.Appliance)))} (OntoClean review: Section 3.2.10)")
tk = load("task_scheduling.ttl")
print(f"  task model: Saffron IRIs used: {namespaces(tk).get('saf:', 0)}; reused on the Harbour Clinic fixture: "
      f"{'consistent' if not clashes(closure(tk + load('clinic_reuse.ttl'))) else 'clash'}; "
      f"assignments found there: {len(set(closure(tk + load('clinic_reuse.ttl')).subjects(RDF.type, TASK.Assignment)))}")
ap = load("application_booking.ttl")
defined = set()
for f in ("task_scheduling.ttl", DOMAIN, SHEET, "application_booking.ttl"):
    g = load(f); defined |= {s for s in g.subjects(RDF.type, OWL.Class)} | {s for s, o in g.subject_objects(RDFS.subClassOf)} \
        | {o for s, o in g.subject_objects(RDFS.subClassOf)} | {o for s, o in g.subject_objects(RDF.type)}
for p in sorted(ap.objects(APP.book_visit, APP.parameter)):
    b = ap.value(p, APP.boundTo)
    ok = str(b).startswith("http://www.w3.org/2001/XMLSchema#") or b in defined
    print(f"  application: parameter {ap.value(p, APP.name)} -> {n(b)}: {'defined' if ok else 'NOT DEFINED anywhere in the closure'}")
CAT = {r["import_iri"]: r for r in csv.DictReader(open("catalog.csv"))}
def check_import(iri):
    r = CAT.get(str(iri))
    if not r: return "import_unresolved", None
    if not r["sha256"]: return "import_not_pinned", r["local_file"]
    return ("ok" if sha(r["local_file"]) == r["sha256"] else "import_hash_mismatch"), r["local_file"]
for iri in sorted(ap.objects(None, OWL.imports)):
    res, f = check_import(iri)
    hdr = "has an ontology header" if f and list(load(f).subjects(RDF.type, OWL.Ontology)) else "declares no owl:Ontology"
    print(f"  application: import {iri}: {res} ({f}; {hdr})")

# ---------- E. a browsing tree read as a taxonomy
print("\n=== E. The parts catalog tree read as subclass axioms")
tree = load("browse_tree.ttl")
naive = Graph()
for a, b in tree.subject_objects(SKOS.broader): naive.add((a, RDFS.subClassOf, b))
fix = Graph().parse(data="@prefix saf: <https://example.org/saffron#> . saf:comp_2291 a saf:Compressor .", format="turtle")
for label, g in [("as SKOS (browsing links)", sheet + fix + tree), ("naive: broader -> subClassOf", sheet + fix + naive),
                 ("naive + domain theory", sheet + fix + naive + load(DOMAIN))]:
    c = closure(g)
    print(f"  {label}: refrigerators {sorted(n(x) for x in c.subjects(RDF.type, SAF.Refrigerator))}; clashes {clashes(c) or 'none'}")

# ---------- F. no import, term-only profile, axiom-preserving profile, full import
print("\n=== F. Reusing PROV-O: four ways to commit to it (sheet + both alignment files)")
provf = "vendor/prov-o.ttl"; provg = load(provf)
align = load("alignment.ttl") + load("alignment_ops.ttl")
sig = {o for o in align.objects() if str(o).startswith(str(PROV))}
mireot = Graph()
for t in sig:
    mireot.add((t, RDF.type, OWL.Class)); mireot.add((t, RDFS.isDefinedBy, URIRef("http://www.w3.org/ns/prov-o-20130430")))
    for l in provg.objects(t, RDFS.label): mireot.add((t, RDFS.label, l))
axioms = Graph() + mireot
for s, p, o in provg:
    if s in sig and o in sig: axioms.add((s, p, o))
states = [("no PROV axioms", Graph()), ("term-only profile (MIREOT-style)", mireot),
          ("axiom-preserving profile", axioms), ("full import of PROV-O", provg)]
for label, extra in states:
    g = sheet + align + extra; c = closure(g)
    cl = [x for x in clashes(c) if "prov:" in x[1]]
    agents = sorted(n(x) for x in c.subjects(RDF.type, PROV.Agent))
    print(f"  {label}: +{len(extra)} triples, {len({x for x in extra.all_nodes() if isinstance(x, URIRef) and str(x).startswith(str(PROV))})} prov: terms; "
          f"closure {len(c)}; clashes {len(cl)}{' on ' + ', '.join(sorted({x for x, _ in cl})) if cl else ''}; prov:Agent {', '.join(agents) or 'none'}")
copied = sorted(f"{n(s)} {n(p)} {n(o)}" for s, p, o in axioms if p != RDFS.label and p != RDFS.isDefinedBy and p != RDF.type)
print(f"  axioms copied into the axiom-preserving profile besides declarations and labels: {'; '.join(copied)}")
for iri in ["http://www.w3.org/ns/prov-o", "http://www.w3.org/ns/prov-o-20130430"]:
    print(f"  owl:imports <{iri}>: {check_import(iri)[0]}")
print(f"  PROV-O file: {len(provg)} triples; owl:Ontology resources declared: {', '.join(sorted(str(o) for o in provg.subjects(RDF.type, OWL.Ontology)))}; "
      f"versionIRI {next(provg.objects(None, OWL.versionIRI))}; its own owl:imports: {len(list(provg.triples((None, OWL.imports, None))))}")

# ---------- G. hidden commitments in a business-rules sheet
print("\n=== G. Business rules and what implements them")
impl = {r["implementation"]: r for r in csv.DictReader(open("implementations.csv"))}
for r in csv.DictReader(open("rules.csv")):
    i = impl.get(r["implemented_by"])
    status = f"{i['kind']}, {i['status']}" if i else "NO IMPLEMENTATION: guidance only, or a policy nobody enforces"
    print(f"  {r['rule_id']}: {status}")
