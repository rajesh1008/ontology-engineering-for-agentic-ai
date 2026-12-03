"""Section 3.4 lab: what three foundational ontologies commit Saffron to, and how a thin hook keeps that
commitment small, reviewable and switchable (fictional Saffron data; no language model; no network).
A measures BFO 2020, DUL 3.34 and gUFO 1.0.0 as files (with PROV-O from Section 3.3 for scale);
B prints the same Saffron classes placed by three reviewed hooks; C loads each hook plus a colleague's
unreviewed draft under four reuse states (no axioms, term-only, axiom-preserving profile, full import);
D asks operational and typological questions with each hook switched off and on;
E runs the change-ticket gate on ten proposed alignments."""
import csv, hashlib
from itertools import product
from rdflib import Graph, Namespace, RDF, RDFS, OWL, BNode, Literal, URIRef
from rdflib.collection import Collection
from owlrl import DeductiveClosure, OWLRL_Semantics

SAF = Namespace("https://example.org/saffron#")
OBO = Namespace("http://purl.obolibrary.org/obo/")
DUL = Namespace("http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#")
GUFO = Namespace("http://purl.org/nemo/gufo#")
SHEET = "../ch02_s2_4_reference_sheet/reference_sheet.ttl"
DOMAIN = "../ch03_s3_2_ontoclean_review/revised_model.ttl"
DATA31 = "../ch03_s3_1_five_distinctions/saffron_3_1.ttl"
PROVF = "../ch03_s3_3_artifact_commitments/vendor/prov-o.ttl"
F = {"BFO 2020": dict(file="vendor/bfo-core.ttl", ns=str(OBO) + "BFO_", pfx="bfo:", hook="hooks/hook_bfo.ttl",
                      draft="drafts/draft_bfo.ttl", event=OBO.BFO_0000003, root=OBO.BFO_0000001),
     "DUL 3.34": dict(file="vendor/DUL-3.34.owl", ns=str(DUL), pfx="dul:", hook="hooks/hook_dul.ttl",
                      draft="drafts/draft_dul.ttl", event=DUL.Event, root=DUL.Entity),
     "gUFO 1.0.0": dict(file="vendor/gufo.ttl", ns=str(GUFO), pfx="gufo:", hook="hooks/hook_gufo.ttl",
                        draft="drafts/draft_gufo.ttl", event=GUFO.Event, root=None)}
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
def load(*files):
    g = Graph()
    for f in files: g.parse(f, format="xml" if f.endswith((".owl", ".rdf")) else "turtle")
    return g
FOUND = {k: load(v["file"]) for k, v in F.items()}
def n(u):
    s = str(u)
    for k, v in F.items():
        if s.startswith(v["ns"]):
            if k == "BFO 2020":
                lab = next((str(l) for l in FOUND[k].objects(u, RDFS.label) if getattr(l, "language", None) in ("en", None)), s)
                return f"bfo:{lab}"
            return v["pfx"] + s[len(v["ns"]):]
    for p, ns in [("saf:", str(SAF)), ("svc:", "https://example.org/saffron-service#"), ("owl:", str(OWL)), ("rdfs:", str(RDFS))]:
        if s.startswith(ns): return p + s[len(ns):]
    return s
def infound(u, k): return isinstance(u, URIRef) and str(u).startswith(F[k]["ns"])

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
def disjoint_pairs(g):
    pairs = set()
    for a, b in g.subject_objects(OWL.disjointWith):
        if isinstance(a, URIRef) and isinstance(b, URIRef) and a != b: pairs.add(tuple(sorted([a, b])))
    for ad in g.subjects(RDF.type, OWL.AllDisjointClasses):
        ms = list(Collection(g, g.value(ad, OWL.members)))
        for i, a in enumerate(ms):
            for b in ms[i + 1:]: pairs.add(tuple(sorted([a, b])))
    return pairs
def clashes(g):
    """Clashes found by query (U52: owlrl's messages can undercount)."""
    out = set()
    for a, b in disjoint_pairs(g):
        for x in set(g.subjects(RDF.type, a)) & set(g.subjects(RDF.type, b)):
            if isinstance(x, URIRef) and str(x).startswith(str(SAF)): out.add((n(x), f"{n(a)} / {n(b)}"))
    return sorted(out)
def ancestors(g, c):
    seen, todo = [], [c]
    while todo:
        for s in sorted(g.objects(todo.pop(0), RDFS.subClassOf)):
            if isinstance(s, URIRef) and s not in seen: seen.append(s); todo.append(s)
    return seen
CATALOG = {r["import_iri"]: r for r in csv.DictReader(open("catalog.csv"))}
def check_import(iri):
    r = CATALOG.get(str(iri))
    if r is None: return "import_unresolved"
    if not r["sha256"]: return "import_not_pinned"
    return "ok" if sha(r["local_file"]) == r["sha256"] else "import_hash_mismatch"

# ---------- A. three foundations as files
print("=== A. Three foundational ontologies, measured as files (PROV-O from Section 3.3 for scale)")
for k, v in list(F.items()) + [("PROV-O 2013", dict(file=PROVF, ns="http://www.w3.org/ns/prov#"))]:
    g = FOUND.get(k) or load(v["file"])
    classes = {c for c in g.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and str(c).startswith(v["ns"])}
    props = {p for p in g.subjects(RDF.type, OWL.ObjectProperty) if isinstance(p, URIRef)}
    onts = sorted(str(o) for o in g.subjects(RDF.type, OWL.Ontology))
    vi = sorted(str(o) for o in g.objects(None, OWL.versionIRI))
    lic = sorted(str(o) for o in g.objects(None, URIRef("http://purl.org/dc/terms/license")))
    print(f"  {k}: {len(g)} triples; {len(classes)} named classes; {len(props)} object properties; "
          f"{len(disjoint_pairs(g))} disjoint class pairs; owl:imports {len(list(g.objects(None, OWL.imports)))}")
    print(f"    ontology IRI {', '.join(onts)}; versionIRI {', '.join(vi) or 'none'}; license {', '.join(lic) or 'none in file'}")
    if k in F: print(f"    sha256 {sha(v['file'])[:16]}")
for iri in ["http://purl.obolibrary.org/obo/bfo.owl", "http://purl.obolibrary.org/obo/bfo/2020/bfo-core.ttl",
            "http://www.ontologydesignpatterns.org/ont/dul/DUL.owl", "http://purl.org/nemo/gufo#", "http://purl.org/nemo/gufo#/1.0.0"]:
    print(f"  owl:imports <{iri}>: {check_import(iri)}")
print("  First cut under the root, and which pairs of it the file states disjoint:")
for k, v in F.items():
    g = FOUND[k]
    roots = [v["root"]] if v["root"] else sorted(c for c in g.subjects(RDF.type, OWL.Class)
              if infound(c, k) and not any(isinstance(s, URIRef) for s in g.objects(c, RDFS.subClassOf)) and c in (GUFO.Individual, GUFO.Type))
    dp = disjoint_pairs(g)
    for r in roots:
        kids = sorted((c for c in g.subjects(RDFS.subClassOf, r) if infound(c, k)), key=n)
        dis = [f"{n(a)}/{n(b)}" for i, a in enumerate(kids) for b in kids[i + 1:] if tuple(sorted([a, b])) in dp]
        print(f"    {k}: {n(r)} -> {', '.join(n(c) for c in kids)}")
        print(f"      disjoint: {', '.join(dis) or 'none stated among these'}")

# ---------- B. the same Saffron classes in three foundations
print("\n=== B. Eleven Saffron classes placed by three reviewed hooks (subclass links; 'a' = instance of a gUFO metaclass)")
ROWS = ["Appliance", "Component", "Person", "Party", "Technician", "Customer", "ServiceVisit", "ServiceTicket",
        "Warranty", "ProductModel", "CustomerRelationship"]
HOOK = {k: load(v["hook"]) for k, v in F.items()}
for r in ROWS:
    cells = []
    for k in F:
        h = HOOK[k]; c = SAF[r]
        sup = [n(o) for o in h.objects(c, RDFS.subClassOf) if infound(o, k)]
        typ = [n(o) for o in h.objects(c, RDF.type) if infound(o, k)]
        cells.append(f"{k.split()[0]}: " + (" ".join(["a " + t for t in typ] + ["< " + s for s in sup]) or "local"))
    print(f"  saf:{r:<21} " + " | ".join(cells))
print("  What each hook target brings with it (its named ancestors in the foundation file):")
for k in F:
    for c in sorted({o for o in HOOK[k].objects(None, RDFS.subClassOf) if infound(o, k)}, key=n):
        print(f"    {n(c)}: {', '.join(sorted(n(a) for a in ancestors(FOUND[k], c))) or '(top)'}")

# ---------- C. four reuse states, with a colleague's unreviewed draft
print("\n=== C. Each hook plus a colleague's draft ('a ticket is the repair job', 'technician is a role'),")
print("    under four reuse states; reference sheet + Section 3.2 domain theory + Section 3.1 lab data")
BASE = load(SHEET, DOMAIN, DATA31)
def states(k, used):
    fg = FOUND[k]; vi = next(fg.objects(None, OWL.versionIRI), next(fg.subjects(RDF.type, OWL.Ontology)))
    sig = set(used)
    for u in used: sig |= {a for a in ancestors(fg, u) if infound(a, k)}
    def terms(ts):
        t = Graph()
        for u in ts:
            t.add((u, RDF.type, OWL.Class)); t.add((u, RDFS.isDefinedBy, vi))
            for l in fg.objects(u, RDFS.label):
                if getattr(l, "language", None) in ("en", None): t.add((u, RDFS.label, l))
        return t
    mireot = terms(used)
    prof = terms(sig)
    for s, p, o in fg:
        if s in sig and o in sig and p in (RDFS.subClassOf, OWL.disjointWith): prof.add((s, p, o))
    for a, b in disjoint_pairs(fg):
        if a in sig and b in sig: prof.add((a, OWL.disjointWith, b))
    return [("no foundation axioms", Graph()), ("term-only (MIREOT-style)", mireot),
            ("axiom-preserving profile", prof), ("full import", fg)]
def used_terms(k, *gs):
    return {o for g in gs for o in g.objects() if infound(o, k)}
SUMMARY = {}
for k, v in F.items():
    hook, draft = HOOK[k], load(v["draft"])
    print(f"  {k}:")
    for label, extra in states(k, used_terms(k, hook, draft)):
        c = closure(BASE + hook + draft + extra)
        cl = clashes(c)
        who = sorted({x for x, _ in cl})
        nt = len({x for x in extra.all_nodes() if infound(x, k)})
        print(f"    {label}: +{len(extra)} triples, {nt} {v['pfx']} terms; closure {len(c)}; clashes {len(cl)}"
              + (f" on {len(who)} individuals" if cl else ": the draft's errors are silent"))
        kinds = sorted({w for _, w in cl})
        for w in kinds:
            xs = sorted({x for x, ww in cl if ww == w})
            print(f"      {w}: {', '.join(xs)}")
    ok = []
    for label, extra in states(k, used_terms(k, hook)):
        ok.append(len(clashes(closure(BASE + hook + extra))))
    print(f"    reviewed hook alone (no draft), same four states: clashes {ok}")

# ---------- D. switch the hook off and on
print("\n=== D. Operational and typological questions, hook off and on (no drafts loaded)")
Q = {"OQ1 visits for tickets on FL340-2291": """SELECT DISTINCT ?a WHERE { ?a saf:forTicket ?t . ?t saf:concerns saf:FL340-2291 }""",
     "OQ2 warranty covering FL340-2291": """SELECT DISTINCT ?a WHERE { saf:FL340-2291 saf:coveredBy ?a }""",
     "OQ3 technicians certified for FrostLine340": """SELECT DISTINCT ?a WHERE { ?a a saf:Technician ; saf:certifiedFor saf:FrostLine340 }""",
     "OQ4 tickets concerning FL340-2291": """SELECT DISTINCT ?a WHERE { ?a a saf:ServiceTicket ; saf:concerns saf:FL340-2291 }"""}
def ask(g, q): return sorted(n(r[0]) for r in g.query(q, initNs={"saf": SAF}))
configs = [("hook off", BASE)]
for k in F:
    st = dict(states(k, used_terms(k, HOOK[k])))
    configs += [(f"{k} hook + profile", BASE + HOOK[k] + st["axiom-preserving profile"]),
                (f"{k} hook + full import", BASE + HOOK[k] + FOUND[k])]
answers = {}
for label, g in configs:
    c = closure(g)
    answers[label] = ({q: ask(c, s) for q, s in Q.items()}, c)
first = answers["hook off"][0]
for q in Q: print(f"  {q}: {', '.join(first[q])}")
print(f"  operational answers identical in all {len(configs)} configurations: {all(a[0] == first for a in answers.values())}")
for label, (_, c) in answers.items():
    k = next((kk for kk in F if label.startswith(kk)), None)
    if k is None:
        print(f"  {label}: TQ1 (which Saffron individuals are occurrents/events?) unanswerable: no foundation category in the graph")
        continue
    ev = sorted(n(x) for x in c.subjects(RDF.type, F[k]["event"]) if str(x).startswith(str(SAF)))
    tick = any((x, RDF.type, F[k]["event"]) in c for x in c.subjects(RDF.type, SAF.ServiceTicket))
    gained = {}
    for x in [SAF["visit_301"], SAF["ticket_101"], SAF["tech_meera"], SAF["W-std-2291"]]:
        gained[n(x)] = sorted(n(t) for t in c.objects(x, RDF.type) if infound(t, k))
    print(f"  {label}: TQ1 {len(ev)} individuals ({', '.join(ev)}); TQ2 'is any ticket an event?' {tick}")
    print(f"    {k} types on four individuals: " + "; ".join(f"{x} {len(ts)} ({', '.join(ts) or '-'})" for x, ts in gained.items()))

# ---------- E. the change-ticket gate
print("\n=== E. The change-ticket gate on ten proposed alignments")
LIC = {r["foundation"]: r for r in csv.DictReader(open("licenses.csv"))}
def foundation_of(u):
    return next((k for k in F if infound(u, k)), None)
def gate(row):
    g = load(row["file"]); out = []
    iris = {x for x in g.all_nodes() if isinstance(x, URIRef) and foundation_of(x)}
    founds = sorted({foundation_of(x) for x in iris})
    lits = " ".join(str(o) for o in g.objects() if isinstance(o, Literal))
    if not iris and any(t in lits for t in ("bfo:", "dul:", "gufo:", "BFO_")): out.append("foundation_label_only")
    hooks_imported = [o for o in g.objects(None, OWL.imports) if CATALOG.get(str(o), {}).get("local_file", "").startswith("hooks/")]
    if row["target"] == "core" and (iris or hooks_imported): out.append("hook_cannot_be_turned_off")
    for o in sorted(g.objects(None, OWL.imports)):
        r = CATALOG.get(str(o), {})
        if not r.get("local_file", "").startswith("vendor/"): continue
        res = check_import(o)
        if res != "ok": out.append(res)
        if row["license_line"] != "yes" or row["superclasses_reviewed"] != "yes": out.append("foundation_import_unreviewed")
        k = next(kk for kk, v in F.items() if v["file"] == r["local_file"])
        if LIC[k]["status"] != "verified": out.append("foundation_license_unspecified")
    if any(foundation_of(o) for o in g.objects(None, OWL.equivalentClass)) and row["equivalence_reviewed"] != "yes":
        out.append("foundational_equivalence_unread")
    if iris and not row["question"]: out.append("hook_without_question")
    if len(founds) > 1 and row["combined_test"] != "yes": out.append("foundations_mixed_untested")
    return out or ["ok"]
for row in csv.DictReader(open("reviews.csv")):
    print(f"  {row['proposal']:<4} {row['file']:<34} {', '.join(gate(row))}")
for k in F:
    st = "ok" if LIC[k]["status"] == "verified" else "foundation_license_unspecified"
    print(f"  copying {k} axioms into a Saffron artifact (profile or bundled import): {st}")
