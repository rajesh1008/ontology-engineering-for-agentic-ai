"""Chapter 64 worked example: NeOn Scenario 2 on Saffron's fault-code spreadsheet, using the three activities of
ontological re-engineering (reverse engineering, restructuring = analysis + synthesis with change control,
forward engineering), after Gomez-Perez, Fernandez-Lopez and Corcho (2004, section 3.4).
Run from code/lab-pack:  python labs/ch64_reengineer.py"""
import csv, collections, re
from rdflib import Graph, Namespace, Literal, RDF
from rdflib.namespace import SKOS, DCTERMS

rows = list(csv.DictReader(open("labs/ch64/fault-codes.csv")))
print(f"Source: labs/ch64/fault-codes.csv, {len(rows)} rows, columns {list(rows[0])}\n")

print("1. REVERSE ENGINEERING: recover the conceptual model the sheet implies")
for col in ("product_line", "severity"):
    print(f"  {col:<12} values: {dict(collections.Counter(r[col] for r in rows))}")
prefix = collections.defaultdict(set)
for r in rows: prefix[r["code"][0]].add(r["product_line"])
print("  code prefix -> product lines:", {k: sorted(v) for k, v in sorted(prefix.items())})
print("  implied model: FaultCode --belongsTo--> ProductLine; FaultCode --hasSeverity--> Severity; hierarchy only in the prefix letter")

print("\n2a. RESTRUCTURING, analysis: what is wrong with that model")
findings = []
by_code = collections.defaultdict(list)
for r in rows: by_code[r["code"]].append(r)
for c, rs in by_code.items():
    if len(rs) > 1: findings.append(("F1", f"code {c} means different things on {', '.join(x['product_line'] for x in rs)}"))
for k, v in prefix.items():
    if len(v) > 1: findings.append(("F2", f"prefix '{k}' is not a product line: used by {sorted(v)}"))
for r in rows:
    if r["severity"] not in ("High", "Medium", "Low"):
        findings.append(("F3", f"{r['code']}: severity '{r['severity'] or '(empty)'}' is not a severity level"))
    if re.search(r"\bP-[A-Z]{2}-\d+", r["description"]):
        findings.append(("F4", f"{r['code']}: row describes a part, not a fault ('{r['description']}')"))
    if "duplicate" in r["notes"].lower():
        findings.append(("F5", f"{r['code']}: flagged as possible duplicate in notes ('{r['notes']}')"))
for f in findings: print(f"  {f[0]}  {f[1]}")

print("\n2b. RESTRUCTURING, synthesis: decisions, recorded as change-control entries")
changes = [
 ("CC-01", "F1/F2", "Codes are only unique within a product line", "Mint IRIs per line (fault/FrostLine/E07); skos:notation keeps the printed code", "Saffron service ontology team"),
 ("CC-02", "F2", "No intermediate level between all faults and individual codes", "Add one top concept per product line, linked by skos:broader", "Saffron service ontology team"),
 ("CC-03", "F3", "'Call back within 24h' is a service action, not a severity", "Set G02 severity Medium (agreed with Pune supervisors); move the action to scopeNote", "Pune service supervisors"),
 ("CC-04", "F4", "A02 is a part listed as a fault", "Drop from the scheme; part already exists as saf:P_DH520", "Saffron service ontology team"),
 ("CC-05", "F5", "R05 duplicates R01", "Keep R05 as a deprecated concept with skos:altLabel on R01 and dcterms:isReplacedBy R01", "Nashik depot lead"),
]
for c in changes: print(f"  {c[0]} [{c[1]}] problem: {c[2]}\n         change: {c[3]}\n         approved by: {c[4]}")

print("\n3. FORWARD ENGINEERING: implement the restructured model in SKOS")
SAF = Namespace("https://saffron.example/fault/")
g = Graph(); g.bind("skos", SKOS); g.bind("dcterms", DCTERMS); g.bind("fault", SAF)
scheme = SAF["scheme"]; g.add((scheme, RDF.type, SKOS.ConceptScheme)); g.add((scheme, SKOS.prefLabel, Literal("Saffron fault codes", lang="en")))
sev_fix = {"G02": "Medium"}
for line in sorted({r["product_line"] for r in rows}):
    top = SAF[line]; g.add((top, RDF.type, SKOS.Concept)); g.add((top, SKOS.prefLabel, Literal(f"{line} faults", lang="en")))
    g.add((top, SKOS.topConceptOf, scheme)); g.add((top, SKOS.inScheme, scheme))
for r in rows:
    if r["code"] == "A02": continue
    c = SAF[f"{r['product_line']}/{r['code']}"]
    g.add((c, RDF.type, SKOS.Concept)); g.add((c, SKOS.inScheme, scheme)); g.add((c, SKOS.broader, SAF[r["product_line"]]))
    g.add((c, SKOS.notation, Literal(r["code"]))); g.add((c, SKOS.prefLabel, Literal(r["description"], lang="en")))
    g.add((c, SAF.severity, Literal(sev_fix.get(r["code"], r["severity"]))))
    if r["code"] == "G02": g.add((c, SKOS.scopeNote, Literal("Service action: call back within 24 h", lang="en")))
    if r["code"] == "R05":
        g.add((c, DCTERMS.isReplacedBy, SAF["FrostLine/R01"])); g.add((c, SAF.deprecated, Literal(True)))
        g.add((SAF["FrostLine/R01"], SKOS.altLabel, Literal(r["description"], lang="en")))
g.serialize("labs/ch64/fault-codes.skos.ttl", format="turtle")
P = "PREFIX skos: <http://www.w3.org/2004/02/skos/core#>\nPREFIX fault: <https://saffron.example/fault/>\n"
n = lambda q: list(g.query(P + q))
print(f"  wrote labs/ch64/fault-codes.skos.ttl: {len(g)} triples, {len(n('SELECT ?c WHERE {?c a skos:Concept}'))} concepts")
print("  check: concepts without a broader or top-concept link:", len(n("SELECT ?c WHERE {?c a skos:Concept FILTER NOT EXISTS {?c skos:broader ?b} FILTER NOT EXISTS {?c skos:topConceptOf ?s}}")))
print("  check: notation used twice under the same parent:", len(n("SELECT ?p ?n WHERE {?a skos:broader ?p; skos:notation ?n. ?b skos:broader ?p; skos:notation ?n FILTER(?a!=?b)}")))
print("  check: severity values outside High/Medium/Low:", len(n("SELECT ?c WHERE {?c fault:severity ?s FILTER(?s NOT IN ('High','Medium','Low'))}")))
print("  what does code E07 mean? ->", [(str(r.p).split('/')[-1], str(r.l)) for r in n("SELECT ?p ?l WHERE {?c skos:notation 'E07'; skos:prefLabel ?l; skos:broader ?p} ORDER BY ?p")])
print("  agent lookup 'FrostLine E07' ->", [str(r.l) for r in n("SELECT ?l WHERE {?c skos:notation 'E07'; skos:broader fault:FrostLine; skos:prefLabel ?l}")])
