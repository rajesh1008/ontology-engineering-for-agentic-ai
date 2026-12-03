"""Lab 11: LLM extraction of metadata and candidate terms from bulletins, with provenance, SHACL triage and human review."""
import csv, difflib, hashlib, json, re, sys, time; sys.path.insert(0, "labs")
from datetime import datetime, timezone
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD
from rdflib.namespace import SKOS, PROV, DCTERMS
from llm_common import SAF, ask, bulletins, saffron_graph, MODEL_PATH

G, DOCS = saffron_graph(), bulletins()
MODELS = sorted(str(m).split("#")[1] for m in G.subjects(RDF.type, SAF.ProductModel))
FAULTS = sorted(str(f).split("#")[1] for f in G.subjects(SKOS.inScheme, SAF.FaultScheme))
PARTNO = {str(G.value(p, SAF.partNumber)): str(p).split("#")[1] for p in G.subjects(RDF.type, SAF.Part)}
LABELS = {str(o).lower() for p in (SKOS.prefLabel, SKOS.altLabel, SAF.name, SAF.partNumber) for o in G.objects(None, p)} | {f.lower() for f in FAULTS}

SCHEMA = {"type": "object", "properties": {
    "models": {"type": "array", "items": {"type": "string", "enum": MODELS}},
    "faults": {"type": "array", "items": {"type": "string", "enum": FAULTS}},
    "parts": {"type": "array", "items": {"type": "string", "enum": sorted(PARTNO)}},
    "new_terms": {"type": "array", "items": {"type": "object", "properties": {
        "label": {"type": "string"}, "kind": {"type": "string", "enum": ["component", "symptom", "procedure", "other"]},
        "quote": {"type": "string"}}, "required": ["label", "kind", "quote"]}}},
    "required": ["models", "faults", "parts", "new_terms"]}
SYSTEM = ("You extract metadata from Saffron service bulletins. Use only the allowed identifiers. Model ids: "
          + ", ".join(f"{m}={G.value(SAF[m], SAF.name)}" for m in MODELS)
          + ". List only models, fault codes and part numbers the bulletin itself names or clearly applies to. "
          "new_terms: up to 3 technical terms in the text that a technician would look up, each with the exact sentence "
          "fragment (quote) where it appears.")
PROMPT_HASH = hashlib.sha256((SYSTEM + json.dumps(SCHEMA)).encode()).hexdigest()[:10]

# ---------- Step 1: extract ----------
t0, ext = time.time(), {}
for bid, d in DOCS.items():
    ext[bid] = json.loads(ask(SYSTEM, f"Bulletin {bid}: {d['meta']['title']}\n{d['text']}", max_tokens=350, json_schema=SCHEMA))
print(f"Step 1 - extracted {len(ext)} bulletins in {time.time() - t0:.0f}s (prompt {PROMPT_HASH})")

# ---------- Step 2: score metadata against the reviewed front matter ----------
def gold(bid, field):
    m = DOCS[bid]["meta"].get(field) or []
    return {str(G.value(SAF[p], SAF.partNumber)) for p in m} if field == "parts" else set(m)
print("Step 2 - metadata vs reviewed front matter:")
for field in ["models", "faults", "parts"]:
    tp = fp = fn = 0; misses = []
    for bid in DOCS:
        got, want = set(ext[bid][field]), gold(bid, field)
        tp += len(got & want); fp += len(got - want); fn += len(want - got)
        if got != want: misses.append(f"{bid}: +{sorted(got - want)} -{sorted(want - got)}")
    p, r = tp / (tp + fp) if tp + fp else 1, tp / (tp + fn) if tp + fn else 1
    print(f"  {field:7} precision={p:.2f} recall={r:.2f}  ({len(misses)} bulletins differ)")
    for m in misses[:4]: print("     ", m)

# ---------- Step 3: candidate terms -> staging graph with provenance ----------
STG = Graph(); STG.bind("skos", SKOS); STG.bind("prov", PROV); STG.bind("saf", SAF)
act = SAF["extraction_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")]
STG.add((act, RDF.type, PROV.Activity)); STG.add((act, PROV.used, Literal(MODEL_PATH.split("/")[-1])))
STG.add((act, SAF.promptHash, Literal(PROMPT_HASH)))
def slug(s): return re.sub(r"[^A-Za-z0-9]+", "_", s.strip()).strip("_")
n = 0
for bid, e in ext.items():
    text = (DOCS[bid]["meta"]["title"] + " " + DOCS[bid]["text"]).lower()
    for t in e["new_terms"]:
        c = SAF["cand_" + slug(t["label"]).lower()]
        if (c, RDF.type, SAF.CandidateTerm) not in STG: n += 1
        STG.add((c, RDF.type, SAF.CandidateTerm)); STG.add((c, SKOS.prefLabel, Literal(t["label"].strip(), lang="en")))
        STG.add((c, SAF.kind, Literal(t["kind"]))); STG.add((c, PROV.wasGeneratedBy, act))
        STG.add((c, PROV.wasDerivedFrom, SAF[bid.replace("-", "_")]))
        STG.add((c, SAF.quote, Literal(t["quote"])))
        STG.add((c, SAF.quoteVerified, Literal(t["quote"].strip().lower() in text)))
        STG.add((c, SAF.labelInSource, Literal(t["label"].strip().lower() in text)))
        close = difflib.get_close_matches(t["label"].lower(), LABELS, n=1, cutoff=0.8)
        if t["label"].lower() in LABELS or close: STG.add((c, SAF.similarExisting, Literal(close[0] if close else t["label"].lower())))
print(f"Step 3 - {n} candidate terms staged with provenance ({len(STG)} triples)")

# ---------- Step 4: SHACL triage ----------
SH = Namespace("http://www.w3.org/ns/shacl#")
shapes = Graph().parse(data="""
@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix saf: <https://example.org/saffron#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> . @prefix prov: <http://www.w3.org/ns/prov#> .
saf:CandidateShape a sh:NodeShape ; sh:targetClass saf:CandidateTerm ;
  sh:property [ sh:path prov:wasDerivedFrom ; sh:minCount 1 ; sh:message "No source document." ] ;
  sh:property [ sh:path prov:wasGeneratedBy ; sh:minCount 1 ; sh:message "No extraction activity." ] ;
  sh:property [ sh:path saf:labelInSource ; sh:hasValue true ; sh:message "Label does not occur in the source: possible invention." ] ;
  sh:property [ sh:path saf:quoteVerified ; sh:hasValue true ; sh:severity sh:Warning ; sh:message "Quote is not verbatim from the source." ] ;
  sh:property [ sh:path saf:similarExisting ; sh:maxCount 0 ; sh:severity sh:Warning ; sh:message "Close to an existing label: merge or add as altLabel?" ] .
""", format="turtle")
_, rg, _ = validate(STG, shacl_graph=shapes, allow_warnings=True)
issues = {}
for r in rg.subjects(RDF.type, SH.ValidationResult):
    sev = "Violation" if rg.value(r, SH.resultSeverity) == SH.Violation else "Warning"
    issues.setdefault(rg.value(r, SH.focusNode), []).append(f"{sev}: {rg.value(r, SH.resultMessage)}")
queue = []
for c in sorted(STG.subjects(RDF.type, SAF.CandidateTerm)):
    iss = issues.get(c, [])
    lane = "reject-auto" if any(i.startswith("Violation") for i in iss) else ("review-careful" if iss else "review")
    src = sorted(str(s).split("#")[1].replace("_", "-") for s in STG.objects(c, PROV.wasDerivedFrom))
    queue.append({"id": str(c).split("#")[1], "label": str(STG.value(c, SKOS.prefLabel)), "kind": str(STG.value(c, SAF.kind)),
                  "sources": " ".join(src), "lane": lane, "issues": " | ".join(iss), "decision": "", "reviewer_note": ""})
with open("labs/lab11/review_queue.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(queue[0])); w.writeheader(); w.writerows(queue)
from collections import Counter
print("Step 4 - triage lanes:", dict(Counter(q["lane"] for q in queue)))
for qrow in queue: print(f"   {qrow['lane']:14} {qrow['label'][:34]:34} [{qrow['kind']}] {qrow['sources']}  {qrow['issues'][:90]}")
STG.serialize("labs/lab11/staging.ttl", format="turtle")
json.dump(ext, open("labs/lab11/extractions.json", "w"), indent=1)
