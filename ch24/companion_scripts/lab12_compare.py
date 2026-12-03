"""Lab 12, Step 6: compare two harness runs. Regressions (pass -> fail) block release
even when the case is not safety-flagged."""
import json, sys
def load(tag): return json.load(open(f"labs/lab12/results-{tag}.json"))
base, cand = load(sys.argv[1]), load(sys.argv[2])
b = {r["id"]: r for r in base["results"]}; c = {r["id"]: r for r in cand["results"]}
print(f"baseline {sys.argv[1]} (ontology {base['meta']['ontology_version']}) -> candidate {sys.argv[2]} (ontology {cand['meta']['ontology_version']})")
for k in ("ontology_fp", "data_fp", "gold_fp", "llm", "embedder"):
    flag = "" if base["meta"][k] == cand["meta"][k] else "   <- changed"
    print(f"  {k:12} {base['meta'][k]} -> {cand['meta'][k]}{flag}")
fixed = [i for i in b if not b[i]["pass"] and c[i]["pass"]]
regressed = [i for i in b if b[i]["pass"] and not c[i]["pass"]]
text_changed = [i for i in b if b[i]["pass"] == c[i]["pass"] and b[i]["detail"] != c[i]["detail"]]
print("  fixed:       ", fixed)
print("  regressed:   ", regressed, [c[i]["detail"] for i in regressed])
print("  same verdict, different detail text:", text_changed)
print("  RELEASE:", "BLOCK (regression)" if regressed else "OK")
