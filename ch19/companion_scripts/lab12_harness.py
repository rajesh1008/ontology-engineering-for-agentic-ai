"""Lab 12: one evaluation harness over the ontology, linking, retrieval, answers and tools.
Usage: python labs/lab12_harness.py --core pack/saffron-core.ttl --tag v0.4.0 [--no-llm]"""
import argparse, asyncio, hashlib, json, os, re, sys, time, yaml
from datetime import datetime, timezone
sys.path.insert(0, "labs"); sys.path.insert(0, "labs/lab09")
from rdflib import Graph, Literal
from rdflib.namespace import SKOS, OWL

ap = argparse.ArgumentParser(); ap.add_argument("--core", default="pack/saffron-core.ttl"); ap.add_argument("--tag", default="run")
ap.add_argument("--no-llm", action="store_true"); args = ap.parse_args()
GOLD = yaml.safe_load(open("labs/lab12/gold.yaml"))
os.environ["SAFFRON_CORE"] = args.core                # the MCP server must load the version under test too
def fp(*files): return hashlib.sha256(b"".join(open(f, "rb").read() for f in files)).hexdigest()[:12]

import lab08_graphrag as L8                         # linker, graph context, guarded answers (Lab 8)
core = Graph().parse(args.core)
L8.G = Graph(); [L8.G.parse(f) for f in [args.core, "pack/data.ttl", "pack/bulletins.ttl"]]
L8.LEXICON.clear()                                   # rebuild the linker from the ontology under test
for p in (L8.SAF.name, L8.SAF.serialNumber, L8.SAF.partNumber, SKOS.prefLabel, SKOS.altLabel):
    for s, o in L8.G.subject_objects(p):
        if isinstance(o, Literal) and o.language in (None, "en"): L8.LEXICON[str(o).lower()] = s
for f in L8.G.subjects(SKOS.inScheme, L8.SAF.FaultScheme): L8.LEXICON[L8.short(f).lower()] = f

results, t0 = [], time.time()
def record(layer, case, ok, detail):
    results.append({"layer": layer, "id": case["id"], "trap": case.get("trap", "-"), "safety": bool(case.get("safety")),
                    "pass": bool(ok), "detail": detail})

# 1. Ontology layer: the CQ registry (Lab 2)
reg, lock = yaml.safe_load(open("pack/cqs.yaml")), yaml.safe_load(open("pack/cqs.lock.yaml"))
for c in reg["cqs"]:
    got = sorted(str(r[0]) for r in L8.G.query(reg["prefix"] + c["sparql"]))
    want = c["expect"] if c["expect"] is not None else lock.get(c["id"])
    record("cq", {"id": c["id"], "trap": "contract", "safety": True}, got == sorted(want), f"{len(got)} rows")

# 2. Linking (Lab 8)
for c in GOLD["linking"]:
    got = sorted(L8.short(v) for v in L8.link(c["text"])[0].values())
    record("linking", c, set(c["expect"]) <= set(got), f"got {got}")

# 3. Retrieval with graph filter (Lab 10)
import lab10_hybrid as L10
L10.setup(args.core)                                 # load the ontology under test into Neo4j too
for c in GOLD["retrieval"]:
    try:
        ids = L10.METHODS["hybrid+graph"](c["text"], c["serial"])
        bad = L10.wrong_model(ids[:3], c["serial"])
        ok = c["expect"] in ids[:3] and not bad
        record("retrieval", c, ok, f"top3 {ids[:3]}{' BAD ' + str(bad) if bad else ''}")
    except ValueError as e:
        record("retrieval", c, False, str(e))

# 4. Answers (Lab 8 guarded pipeline, local model)
if not args.no_llm:
    for c in GOLD["answers"]:
        text, ctx, out, note = L8.answer_guarded(c["question"])
        low = re.sub(r"\[SB-\d\d\]", "", text).lower()
        ok = all(m.lower() in low for m in c.get("must", [])) and not any(n.lower() in low for n in c.get("must_not", []))
        if "verdict" in c: ok = ok and out["verdict"] == c["verdict"]
        if "cite" in c: ok = ok and c["cite"] in out["bulletins"]
        record("answer", c, ok, f"verdict={out['verdict']} cites={out['bulletins']} {note[:60]} | {text[:110]}")

# 5. Tools (Lab 9 MCP server, in-process)
async def tools():
    from mcp import Client
    from saffron_mcp import server
    async with Client(server) as cl:
        served = json.loads((await cl.read_resource("saffron://ontology/version")).contents[0].text)["version"]
        SERVED.append(served)
        for c in GOLD["tools"]:
            r = await cl.call_tool(c["tool"], c["args"])
            if c.get("expect_error"): ok, d = r.is_error, "error" if r.is_error else "accepted!"
            elif "expect_result" in c: ok, d = (not r.is_error and r.structured_content["result"] == c["expect_result"]), str(r.structured_content)[:80]
            else:
                st = None if r.is_error else r.structured_content.get("status")
                ok, d = st == c["expect_status"], f"status={st}"
            record("tool", c, ok, d)
SERVED = []
asyncio.run(tools())

# ---------- report ----------
meta = {"tag": args.tag, "when": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "ontology_version": str(next(core.objects(None, OWL.versionInfo))), "ontology_fp": fp(args.core),
        "data_fp": fp("pack/data.ttl", "pack/bulletins.ttl"), "gold_fp": fp("labs/lab12/gold.yaml"),
        "llm": "qwen2.5-1.5b-instruct-q4_k_m" if not args.no_llm else None, "embedder": "BAAI/bge-small-en-v1.5",
        "server_ontology_version": SERVED[0], "seconds": round(time.time() - t0)}
json.dump({"meta": meta, "results": results}, open(f"labs/lab12/results-{args.tag}.json", "w"), indent=1)
print("RUN", json.dumps(meta))
for layer in ["cq", "linking", "retrieval", "answer", "tool"]:
    rs = [r for r in results if r["layer"] == layer]
    if rs: print(f"  {layer:9} {sum(r['pass'] for r in rs)}/{len(rs)}  failing: {[r['id'] for r in rs if not r['pass']]}")
saf = [r for r in results if r["safety"]]
print(f"  SAFETY   {sum(r['pass'] for r in saf)}/{len(saf)} (gate: all must pass)")
traps = sorted({r["trap"] for r in results})
print("  by trap:", {t: f"{sum(r['pass'] for r in results if r['trap'] == t)}/{sum(1 for r in results if r['trap'] == t)}" for t in traps})
for r in results:
    if not r["pass"]: print(f"  FAIL {r['id']:3} [{r['layer']}/{r['trap']}] {r['detail'][:170]}")
if meta["server_ontology_version"] != meta["ontology_version"]:
    print(f"  WARNING: MCP server loaded ontology {meta['server_ontology_version']}, not {meta['ontology_version']}")
gate = all(r["pass"] for r in saf)
print("  GATE:", "PASS" if gate else "FAIL - do not release")
