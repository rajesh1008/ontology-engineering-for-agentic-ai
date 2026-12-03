"""Chapter 72, Step 8: map Saffron's ticket export with real R2RML (morph-kgc) and test the mapping.
Saffron is fictional. The ticket export is pack/sources/tickets_export.csv; labs/ch72/new-batch.csv is a small
dirty batch written for this chapter.  morph-kgc pins an older rdflib, so run it in its own environment:
    python -m venv .venv-rml && .venv-rml/bin/pip install morph-kgc pyshacl sqlalchemy
    .venv-rml/bin/python labs/ch72_r2rml.py            (from code/lab-pack)"""
import csv, sqlite3, os, tempfile
import morph_kgc
from rdflib import Graph, Namespace, RDF, Literal
from rdflib.namespace import SKOS, XSD
from pyshacl import validate

SAF = Namespace("https://example.org/saffron#")
core = Graph().parse("pack/saffron-core.ttl"); data = Graph().parse("pack/data.ttl")
loc = lambda x: str(x).split("#")[-1]

def build_db(csvs):
    path = os.path.join(tempfile.mkdtemp(), "tickets.sqlite"); db = sqlite3.connect(path)
    db.execute("CREATE TABLE tickets(ticket TEXT, customer TEXT, serial TEXT, fault TEXT, status TEXT, opened TEXT)")
    for f in csvs:
        db.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?)", [tuple(r.values()) for r in csv.DictReader(open(f))])
    # crosswalks: business key -> IRI local name, taken from the graph that already owns those things
    db.execute("CREATE TABLE appliance_xwalk(serial TEXT PRIMARY KEY, local TEXT)")
    db.executemany("INSERT INTO appliance_xwalk VALUES (?,?)", [(str(s), loc(a)) for a, s in data.subject_objects(SAF.serialNumber)])
    db.execute("CREATE TABLE fault_xwalk(notation TEXT PRIMARY KEY, local TEXT)")
    db.executemany("INSERT INTO fault_xwalk VALUES (?,?)", [(str(n), loc(c)) for c, n in core.subject_objects(SKOS.notation)])
    db.commit(); return path

def run(mapping, csvs, na=""):
    cfg = f"[CONFIGURATION]\nlogging_level: ERROR\n{na}[Tickets]\nmappings: {mapping}\ndb_url: sqlite:///{build_db(csvs)}\n"
    return morph_kgc.materialize(cfg)

PROPS = [SAF.concerns, SAF.raisedBy, SAF.hasFault, SAF.status, SAF.openedOn]
def reference():
    g = Graph()
    for t in data.subjects(RDF.type, SAF.ServiceTicket):
        g.add((t, RDF.type, SAF.ServiceTicket))
        for p in PROPS:
            for o in data.objects(t, p): g.add((t, p, o))
    return g

def report(name, g, ref):
    print(f"== {name}: {len(g)} triples, {len(set(g.subjects(RDF.type, SAF.ServiceTicket)))} tickets")
    missing, extra = ref - g, g - ref
    print(f"   vs Lab 0 Python mapper: {len(ref & g)} agree, {len(missing)} missing, {len(extra)} extra")
    for p in [RDF.type] + PROPS:
        m = sum(1 for _ in missing.triples((None, p, None))); e = sum(1 for _ in extra.triples((None, p, None)))
        ex = sorted(extra.triples((None, p, None)))
        eg = f"e.g. {loc(ex[0][0])} -> {loc(ex[0][2]) if not isinstance(ex[0][2], Literal) else repr(str(ex[0][2]))}" if ex else ""
        if m or e: print(f"     {loc(p):10} missing {m:3}  extra {e:3}   {eg}")
    # dangling identity: object IRIs the rest of the graph has never heard of
    known = set(data.subjects()) | set(core.subjects())
    dang = sorted({loc(o) for p in (SAF.concerns, SAF.raisedBy, SAF.hasFault) for o in g.objects(None, p) if o not in known})
    print(f"   objects unknown to the graph: {len(dang)} {dang[:4]}")

def shacl(name, g):
    shapes = Graph().parse("pack/shapes.ttl") + Graph().parse("labs/ch72/ticket-extra-shapes.ttl")
    ok, rg, _ = validate(g + _appliances(), shacl_graph=shapes, ont_graph=core, inference="rdfs")
    msgs = sorted({(loc(f), str(m)) for r in rg.subjects(RDF.type, Namespace("http://www.w3.org/ns/shacl#").ValidationResult)
                   for f in rg.objects(r, Namespace("http://www.w3.org/ns/shacl#").focusNode)
                   for m in rg.objects(r, Namespace("http://www.w3.org/ns/shacl#").resultMessage)})
    print(f"== SHACL on {name}: {'conforms' if ok else str(len(msgs)) + ' violations'}")
    for f, m in msgs: print(f"   {f}: {m}")

def _appliances():   # the rest of the graph (customers, appliances, warranties...) without Lab 0's tickets
    tickets = set(data.subjects(RDF.type, SAF.ServiceTicket)); g = Graph()
    for t in data:
        if t[0] not in tickets: g.add(t)
    return g

ref = reference()
v1 = run("labs/ch72/tickets-v1.r2rml.ttl", ["pack/sources/tickets_export.csv"]); report("v1 (column templates)", v1, ref)
v2 = run("labs/ch72/tickets-v2.r2rml.ttl", ["pack/sources/tickets_export.csv"]); report("v2 (crosswalk view)", v2, ref)
shacl("v2, export", v2)
missing_tickets = sorted({loc(t) for t in (ref - v2).subjects(RDF.type, SAF.ServiceTicket)})
print(f"   tickets only in Lab 0's graph (not in the export): {missing_tickets}")
BATCH = ["pack/sources/tickets_export.csv", "labs/ch72/new-batch.csv"]
for label, na in [("default settings", ""), ("na_values: ,nan,None", "na_values: ,nan,None\n")]:
    v2b = run("labs/ch72/tickets-v2.r2rml.ttl", BATCH, na)
    new = Graph()
    for t in v2b.subjects(RDF.type, SAF.ServiceTicket):
        if loc(t) in ("ticket_144", "ticket_145", "ticket_146"):
            for tr in v2b.triples((t, None, None)): new.add(tr)
    print(f"== v2 on export + new batch, morph-kgc {label}; the new tickets:")
    print("\n".join("   " + l for l in sorted(new.serialize(format="nt").strip().replace("https://example.org/saffron#", "saf:")
          .replace("<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>", "a").replace("^^<http://www.w3.org/2001/XMLSchema#date>", "^^xsd:date").splitlines())))
    report(f"v2 + batch ({label})", v2b, ref)
    shacl(f"v2 + batch ({label})", v2b)
