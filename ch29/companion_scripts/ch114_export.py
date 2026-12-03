"""Chapter 114 lab: an export test you can ask any vendor to pass.
Exports the Saffron graph four ways, re-imports each as a 'second tool' would, and reruns the
eight competency questions in pack/cqs.yaml (frozen answers from cqs.lock.yaml). Saffron is fictional. Run from code/lab-pack:
    python labs/ch114_export.py
"""
import csv, io, yaml
from collections import defaultdict
from pathlib import Path
from rdflib import Graph, Literal, URIRef, BNode, RDF, RDFS, Namespace, XSD
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[1]
G = Graph()
for f in ("saffron-core.ttl", "data.ttl", "bulletins.ttl"): G.parse(ROOT / "pack" / f)
REG = yaml.safe_load(open(ROOT / "pack/cqs.yaml")); LOCK = yaml.safe_load(open(ROOT / "pack/cqs.lock.yaml"))
for cq in REG["cqs"]:
    if cq["expect"] is None: cq["expect"] = LOCK[cq["id"]]          # frozen answers for data-dependent CQs
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")

def cq_pass(g):
    ok = []
    for cq in REG["cqs"]:
        try: got = sorted(str(r[0]) for r in g.query(REG["prefix"] + cq["sparql"]))
        except Exception: got = None
        ok.append(got == sorted(map(str, cq["expect"])))
    return ok

def report(name, g2, note=""):
    ok = cq_pass(g2)
    print(f"  {name:<34} triples {len(g2):>5}   CQs {sum(ok)}/8   failing {[c['id'] for c, o in zip(REG['cqs'], ok) if not o]} {note}")

print(f"Source graph: {len(G)} triples; CQs on the source: {sum(cq_pass(G))}/8\n")
print("1. Re-imported by a second tool")
# A. JSON-LD round trip
j = G.serialize(format="json-ld"); A = Graph().parse(data=j, format="json-ld")
report("A. RDF -> JSON-LD -> RDF", A, f"(isomorphic: {isomorphic(G, A)})")

# B. a typical node/edge CSV export: scalar string properties, IRI-valued edges, no blank nodes
def pg_export(g, typed=False):
    nodes, edges = defaultdict(dict), []
    labels = defaultdict(set); lost = defaultdict(int)
    for s, p, o in sorted(g):                      # sorted: the collapse must be reproducible
        if isinstance(s, BNode) or isinstance(o, BNode): lost["blank-node triples (an OWL axiom and its list)"] += 1; continue
        if p == RDF.type: labels[s].add(o); continue
        if isinstance(o, Literal):
            key = p
            if typed and o.datatype: key = (p, o.datatype)
            if typed and o.language: key = (p, "@" + o.language)
            if not typed and (o.datatype or o.language): lost["datatype or language tag dropped"] += 1
            if key in nodes[s]:
                lost["multi-valued property collapsed to one value"] += 1
                if typed: print(f"       collapsed: {g.namespace_manager.normalizeUri(s)} {g.namespace_manager.normalizeUri(p)} kept {str(o)!r}, dropped {nodes[s][key]!r}")
            nodes[s][key] = str(o)
        else: edges.append((s, p, o))
    n_io, e_io = io.StringIO(), io.StringIO()
    w = csv.writer(n_io)
    for s in sorted(set(nodes) | set(labels)):
        w.writerow([s, ";".join(sorted(labels[s]))] + [f"{k[0]}|{k[1]}={v}" if isinstance(k, tuple) else f"{k}={v}" for k, v in nodes[s].items()])
    csv.writer(e_io).writerows(edges)
    return n_io.getvalue(), e_io.getvalue(), lost

def pg_import(n_csv, e_csv):
    g = Graph()
    for row in csv.reader(io.StringIO(n_csv)):
        s = URIRef(row[0])
        for t in filter(None, row[1].split(";")): g.add((s, RDF.type, URIRef(t)))
        for kv in row[2:]:
            k, v = kv.split("=", 1)
            if "|" in k:
                p, dt = k.split("|")
                g.add((s, URIRef(p), Literal(v, lang=dt[1:]) if dt.startswith("@") else Literal(v, datatype=URIRef(dt))))
            else: g.add((s, URIRef(k), Literal(v)))
    for s, p, o in csv.reader(io.StringIO(e_csv)): g.add((URIRef(s), URIRef(p), URIRef(o)))
    return g

n, e, lost = pg_export(G)
B = pg_import(n, e)
report("B. node/edge CSV, string properties", B)
for k, v in sorted(lost.items()): print(f"       lost: {v:>4} {k}")

n2, e2, lost2 = pg_export(G, typed=True)
C = pg_import(n2, e2)
report("C. node/edge CSV, typed + lang columns", C)
for k, v in sorted(lost2.items()): print(f"       lost: {v:>4} {k}")

# D. a 'glossary' export: label and definition per class, nothing else
D = Graph()
for c in G.subjects(RDF.type, URIRef("http://www.w3.org/2002/07/owl#Class")):
    for p in (RDFS.label, SKOS.definition, RDFS.comment):
        for o in G.objects(c, p): D.add((c, p, o))
report("D. glossary (labels, definitions)", D)

print("\n2. What the typed CSV still cannot carry")
tbox_bn = sum(1 for s, p, o in G if (isinstance(s, BNode) or isinstance(o, BNode)))
print(f"  blank-node triples in the source: {tbox_bn} (the owl:AllDisjointClasses axiom and its member list in saffron-core.ttl)")
missing = set(G) - set(C)
by_p = defaultdict(int)
for s, p, o in missing: by_p[G.namespace_manager.normalizeUri(p)] += 1
print("  triples in the source but not after C, by predicate:", dict(sorted(by_p.items(), key=lambda x: (-x[1], x[0]))[:6]))
