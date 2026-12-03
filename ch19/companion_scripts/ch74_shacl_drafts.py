"""Chapter 74, Step 7 measured: a small local model (Qwen2.5-1.5B, temperature 0) drafts SHACL from one policy sentence.
Each draft is checked: does it parse, use only declared terms, pass the shipped data, and catch the rule's probe?
A hand-written reference shape is checked the same way."""
import re, sys, time, yaml, warnings
sys.path.insert(0, "labs")
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import XSD
from pyshacl import validate
from llm_common import ask
warnings.filterwarnings("ignore")
SAF = Namespace("https://example.org/saffron#")
core = Graph().parse("pack/saffron-core.ttl"); data = Graph().parse("pack/data.ttl")
declared = {str(s) for s in core.subjects() if str(s).startswith(str(SAF))}
rules = yaml.safe_load(open("labs/ch74/policy_rules.yaml"))["rules"]
PFX = "@prefix sh: <http://www.w3.org/ns/shacl#> .\n@prefix saf: <https://example.org/saffron#> .\n@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n"
REF = {"R1": "saf:R1 a sh:NodeShape ; sh:targetClass saf:ServiceTicket ; sh:property [ sh:path saf:openedOn ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:date ] .",
       "R2": "saf:R2 a sh:NodeShape ; sh:targetClass saf:Warranty ; sh:property [ sh:path saf:validFrom ; sh:minCount 1 ; sh:maxCount 1 ] , [ sh:path saf:validUntil ; sh:minCount 1 ; sh:maxCount 1 ] .",
       "R3": "saf:R3 a sh:NodeShape ; sh:targetClass saf:Certification ; sh:property [ sh:path saf:holder ; sh:minCount 1 ; sh:maxCount 1 ; sh:class saf:Technician ] ."}
def probe(rid):
    g = Graph(); g += core; g += data
    if rid == "R1": g.remove((SAF.ticket_106, SAF.openedOn, None))
    if rid == "R2": g.add((SAF.w_19, SAF.validUntil, Literal("2029-12-03", datatype=XSD.date)))
    if rid == "R3": g.add((SAF.cert_C88, SAF.holder, SAF.cust_asha))
    return g
base = Graph(); base += core; base += data
SYSTEM = ("You write SHACL shapes in Turtle. Use only the prefixes sh:, saf: and xsd:, which are already declared. "
          "Output only Turtle, no explanation.")
def check(ttl):
    try: shapes = Graph().parse(data=PFX + ttl, format="turtle")
    except Exception as e: return {"parses": False, "err": str(e).splitlines()[0][:70]}
    used = {str(t) for tr in shapes for t in tr if isinstance(t, URIRef) and str(t).startswith(str(SAF))}
    shape_names = {str(s) for s in shapes.subjects() if isinstance(s, URIRef)}
    und = sorted(u.split("#")[-1] for u in used - declared - shape_names)
    ok_base = validate(base, shacl_graph=shapes)[0]
    return {"parses": True, "triples": len(shapes), "undeclared": und, "clean on shipped": ok_base}
EXAMPLE = ("Example.\nPolicy: Every service ticket records exactly one opening date (saf:openedOn), as an xsd:date.\nShape:\n" + REF["R1"] + "\n\n")
def show(ttl, n=8):
    ls = ttl.splitlines()
    return "      " + "\n      ".join(ls[:n]) + (f"\n      ... ({len(ls) - n} more lines)" if len(ls) > n else "")
results = []
for mode in ("zero-shot", "one example"):
  for r in rules:
    if mode == "one example" and r["id"] == "R1": continue      # R1 is the worked example itself
    vocab = ", ".join(sorted(t.split("#")[-1] for t in declared))
    user = f"Declared saf: terms: {vocab}.\n" + (EXAMPLE if mode == "one example" else "") + f"Policy: {r['text']}\n" + ("Shape:" if mode == "one example" else "Write one sh:NodeShape for this policy.")
    t = time.time(); raw = ask(SYSTEM, user, max_tokens=300); dt = time.time() - t
    ttl = re.sub(r"^```\w*|```$", "", raw.strip(), flags=re.M).strip()
    ttl = "\n".join(l for l in ttl.splitlines() if not l.strip().startswith("@prefix"))
    entries = [("model", ttl)] + ([("reference", REF[r["id"]])] if mode == "zero-shot" else [])
    for who, text in entries:
        c = check(text)
        if c["parses"]:
            c["catches probe"] = not validate(probe(r["id"]), shacl_graph=Graph().parse(data=PFX + text, format="turtle"))[0]
        results.append((mode, r["id"], who, c))
    print(f"[{mode}] {r['id']}: {r['text']}\n   probe: {r['probe']}\n   model draft ({dt:.0f} s):")
    print(show(ttl))
print()
for mode, rid, who, c in results:
    print(f"{mode:11s} {rid} {who:9s} " + "; ".join(f"{k} {v}" for k, v in c.items()))
