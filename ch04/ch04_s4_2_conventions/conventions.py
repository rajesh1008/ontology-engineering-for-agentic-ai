"""Section 4.2 lab: naming, prefix, datatype, calendar, graph-layout and durable-reference conventions for Saffron's RDF,
each enforced by a check and measured on Saffron's own files (fictional Saffron data; no language model; no network at run time).
A  mints names: a naming policy as code, run over the reference sheet and a batch of candidate IRIs;
B  a prefix registry as a contract, checked against Turtle and SPARQL that bind prefixes wrongly;
C  readable Turtle: three layouts of one stanza are one graph; an unreadable layout is flagged;
D  datatypes: integer vs decimal, strings, booleans, and what OWL 2's datatype map lists (read from the saved spec);
E  calendar days and instants: five literals, three comparisons, then a warranty boundary under three mapper policies;
F  Unicode and encoding: NFC, lookalike letters, a byte-order mark, a UTF-16 copy;
G  graph layout: a five-graph dataset, a write gate, union versus named reads, and a VoID/SD description checked against the data;
H  durable references: blank nodes across parses, skolemization, a natural-key IRI, a relative IRI under two bases;
I  changing a name: deprecation, replacement chains, a loop, and a migration that rewrites a graph."""
import hashlib, io, logging, re, unicodedata, json
from datetime import datetime, timedelta, timezone, date
from rdflib import Graph, Dataset, ConjunctiveGraph, Namespace, URIRef, Literal, BNode, RDF, RDFS, OWL, XSD
from rdflib.compare import isomorphic

logging.disable(logging.CRITICAL)
SAF = Namespace("https://example.org/saffron#")
SHEET = "../ch02_s2_4_reference_sheet/reference_sheet.ttl"
SPEC = "fetched/"
DCT = Namespace("http://purl.org/dc/terms/")
VOID = Namespace("http://rdfs.org/ns/void#")
SD = Namespace("http://www.w3.org/ns/sparql-service-description#")
PROV = Namespace("http://www.w3.org/ns/prov#")
IST = timezone(timedelta(hours=5, minutes=30))
def c(t):
    """Compact form for printing only; identity is always the full term."""
    if isinstance(t, BNode): return "_:b"
    if isinstance(t, Literal):
        r = '"%s"' % t
        if t.language: return r + "@" + t.language
        return r + ("^^" + str(t.datatype).replace(str(XSD), "xsd:") if t.datatype else "")
    return str(t).replace(str(SAF), "saf:")
import warnings
def head(t): print("\n" + t + "\n" + "-" * len(t))
def load(f, fmt="turtle"):
    g = Graph(); g.parse(f, format=fmt); return g
def ttl(s, base=None):
    g = Graph(); g.parse(data=s, format="turtle", publicID=base); return g
def q(g, s, **kw): return list(g.query(s, **kw))
def spec_text(f):
    s = open(SPEC + f, encoding="utf8", errors="replace").read()
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    import html
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))

# ---------------------------------------------------------------- A
head("A. Minting names: a naming policy as code")
POLICY = {
    "namespace": "https://example.org/saffron#",
    "individual_patterns": {                                   # local name -> kind; every pattern is documented in the style card
        "customer":   r"cust_[a-z]+_[a-z]",
        "technician": r"tech_[a-z]+",
        "appliance":  r"[A-Z]{2}[0-9]+-[0-9]{4}",               # the printed serial, never reused
        "warranty":   r"W-std-[0-9]{4}|W-[0-9a-f]{10}",   # issued numbers, or a key-hash for later plans
        "ticket":     r"ticket_[0-9]{3}",
        "visit":      r"visit_[0-9]{3}",
    },
    "class_pattern": r"[A-Z][A-Za-z0-9]+",
    "predicate_pattern": r"[a-z][A-Za-z0-9]+",
}
def check_name(iri, policy=POLICY):
    """Return the list of policy violations for one IRI string (empty list: admitted)."""
    out = []
    if not iri.startswith("https://"): out.append("scheme_not_https")
    if re.search(r"/(v[0-9]+|dept|team|service)/", iri): out.append("version_or_org_in_path")
    if not iri.startswith(policy["namespace"]): out.append("outside_namespace"); return out
    local = iri[len(policy["namespace"]):]
    if local != unicodedata.normalize("NFC", local) or not local.isascii(): out.append("not_ascii_nfc")
    if re.search(r"[A-Z]", local) and re.fullmatch(policy["class_pattern"], local): return out  # a class name
    if re.fullmatch(policy["predicate_pattern"], local): return out                               # a predicate name
    if any(re.fullmatch(p, local) for p in policy["individual_patterns"].values()): return out
    out.append("no_pattern_matches"); return out
sheet = load(SHEET)
names = sorted({str(t) for tr in sheet for t in tr if isinstance(t, URIRef) and str(t).startswith(str(SAF))})
bad = {n: check_name(n) for n in names if check_name(n)}
print(f"reference sheet: {len(names)} distinct IRIs in the saf: namespace; admitted {len(names) - len(bad)}; flagged {len(bad)}")
for n, v in bad.items(): print("  flagged:", n.replace(str(SAF), "saf:"), v)
kinds = {}
for n in names:
    local = n[len(str(SAF)):]
    k = next((k for k, p in POLICY["individual_patterns"].items() if re.fullmatch(p, local)), None)
    if k: kinds[k] = kinds.get(k, 0) + 1
print("individual IRIs by pattern:", ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
batch = ["https://example.org/saffron#cust_anita_k",
         "https://example.org/saffron#Anita-Kulkarni",
         "http://example.org/saffron#cust_anita_k",
         "https://example.org/saffron/dept/field/v3/Customer",
         "https://example.org/saffron#W-std-2291",
         "https://example.org/saffron#Caf\u00e9",
         "https://example.org/saffron#cust_\u0430nita_k",       # Cyrillic a
         "https://example.org/other#cust_anita_k"]
print("candidate batch:")
for n in batch:
    v = check_name(n); print(f"  {'admit ' if not v else 'refuse'} {n.encode('ascii', 'backslashreplace').decode()}  {', '.join(v)}")

# ---------------------------------------------------------------- B
head("B. Prefixes as a contract: a registry the files are checked against")
REGISTRY = {  # prefix -> (namespace, status); in a real project this file ships with the ontology release
    "saf":     ("https://example.org/saffron#", "active"),
    "ref":     ("https://example.org/saffron-ref#", "active"),
    "rdf":     ("http://www.w3.org/1999/02/22-rdf-syntax-ns#", "active"),
    "rdfs":    ("http://www.w3.org/2000/01/rdf-schema#", "active"),
    "owl":     ("http://www.w3.org/2002/07/owl#", "active"),
    "xsd":     ("http://www.w3.org/2001/XMLSchema#", "active"),
    "dcterms": ("http://purl.org/dc/terms/", "active"),
    "skos":    ("http://www.w3.org/2004/02/skos/core#", "active"),
    "prov":    ("http://www.w3.org/ns/prov#", "active"),
    "sh":      ("http://www.w3.org/ns/shacl#", "active"),
    "void":    ("http://rdfs.org/ns/void#", "active"),
    "saf0":    ("https://example.org/saffron/0.3/", "retired"),   # read-only compatibility list
}
def check_prefixes(decls, write=True):
    """decls: list of (prefix, namespace) from @prefix or PREFIX lines. Returns violations."""
    out = []
    by_ns = {ns: p for p, (ns, st) in REGISTRY.items()}
    for p, ns in decls:
        if p not in REGISTRY and ns in by_ns: out.append(f"{p}: alias of registered {by_ns[ns]}:")
        elif p not in REGISTRY: out.append(f"{p}: not registered")
        elif REGISTRY[p][0] != ns: out.append(f"{p}: bound to {ns}, registry says {REGISTRY[p][0]}")
        elif REGISTRY[p][1] == "retired" and write: out.append(f"{p}: retired namespace, read-only")
    return out
def declared(text):
    return [(m.group(1), m.group(2)) for m in re.finditer(r"(?im)^\s*(?:@prefix|PREFIX)\s+([A-Za-z0-9_]*):\s*<([^>]*)>", text)]
files = {
 "good.ttl": "@prefix saf: <https://example.org/saffron#> .\n@prefix dcterms: <http://purl.org/dc/terms/> .\nsaf:W-std-2291 dcterms:modified \"2026-12-02\"^^<http://www.w3.org/2001/XMLSchema#date> .\n",
 "wrong_expansion.ttl": "@prefix saf: <http://example.org/saffron#> .\nsaf:W-std-2291 saf:validUntil \"2027-03-09\" .\n",
 "dc_for_dcterms.ttl": "@prefix dc: <http://purl.org/dc/elements/1.1/> .\n@prefix dcterms: <http://purl.org/dc/terms/> .\ndc:modified a dcterms:Standard .\n",
 "two_aliases.ttl": "@prefix saf: <https://example.org/saffron#> .\n@prefix saffron: <https://example.org/saffron#> .\nsaf:a saffron:b saf:c .\n",
 "retired_write.ttl": "@prefix saf0: <https://example.org/saffron/0.3/> .\nsaf0:Customer a saf0:Class .\n",
}
for f, t in files.items():
    ok = check_prefixes(declared(t)); print(f"{f:20s} {'admit' if not ok else 'refuse'}  {'; '.join(ok)}")
print("a retired prefix is allowed for a read:", check_prefixes(declared(files["retired_write.ttl"]), write=False) == [])
for lbl, ns in [("registered", "https://example.org/saffron#"), ("wrong https/http", "http://example.org/saffron#")]:
    g = ttl("@prefix saf: <https://example.org/saffron#> .\nsaf:cust_anita_k saf:owns saf:FL340-2291 .\n")
    n = len(q(g, "PREFIX saf: <%s>\nSELECT * WHERE { saf:cust_anita_k saf:owns ?x }" % ns))
    print(f"SPARQL PREFIX saf: <{ns}> -> {n} row(s)")
print("dc:created and dcterms:created are the same predicate:", URIRef("http://purl.org/dc/elements/1.1/created") == DCT.created)

# ---------------------------------------------------------------- C
head("C. Readable Turtle: layout is for people, the graph is for machines")
LAYOUTS = {
 "stanza": """@prefix saf: <https://example.org/saffron#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:W-std-2291 a saf:StandardWarranty ;
    saf:validFrom "2025-03-10"^^xsd:date ;
    saf:validUntil "2027-03-09"^^xsd:date .
""",
 "one-line": """@prefix xsd: <http://www.w3.org/2001/XMLSchema#> . @prefix saf: <https://example.org/saffron#> .
saf:W-std-2291 a saf:StandardWarranty ; saf:validUntil "2027-03-09"^^xsd:date ; saf:validFrom "2025-03-10"^^xsd:date .""",
 "repeated subject": """@prefix saf: <https://example.org/saffron#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:W-std-2291 saf:validUntil "2027-03-09"^^xsd:date .
saf:W-std-2291 saf:validFrom "2025-03-10"^^xsd:date .
saf:W-std-2291 a saf:StandardWarranty .
""",
 "full IRIs": """<https://example.org/saffron#W-std-2291> a <https://example.org/saffron#StandardWarranty> ;
  <https://example.org/saffron#validFrom> "2025-03-10"^^<http://www.w3.org/2001/XMLSchema#date> ;
  <https://example.org/saffron#validUntil> "2027-03-09"^^<http://www.w3.org/2001/XMLSchema#date> .
""",
}
base = ttl(LAYOUTS["stanza"])
for name, t in LAYOUTS.items():
    g = ttl(t); print(f"{name:17s} {len(t.splitlines())} line(s), {len(t):3d} bytes, {len(g)} triples, isomorphic to the stanza: {isomorphic(g, base)}")
def readability_lint(text):
    out = []
    subjects = re.findall(r"(?m)^(\S+:\S+|<[^>]+>)\s", text)
    for s_ in sorted({x for x in subjects if subjects.count(x) > 1}): out.append(f"subject {s_} repeated: merge into one stanza")
    if any(l.count(";") >= 2 for l in text.splitlines()): out.append("several predicates on one line")
    return out
for name, t in LAYOUTS.items():
    r = readability_lint(t); print(f"  lint {name:17s} {'ok' if not r else '; '.join(r)}")
out = base.serialize(format="turtle").strip().splitlines()
print("rdflib's own Turtle for the stanza (sorted, prefixes it chose):"); [print("  " + l) for l in out]

# ---------------------------------------------------------------- D
head("D. Datatypes: what the literal says about its value")
owl = spec_text("owl2syntax.body")
a = [m.start() for m in re.finditer(r"4 Datatype Maps", owl)][-1]                       # the heading, after the table of contents
b = owl.index("5 Entities, Literals, and Anonymous Individuals", a)
omap = set(re.findall(r"\bxsd:[A-Za-z0-9]+", owl[a:b]))
print("OWL 2 Section 4 'Datatype Maps' of the saved specification names %d xsd datatypes and facets" % len(omap))
for t in ["xsd:string", "xsd:boolean", "xsd:integer", "xsd:decimal", "xsd:dateTime", "xsd:dateTimeStamp", "xsd:date"]:
    print(f"  {t:18s} {'named' if t in omap else 'NOT named'}")
D = ttl("""@prefix saf: <https://example.org/saffron#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:r1 saf:radiusKm "12"^^xsd:integer . saf:r2 saf:radiusKm "12.0"^^xsd:decimal . saf:r3 saf:radiusKm "12" .
saf:r4 saf:radiusKm "1.2E1"^^xsd:double . saf:r5 saf:radiusKm 12 . saf:r6 saf:radiusKm 12.0 .
""")
vals = {str(s).split("#")[1]: o for s, o in D.subject_objects(SAF.radiusKm)}
print("  as stored by the parser   python value  (?o = 12)  same term as r1")
for k in sorted(vals):
    o = vals[k]; eq = q(D, "PREFIX saf: <https://example.org/saffron#> SELECT (?o = 12 AS ?e) (sameTerm(?o, 12) AS ?s) WHERE { saf:%s saf:radiusKm ?o }" % k)[0]
    st = o == vals["r1"] and o.datatype == vals["r1"].datatype
    print(f"  {k}  {c(o):22s} {str(o.value) if o.value is not None else 'None':8s} {str(eq[0]):6s} {st}")
with warnings.catch_warnings(record=True) as W:
    warnings.simplefilter("always")
    B = ttl("""@prefix saf: <https://example.org/saffron#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:b1 saf:active "true"^^xsd:boolean . saf:b2 saf:active "1"^^xsd:boolean . saf:b3 saf:active "True"^^xsd:boolean .
saf:b4 saf:active "yes"^^xsd:boolean . saf:b5 saf:active "false" . saf:b6 saf:active true .
""")
print("parser warnings while loading the boolean file:", [str(w.message) for w in W])
print("boolean literals as stored by the parser (b1 true, b2 \"1\", b3 \"True\", b4 \"yes\", b5 untyped \"false\", b6 bare true):")
for k in ["b1", "b2", "b3", "b4", "b5", "b6"]:
    o = next(B.objects(SAF[k], SAF.active))
    t = len(q(B, "PREFIX saf: <https://example.org/saffron#> SELECT * WHERE { saf:%s saf:active ?v FILTER(?v) }" % k))
    f = len(q(B, "PREFIX saf: <https://example.org/saffron#> SELECT * WHERE { saf:%s saf:active ?v FILTER(!?v) }" % k))
    print(f"  {k} {c(o):24s} value {str(o.value):6s} FILTER(?v) rows {t}  FILTER(!?v) rows {f}")
M = {"True": True, "true": True, "yes": True, "1": True, "false": False, "False": False, "no": False, "0": False}
def to_bool(raw):
    return Literal(M[raw.strip()], datatype=XSD.boolean) if raw.strip() in M else None
print("boundary mapper:", {r: (c(to_bool(r)) if to_bool(r) is not None else "refused") for r in ["True", "yes", "1", "maybe"]})

# ---------------------------------------------------------------- E
head("E. Calendar days and instants")
xsd = spec_text("xsd11dt.body")
print("XSD 1.1 says dateTimeStamp is dateTime with a required time zone offset:",
      "required to have explicit time zone offsets" in xsd)
print("XSD 1.1 says equal values with different offsets are not identical:", "equal values with different" in xsd and "are not identical" in xsd)
def is_dts(lex): return bool(re.fullmatch(r".*(Z|[+-][0-9]{2}:[0-9]{2})", lex))
print("lexical forms accepted as xsd:dateTimeStamp:", {x: is_dts(x) for x in ["2026-05-21T00:00:00", "2026-05-21T00:00:00Z", "2026-05-21T00:00:00+05:30"]})
DTS = ttl("""@prefix saf: <https://example.org/saffron#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:s1 saf:t "2026-05-21T00:00:00+05:30"^^xsd:dateTimeStamp . saf:s2 saf:t "2026-05-20T18:30:00Z"^^xsd:dateTimeStamp .
saf:s3 saf:t "2026-05-21T00:00:00+05:30"^^xsd:dateTime . saf:s4 saf:t "2026-05-21T00:00:00"^^xsd:dateTimeStamp .
""")
vv = {str(s_).split("#")[1]: o for s_, o in DTS.subject_objects(SAF.t)}
r = q(DTS, """PREFIX saf: <https://example.org/saffron#> SELECT ?a ?b WHERE { saf:s1 saf:t ?x . saf:s2 saf:t ?y . saf:s3 saf:t ?z BIND((?x = ?y) AS ?a) BIND((?x = ?z) AS ?b) }""")[0]
print(f"rdflib 7.6.0 and xsd:dateTimeStamp: python value of s1 {vv['s1'].value}, of the dateTime twin s3 {vv['s3'].value is not None}; "
      f"unzoned lexical form accepted without complaint: {vv['s4'].value is None and str(vv['s4']) == '2026-05-21T00:00:00'}; "
      f"two stamps of one instant (=): {r[0]}; stamp vs the same dateTime (=): {r[1]}")
W5 = ttl("""@prefix saf: <https://example.org/saffron#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:w1 saf:validFrom "2026-05-21"^^xsd:date .
saf:w2 saf:validFrom "2026-05-21T00:00:00"^^xsd:dateTime .
saf:w3 saf:validFrom "2026-05-21T00:00:00Z"^^xsd:dateTime .
saf:w4 saf:validFrom "2026-05-21T00:00:00+05:30"^^xsd:dateTime .
saf:w5 saf:validFrom "2026-05-20T18:30:00Z"^^xsd:dateTime .
""")
probes = ['"2026-05-21"^^xsd:date', '"2026-05-21T00:00:00"^^xsd:dateTime', '"2026-05-21T00:00:00Z"^^xsd:dateTime',
          '"2026-05-21T00:00:00+05:30"^^xsd:dateTime', '"2026-05-20T18:30:00Z"^^xsd:dateTime']
print("FILTER(?v = probe): which of w1..w5 match each probe literal")
for p in probes:
    m = sorted(str(r[0]).split("#")[1] for r in q(W5, "PREFIX saf: <https://example.org/saffron#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> SELECT ?s WHERE { ?s saf:validFrom ?v FILTER(?v = %s) }" % p))
    print(f"  {p:45s} -> {', '.join(m)}")
r = q(W5, """PREFIX saf: <https://example.org/saffron#>
SELECT ?eq ?st WHERE { saf:w4 saf:validFrom ?a . saf:w5 saf:validFrom ?b . BIND((?a = ?b) AS ?eq) BIND(sameTerm(?a, ?b) AS ?st) }""")[0]
print(f"w4 vs w5: (?a = ?b) {r[0]}, sameTerm {r[1]}")
r = q(W5, """PREFIX saf: <https://example.org/saffron#>
SELECT ?x ?y ?z WHERE { saf:w2 saf:validFrom ?a . saf:w3 saf:validFrom ?b . saf:w1 saf:validFrom ?d
  BIND((?a = ?b) AS ?x) BIND((?a < ?b) AS ?y) BIND((?d = ?b) AS ?z) }""")[0]
print(f"unzoned w2 vs zoned w3: (=) {r[0]}, (<) {r[1]};  date w1 vs dateTime w3: (=) {r[2]}")
print("XPath F&O 3.1 says an operand without a time zone gets the implicit timezone of the dynamic context:",
      "substituting the implicit timezone from the dynamic evaluation context" in spec_text("fo31.body"))
import rdflib
def lexical(z, norm):
    rdflib.NORMALIZE_LITERALS = norm
    try: return Literal(z, datatype=XSD.dateTime)
    finally: rdflib.NORMALIZE_LITERALS = True
for norm in (True, False):
    zl, pl = lexical("2026-05-21T00:00:00Z", norm), lexical("2026-05-21T00:00:00+00:00", norm)
    print(f"loader normalizes lexical forms = {norm}: 'Z' form kept as {str(zl)!r}; '+00:00' form kept as {str(pl)!r}; "
          f"same term {zl == pl and str(zl) == str(pl)}; value equal {zl.toPython() == pl.toPython()}")
r = q(W5, """PREFIX saf: <https://example.org/saffron#>
SELECT ?s ?y ?d WHERE { saf:w5 saf:validFrom ?v . BIND(saf:w5 AS ?s) BIND(DAY(?v) AS ?d) BIND(STR(?v) AS ?y) }""")[0]
print(f"DAY(w5's literal) = {r[2]} and STR = {r[1]}: DAY reads the components as written; it does not convert to India's day")
# an instant belongs to a calendar day only in a named zone
def day_in(zone, inst): return inst.astimezone(zone).date()
inst = datetime(2027, 3, 9, 20, 0, tzinfo=timezone.utc)
print(f"the instant 2027-03-09T20:00:00Z falls on {day_in(timezone.utc, inst)} in UTC and on {day_in(IST, inst)} in Asia/Calcutta (+05:30)")
# the same calendar date written by two mappers
def midnight(d, zone): return datetime(d.year, d.month, d.day, tzinfo=zone)
d21 = date(2026, 5, 21)
lit_utc = midnight(d21, timezone.utc).isoformat().replace("+00:00", "Z"); lit_ist = midnight(d21, IST).isoformat()
print(f"'midnight on the 21st' written by a UTC runner: {lit_utc}; by a mapper told +05:30: {lit_ist}; hours apart: {(midnight(d21, timezone.utc) - midnight(d21, IST)).total_seconds() / 3600}")
# a warranty written as dates, and three ways a mapper could turn it into instants
FROM = next(sheet.objects(SAF["W-std-2291"], SAF.validFrom)).toPython(); UNTIL = next(sheet.objects(SAF["W-std-2291"], SAF.validUntil)).toPython()
print(f"sheet: saf:W-std-2291 validFrom {FROM} validUntil {UNTIL} (both xsd:date; the last day is covered)")
def p_naive(i):   # treats validUntil as 00:00 UTC on that date: the last day is lost
    return midnight(FROM, timezone.utc) <= i <= midnight(UNTIL, timezone.utc)
def p_utcday(i):  # compares the UTC calendar day of the instant
    return FROM <= i.astimezone(timezone.utc).date() <= UNTIL
def p_india(i):   # Saffron's policy: the calendar day in +05:30, end date inclusive (half-open interval to the next local midnight)
    return midnight(FROM, IST) <= i < midnight(UNTIL + timedelta(days=1), IST)
cases = [("2025-03-09T18:29:59Z", "23:59:59 IST on 9 Mar 2025"), ("2025-03-09T18:30:00Z", "00:00:00 IST on 10 Mar 2025"),
         ("2027-03-09T00:00:00Z", "05:30 IST on the last day"), ("2027-03-09T18:29:59Z", "23:59:59 IST on the last day"),
         ("2027-03-09T18:30:00Z", "00:00:00 IST the day after"), ("2027-03-09T20:00:00Z", "01:30 IST the day after")]
print(f"{'claim instant':22s} {'in India':30s} naive-UTC-midnight  UTC-day  India-day (policy)")
for z, lab in cases:
    i = datetime.fromisoformat(z.replace("Z", "+00:00"))
    print(f"{z:22s} {lab:30s} {str(p_naive(i)):18s} {str(p_utcday(i)):8s} {p_india(i)}")
def p_india_days(i):  # the other formulation: convert the instant to the business zone, then compare calendar days inclusively
    return FROM <= i.astimezone(IST).date() <= UNTIL
start = datetime(2025, 3, 8, tzinfo=timezone.utc); sweep = [start + timedelta(minutes=30 * k) for k in range(0, 48 * 3)]
sweep += [datetime(2027, 3, 8, tzinfo=timezone.utc) + timedelta(minutes=30 * k) for k in range(0, 48 * 3)]
print(f"half-open instants and 'convert, then compare days' agree on {sum(p_india(i) == p_india_days(i) for i in sweep)} of {len(sweep)} half-hourly instants around both boundaries")
disagree = [z for z, _ in cases if len({p_naive(datetime.fromisoformat(z.replace('Z', '+00:00'))), p_utcday(datetime.fromisoformat(z.replace('Z', '+00:00'))), p_india(datetime.fromisoformat(z.replace('Z', '+00:00')))}) > 1]
print(f"policies disagree on {len(disagree)} of {len(cases)} instants")

# ---------------------------------------------------------------- F
head("F. Unicode and encoding")
nfc, nfd = "Caf\u00e9", "Cafe\u0301"
print(f"'Café' precomposed {[hex(ord(x)) for x in nfc][-1]} vs decomposed {[hex(ord(x)) for x in nfd][-2:]}: equal as strings {nfc == nfd}; equal after NFC {unicodedata.normalize('NFC', nfd) == nfc}")
g = Graph()
for local in (nfc, nfd): g.add((SAF[local], RDF.type, SAF.Place))
print(f"rdflib stores {len(set(g.subjects()))} distinct subjects for the two spellings (RDF compares IRIs character by character)")
print("RFC 3987 §5.3.2.2 says equivalence 'MUST rely on' IRIs being pre-normalized:", "pre-character-normalized" in spec_text("rfc3987.body"))
print(f"hyphen U+002D vs en dash U+2013 in SB-01: equal {'SB-01' == 'SB\u201301'}; SHACL-style pattern SB-[0-9]+ matches the dash copy: {bool(re.fullmatch('SB-[0-9]+', 'SB\u201301'))}")
latin, cyr = "cust_anita_k", "cust_\u0430nita_k"
print(f"Latin vs Cyrillic 'a' in cust_anita_k: look alike, equal {latin == cyr}, ascii {latin.isascii()} vs {cyr.isascii()}, code point of the first difference {hex(ord(cyr[5]))}")
ttl_bytes = '@prefix saf: <https://example.org/saffron#> .\nsaf:cust_anita_k saf:name "Anita Kulkarni" .\n'.encode("utf-8")
bom = b"\xef\xbb\xbf" + ttl_bytes
import os, tempfile
def attempt(f):
    gg = Graph()
    try: f(gg); return f"{len(gg)} triple(s)"
    except Exception as e: return type(e).__name__
tmp = tempfile.mktemp(suffix=".ttl"); open(tmp, "wb").write(bom)
print(f"UTF-8 file with a byte-order mark: decoded text starts with '@prefix': {bom.decode('utf-8').startswith('@prefix')}")
for label, fn in [("parse(data=<bytes>)", lambda gg: gg.parse(data=bom, format="turtle")),
                  ("parse(data=<str decoded as utf-8>)", lambda gg: gg.parse(data=bom.decode("utf-8"), format="turtle")),
                  ("parse(data=<str decoded as utf-8-sig>)", lambda gg: gg.parse(data=bom.decode("utf-8-sig"), format="turtle")),
                  ("parse(source=<BytesIO>)", lambda gg: gg.parse(source=io.BytesIO(bom), format="turtle")),
                  ("parse(<file path>)", lambda gg: gg.parse(tmp, format="turtle")),
                  ("parse(open(path, 'r', encoding='utf-8'))", lambda gg: gg.parse(open(tmp, encoding="utf-8"), format="turtle"))]:
    print(f"  {label:42s} -> {attempt(fn)}")
os.remove(tmp)
print("plain UTF-8 bytes via parse(data=<bytes>):", attempt(lambda gg: gg.parse(data=ttl_bytes, format="turtle")))
u16 = ttl_bytes.decode().encode("utf-16")
try: u16.decode("utf-8"); res = "decoded"
except UnicodeDecodeError as e: res = f"UnicodeDecodeError: {str(e)[:56]}"
print("UTF-16 copy decoded as UTF-8:", res)
print("Turtle 1.1 says the content encoding is always UTF-8:", "content encoding of Turtle content is always UTF-8" in spec_text("turtle.body"))
def mint_local(label):  # a minting step that cannot produce a lookalike: normalize, then require the policy's ASCII set
    n = unicodedata.normalize("NFC", label.strip())
    if not re.fullmatch(r"[A-Za-z0-9_-]+", n): return None
    return n
print("mint_local:", {"cafe + U+0301": mint_local(nfd), "cyrillic a": mint_local(cyr), "cust_anita_k": mint_local("cust_anita_k")})

# ---------------------------------------------------------------- G
head("G. Graph layout: five named graphs, a write gate, and a description that matches the data")
from pyshacl import validate
GR = Namespace("https://example.org/saffron-graph/")
ONT = ttl("""@prefix saf: <https://example.org/saffron#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> . @prefix sh: <http://www.w3.org/ns/shacl#> .
saf:Appliance a owl:Class . saf:Refrigerator rdfs:subClassOf saf:Appliance . saf:WashingMachine rdfs:subClassOf saf:Appliance .
saf:Customer a owl:Class . saf:owns a owl:ObjectProperty .
saf:OwnsShape a sh:NodeShape ; sh:targetSubjectsOf saf:owns ;
    sh:property [ sh:path saf:owns ; sh:class saf:Appliance ; sh:message "saf:owns must point to an appliance" ] .
""")
ds = Dataset(default_union=False)
def put(name, g):
    tgt = ds.graph(name)
    for t in g: tgt.add(t)
    return tgt
put(GR.ontology, ONT); put(GR.master, sheet)
STAGING = ttl("""@prefix saf: <https://example.org/saffron#> .
saf:cust_anita_k saf:owns saf:FL340-2295 .
saf:cust_anita_p saf:owns saf:W-std-2291 .
saf:mention_501 a saf:Mention ; saf:text "Anita called about the fridge" .
""")
put(GR.staging, STAGING)
put(GR["run/r-2026-12-02-001"], ttl("@prefix saf: <https://example.org/saffron#> . saf:mention_502 a saf:Mention ; saf:text \"scratch extraction\" ."))
def rebuild_inferred():
    inf = ds.graph(GR.inferred); inf.remove((None, None, None))
    for row in q(ds.graph(GR.master), "PREFIX saf: <https://example.org/saffron#> SELECT DISTINCT ?c ?w WHERE { ?c saf:owns ?a . ?a saf:coveredBy ?w }"):
        inf.add((row[0], SAF.holdsCover, row[1]))
    return len(inf)
n1 = rebuild_inferred(); n2 = rebuild_inferred()
print("graph sizes (triples):", dict(sorted((str(g.identifier).replace(str(GR), "gr:"), len(g)) for g in ds.graphs() if len(g))))
print(f"inferred graph rebuilt from master twice: {n1} then {n2} triples (disposable and rebuildable)")
ROLE_MAY_WRITE = {"steward": {"ontology"}, "promoter": {"master"}, "reasoner": {"inferred"}, "agent": {"staging", "run/*"}}
def gate(role, graph, validated=False):
    short = str(graph).replace(str(GR), "")
    ok = any(short == a or (a.endswith("/*") and short.startswith(a[:-1])) for a in ROLE_MAY_WRITE.get(role, ()))
    if ok and short == "master" and not validated: return "refused: promotion needs validation and review"
    return "allowed" if ok else f"refused: {role} may not write {short}"
for role, g_, v in [("agent", GR.master, False), ("agent", GR.staging, False), ("agent", GR["run/r-2026-12-02-001"], False),
                    ("reasoner", GR.inferred, False), ("reasoner", GR.master, False), ("promoter", GR.master, False),
                    ("promoter", GR.master, True), ("steward", GR.ontology, False)]:
    print(f"  {role:9s} -> {str(g_).replace(str(GR), 'gr:'):30s} validated={str(v):5s} {gate(role, g_, v)}")
Q_OWNS = "PREFIX saf: <https://example.org/saffron#> SELECT ?c ?a WHERE { %s ?c saf:owns ?a }"
def reads():
    m = len(q(ds, "PREFIX saf: <https://example.org/saffron#> SELECT ?c ?a WHERE { GRAPH <https://example.org/saffron-graph/master> { ?c saf:owns ?a } }"))
    s = len(q(ds, "PREFIX saf: <https://example.org/saffron#> SELECT ?c ?a WHERE { GRAPH <https://example.org/saffron-graph/staging> { ?c saf:owns ?a } }"))
    dflt = len(q(ds, "PREFIX saf: <https://example.org/saffron#> SELECT ?c ?a WHERE { ?c saf:owns ?a }"))
    anyg = len(q(ds, "PREFIX saf: <https://example.org/saffron#> SELECT ?c ?a WHERE { GRAPH ?g { ?c saf:owns ?a } }"))
    return m, s, dflt, anyg
m, s, dflt, anyg = reads()
print(f"'who owns what' rows: GRAPH master {m}; GRAPH staging {s}; default graph (default_union=False) {dflt}; GRAPH ?g over every graph {anyg}")
ds_u = Dataset(default_union=True)
for g_ in ds.graphs():
    for t in g_: ds_u.graph(g_.identifier).add(t)
print(f"same data with default_union=True: default graph answers {len(q(ds_u, Q_OWNS % ''))} rows, i.e. staging claims are mixed in")
def promote(claim_s, claim_p, claim_o, reviewer):
    """Move one staged claim to master if the shape accepts master + claim; write a provenance record."""
    trial = Graph(); [trial.add(t) for t in ds.graph(GR.master)]; trial.add((claim_s, claim_p, claim_o))
    shapes = Graph(); [shapes.add(t) for t in ds.graph(GR.ontology)]            # copies: the validator must not write into the contract graph
    conforms, _, rep = validate(trial, shacl_graph=shapes, ont_graph=Graph() + shapes, inference="rdfs")
    if not conforms: return "refused by SHACL"
    if not reviewer: return "refused: no reviewer"
    assert gate("promoter", GR.master, validated=True) == "allowed"
    ds.graph(GR.master).add((claim_s, claim_p, claim_o)); ds.graph(GR.staging).remove((claim_s, claim_p, claim_o))
    act = SAF["promotion_%03d" % (len(list(ds.graph(GR.provenance).subjects(RDF.type, PROV.Activity))) + 1)]
    pg = ds.graph(GR.provenance)
    pg.add((act, RDF.type, PROV.Activity)); pg.add((act, PROV.used, GR.staging))
    pg.add((act, PROV.wasAssociatedWith, reviewer)); pg.add((act, PROV.endedAtTime, Literal("2026-12-02T17:30:00+05:30", datatype=XSD.dateTime)))
    return "promoted, " + str(act).replace(str(SAF), "saf:")
print("promotion of the two staged claims:")
print("  cust_anita_k owns FL340-2295:", promote(SAF.cust_anita_k, SAF.owns, SAF["FL340-2295"], SAF.tech_meera))
print("  cust_anita_p owns W-std-2291 :", promote(SAF.cust_anita_p, SAF.owns, SAF["W-std-2291"], SAF.tech_meera))
print("after promotion: master", len(ds.graph(GR.master)), "staging", len(ds.graph(GR.staging)), "provenance", len(ds.graph(GR.provenance)))
# a description of the dataset, generated from the data and checked against it
desc = Graph(); desc.bind("void", VOID); desc.bind("sd", SD); desc.bind("gr", GR); desc.bind("dcterms", DCT)
dsd = URIRef("https://example.org/saffron-dataset"); desc.add((dsd, RDF.type, SD.Dataset)); desc.add((dsd, RDF.type, VOID.Dataset))
for g_ in sorted(ds.graphs(), key=lambda x: str(x.identifier)):
    if not len(g_): continue
    ng = BNode(); gd = BNode()
    desc.add((dsd, SD.namedGraph, ng)); desc.add((ng, RDF.type, SD.NamedGraph)); desc.add((ng, SD.name, g_.identifier)); desc.add((ng, SD.graph, gd))
    desc.add((gd, RDF.type, SD.Graph)); desc.add((gd, VOID.triples, Literal(len(g_)))); desc.add((gd, VOID.distinctSubjects, Literal(len(set(g_.subjects())))))
    desc.add((g_.identifier, DCT.description, Literal({"ontology": "contract", "master": "trusted facts", "inferred": "rebuildable", "staging": "unvalidated", "provenance": "who promoted what"}.get(str(g_.identifier).split("/")[-1], "scratch"))))
used = {"void": ["Dataset", "triples", "distinctSubjects"], "sd": ["Dataset", "NamedGraph", "Graph", "namedGraph", "name", "graph"]}
specs = {"void": spec_text("void.body"), "sd": spec_text("sd.body")}
print("every VoID / SPARQL SD term used below appears in the saved specification:", all(f"{p}:{t}" in specs[p] for p, ts in used.items() for t in ts))
okc = all(int(next(desc.objects(gd, VOID.triples))) == len(ds.graph(next(desc.objects(ng, SD.name)))) for ng in desc.subjects(RDF.type, SD.NamedGraph) for gd in desc.objects(ng, SD.graph))
print("description counts equal recounted graph sizes:", okc)
rows = sorted((str(next(desc.objects(ng, SD.name))).replace(str(GR), "gr:"), int(next(desc.objects(gd, VOID.triples))), int(next(desc.objects(gd, VOID.distinctSubjects))))
              for ng in desc.subjects(RDF.type, SD.NamedGraph) for gd in desc.objects(ng, SD.graph))
for r_ in rows: print(f"  sd:name {r_[0]:32s} void:triples {r_[1]:4d}  void:distinctSubjects {r_[2]:3d}")

# ---------------------------------------------------------------- H
head("H. Durable references: blank nodes, skolem IRIs, natural keys and relative IRIs")
ANON = """@prefix saf: <https://example.org/saffron#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
saf:FL340-2291 saf:coveredBy [ a saf:StandardWarranty ; saf:validFrom "2025-03-10"^^xsd:date ; saf:validUntil "2027-03-09"^^xsd:date ] .
"""
def bn(g): return {str(t) for t in g.objects(SAF["FL340-2291"], SAF.coveredBy)}
p1, p2, p3 = ttl(ANON), ttl(ANON), ttl(ANON)
print(f"one anonymous warranty parsed three times: label sets overlap {len(bn(p1) & bn(p2)) + len(bn(p1) & bn(p3)) + len(bn(p2) & bn(p3))} times; isomorphic: {isomorphic(p1, p2) and isomorphic(p2, p3)}")
nt = p1.serialize(format="nt"); back = Graph().parse(data=nt, format="nt")
print(f"N-Triples round trip keeps the label: {bn(p1) == bn(back)}; isomorphic: {isomorphic(p1, back)}")
jl = Graph().parse(data=p1.serialize(format="json-ld"), format="json-ld")
print(f"JSON-LD round trip keeps the label: {bn(p1) == bn(jl)}; isomorphic: {isomorphic(p1, jl)}")
s1 = p1.skolemize(authority="https://example.org", basepath="/.well-known/genid/"); s2 = p2.skolemize(authority="https://example.org", basepath="/.well-known/genid/")
i1 = next(s1.objects(SAF["FL340-2291"], SAF.coveredBy)); i2 = next(s2.objects(SAF["FL340-2291"], SAF.coveredBy))
print(f"skolemized IRIs start with https://example.org/.well-known/genid/ : {str(i1).startswith('https://example.org/.well-known/genid/')}; the same IRI from two parses: {i1 == i2}")
def mint_warranty(unit, kind, seq):
    """Natural-key minting from parts that never change after issue."""
    return SAF["W-" + hashlib.sha256(f"{unit}|{kind}|{seq}".encode()).hexdigest()[:10]]
a1, a2 = mint_warranty("FL340-2291", "standard", 1), mint_warranty("FL340-2291", "standard", 1)
c1 = mint_warranty("FL340-2291", "standard", 2)
print(f"minted from ('FL340-2291', 'standard', 1): {c(a1)}; sequence 2: {c(c1)}")
print(f"minted from (unit, kind, sequence): same inputs twice -> same IRI {a1 == a2}; next sequence -> different IRI {a1 != c1}; naming policy admits it: {check_name(str(a1)) == []}")
d1 = mint_warranty("FL340-2291", "standard", "2025-03-10"); d2 = mint_warranty("FL340-2291", "standard", "2025-03-11")
print(f"if the key includes a date that is later corrected, the IRI changes: {d1 != d2} (so keep corrected facts out of the key)")
REL = "@prefix saf: <https://example.org/saffron#> .\n<warranty/FL340-2291-2025> saf:validFrom \"2025-03-10\" .\n"
for base in ("https://example.org/saffron/", "file:///home/runner/work/"):
    g = Graph().parse(data=REL, format="turtle", publicID=base); print(f"  base {base:32s} -> {next(g.subjects())}")
def cite_check(name):
    if name.startswith("_:") or name.startswith("store://"): return "identifier_not_stable"
    if re.match(r'^".*"(@[a-z-]+)?$', name): return "literal: lookup key only, bind then cite the IRI"
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", name) and "//" in name:
        return "citable" if name.startswith(POLICY["namespace"]) and not check_name(name) else "outside the official namespace"
    m = re.match(r"^([a-z0-9]+):(\S+)$", name)
    if m and m.group(1) in REGISTRY: return "citable after expansion to " + REGISTRY[m.group(1)][0] + m.group(2)
    return "relative_iri_unpinned_base"
print("citation check on the kinds of name an agent may be handed:")
for nme in ["https://example.org/saffron#W-std-2291", "saf:W-std-2291", "_:w239", "store://node/88", "warranty/FL340-2291-2025", '"FL340-2291"', '"Anita Kulkarni"@en']:
    print(f"  {nme:44s} {cite_check(nme)}")

# ---------------------------------------------------------------- I
head("I. Changing a name: deprecation, replacement and migration")
WRONG = SAF["FL304-2290"]; RIGHT = SAF["FL340-2290"]
bad_g = Graph()
for sub, p_, o in sheet:
    bad_g.add((WRONG if sub == RIGHT else sub, p_, WRONG if o == RIGHT else o))
uses = lambda g, n: sum(1 for t in g if n in (t[0], t[2]))
print(f"a serial mistyped at minting: {uses(bad_g, WRONG)} triple(s) use saf:FL304-2290; {uses(bad_g, RIGHT)} use the correct saf:FL340-2290")
NOTE = [(WRONG, OWL.deprecated, Literal(True)), (WRONG, DCT.isReplacedBy, RIGHT), (RIGHT, DCT.replaces, WRONG)]
def resolve(g, iri, limit=10):
    seen = []
    while True:
        nxt = next(g.objects(iri, DCT.isReplacedBy), None)
        if nxt is None: return iri, "ok"
        if nxt in seen or iri in seen or len(seen) > limit: return iri, "loop"
        seen.append(iri); iri = nxt
chain = Graph(); chain.add((SAF.a, DCT.isReplacedBy, SAF.b)); chain.add((SAF.b, DCT.isReplacedBy, SAF.c))
loop = Graph(); loop.add((SAF.a, DCT.isReplacedBy, SAF.b)); loop.add((SAF.b, DCT.isReplacedBy, SAF.a))
print(f"resolve a -> b -> c: {c(resolve(chain, SAF.a)[0])} ({resolve(chain, SAF.a)[1]}); resolve a -> b -> a: {resolve(loop, SAF.a)[1]}")
def migrate(g, notes):
    """Rewrite subject and object positions of every replaced IRI; keep the deprecation record."""
    rep = {s_: o_ for s_, p_, o_ in notes if p_ == DCT.isReplacedBy}
    out = Graph()
    for sub, p_, o in g:
        out.add((rep.get(sub, sub), p_, rep.get(o, o)))
    for t in notes: out.add(t)
    return out
mig = migrate(bad_g, NOTE)
leftover = [t for t in mig if WRONG in (t[0], t[2]) and t not in NOTE]
print(f"after migration: {len(bad_g)} -> {len(mig)} triples (3 deprecation-record triples added); other uses of the old IRI: {len(leftover)}; the rest equals the reference sheet: {set(mig) - set(NOTE) == set(sheet)}")
import owlrl
def closure_about(g):
    x = Graph(); [x.add(t) for t in g]
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(x)
    return sum(1 for t in x if ({t[0], t[2]} & {WRONG, RIGHT}) and t[1] not in (OWL.sameAs, DCT.isReplacedBy, DCT.replaces, OWL.deprecated))
alias = Graph(); [alias.add(t) for t in bad_g]; alias.add((WRONG, OWL.sameAs, RIGHT))
asserted_alias = sum(1 for t in alias if ({t[0], t[2]} & {WRONG, RIGHT}) and t[1] != OWL.sameAs)
asserted_mig = sum(1 for t in mig if ({t[0], t[2]} & {WRONG, RIGHT}) and t[1] not in (DCT.isReplacedBy, DCT.replaces, OWL.deprecated))
print(f"triples that mention either name, excluding the link triples: keep the old name and assert owl:sameAs: {asserted_alias} asserted, {closure_about(alias)} after OWL 2 RL closure; migrate and record the replacement: {asserted_mig} asserted, {closure_about(mig)} after closure")
print("lab done")
