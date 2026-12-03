"""Chapter 74 worked example: an LLM drafts the SPARQL test for each competency question in Saffron's registry;
a mechanical checker then decides what a human must look at. Checks: parses, uses only terms the ontology defines,
runs, and returns the registry's expected answer. Local model: Qwen2.5-1.5B-Instruct (Q4_K_M), temperature 0.
Run from code/lab-pack:  python labs/ch74_cq_drafts.py"""
import re, time, yaml, json
from rdflib import Graph, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS
from rdflib.plugins.sparql import prepareQuery
from llm_common import ask, saffron_graph

import sys
MODE = sys.argv[1] if len(sys.argv) > 1 else "naive"     # naive | example
reg = yaml.safe_load(open("pack/cqs.yaml"))
core = Graph().parse("pack/saffron-core.ttl"); data = saffron_graph()
SAF = "https://example.org/saffron#"
defined = {str(s) for s in core.subjects() if str(s).startswith(SAF)} | {str(s) for s in data.subjects(RDF.type, None) if str(s).startswith(SAF)}
loc = lambda t: str(t).split("#")[-1]
# compact schema card: classes, and properties with domain -> range (what a careful engineer would paste in)
lines = ["Classes: " + ", ".join(sorted(loc(c) for c in core.subjects(RDF.type, OWL.Class)))]
for p in sorted(set(core.subjects(RDF.type, OWL.ObjectProperty)) | set(core.subjects(RDF.type, OWL.DatatypeProperty)), key=str):
    d = next(core.objects(p, RDFS.domain), None); r = next(core.objects(p, RDFS.range), None)
    lines.append(f"saf:{loc(p)}: {loc(d) if d else '?'} -> {loc(r) if r else '?'}")
lines.append('Individuals look like saf:ticket_102, saf:GasIntervention (work type), saf:G03 (fault, skos:notation "G03"); serials are strings, e.g. saf:serialNumber "SN-441". Ticket status is a string such as "open".')
card = "\n".join(lines)
SYSTEM = ("You write SPARQL 1.1 SELECT queries over an RDF graph. Use only the prefixes saf: <https://example.org/saffron#>, "
          "skos: and xsd:, and only the terms in the schema card. Return JSON {\"sparql\": \"...\"} with the query only, no PREFIX lines.")
SYSTEM2 = ("You write one SPARQL 1.1 SELECT query over an RDF graph. Use only the terms in the schema card, the prefix saf:, "
           "and follow the worked example's style: short, one triple pattern per line, no PREFIX lines, no explanation.")
EXAMPLE = """Worked example (not one of the questions):
Competency question: Which technicians serve Pune?
SPARQL:
SELECT ?name WHERE {
  ?t a saf:Technician ; saf:servesCity saf:pune ; saf:name ?name }"""
schema = {"type": "object", "properties": {"sparql": {"type": "string"}}, "required": ["sparql"]}

def norm(rows): return sorted({str(v).split("#")[-1] for r in rows for v in r if v is not None})
results = []
t0 = time.time()
for cq in reg["cqs"]:
    if MODE == "naive":
        raw = ask(SYSTEM, f"Schema card:\n{card}\n\nCompetency question: {cq['question']}", max_tokens=300, json_schema=schema)
        try: q = json.loads(raw)["sparql"]
        except Exception: q = raw
    else:
        raw = ask(SYSTEM2, f"Schema card:\n{card}\n\n{EXAMPLE}\n\nCompetency question: {cq['question']}\nSPARQL:", max_tokens=400)
        q = re.sub(r"^```(?:sparql)?|```$", "", raw.strip(), flags=re.M).strip()
    q = re.sub(r"(?im)^\s*PREFIX[^\n]*\n", "", q)
    verdict, detail = "", ""
    try:
        pq = prepareQuery(reg["prefix"] + q)
    except Exception as e:
        verdict, detail = "PARSE ERROR", str(e).splitlines()[0][:70]
    if not verdict:
        used = {"https://example.org/saffron#" + m for m in re.findall(r"saf:([A-Za-z_][\w-]*)", q)}
        unknown = sorted(loc(u) for u in used - defined)
        if unknown: verdict, detail = "UNKNOWN TERMS", ", ".join(unknown)
        else:
            got = norm(data.query(pq)); exp = norm(data.query(reg["prefix"] + cq["sparql"]))   # the registry's reference query
            verdict = "MATCHES REGISTRY" if got == exp else "RUNS, WRONG ANSWER"
            detail = f"got {got[:4]}{'...' if len(got) > 4 else ''} expected {exp}"
    results.append((cq["id"], verdict, detail, q))
print(f"Mode: {MODE}. Drafted {len(results)} CQ queries in {time.time()-t0:.0f} s with the local model\n")
for cid, v, d, q in results:
    print(f"{cid}: {v:<18} {d}")
print("\nTally:", {v: sum(1 for _, x, _, _ in results if x == v) for v in sorted({x for _, x, _, _ in results})})
print("\nThe drafts, for the reviewer:")
for cid, v, d, q in results:
    print(f"--- {cid} ({v})\n" + "\n".join("    " + l for l in q.strip().splitlines()))
