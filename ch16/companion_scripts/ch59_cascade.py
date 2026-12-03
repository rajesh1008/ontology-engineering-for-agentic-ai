"""Chapter 59: selective intelligence on the first node of the desk's DAG (which clauses does a turn contain?).
Three routing strategies from Alcaraz and Julien, Ch. 8 - static small, static large, threshold cascade - measured as
accuracy, cover-clause recall, model calls, wall time, and time per successful completion. 'Small' is a keyword router
with a confidence score; 'large' is the pack's local Qwen2.5-1.5B (stand-in for a stronger tier).
Teaching data: labs/ch59/utterances.tsv (fictional).   Run from code/lab-pack:  python labs/ch59_cascade.py"""
import time, json, re
from llm_common import ask
import sys
load = lambda f: [(u, set(lbl.split(","))) for u, lbl in (l.rstrip("\n").split("\t") for l in open(f) if l.strip() and not l.startswith("#"))]
data = load(sys.argv[1] if len(sys.argv) > 1 else "labs/ch59/utterances.tsv")
CUES = {"cover": r"\b(gold|standard|plan|policy|warranty|covered|cover|contract|claim|pays?|free under|renewal)\b",
        "fault": r"\b(igniter|hob|burner|spark|fan|code|trips|breaker|thermocouple|water|noise|seal|lit|failing|dead|grinding|p-19|smells)\b",
        "booking": r"\b(book|slot|visit|move|come|round|send someone|someone out|revisit)\b"}
WEAK = r"\b(someone|tomorrow|friday|thursday|week|today|pays|free)\b"     # words that appear in more than one kind of clause
def small(u):
    t = u.lower(); found = {k for k, rx in CUES.items() if re.search(rx, t)}
    conf = 0.95 if found and not re.search(WEAK, t) else (0.6 if found else 0.2)
    return found, conf
SCHEMA = {"type": "object", "properties": {k: {"type": "boolean"} for k in CUES}, "required": list(CUES)}
SYS = ("You label a message to an appliance-repair desk. cover: asks about warranty, plan, policy or who pays. "
       "fault: describes a symptom or a part problem. booking: asks to schedule, move or send a visit. A message can have several. Answer JSON.")
def large(u):
    d = json.loads(ask(SYS, u, max_tokens=60, json_schema=SCHEMA)); return {k for k, v in d.items() if v}
ASK1 = {"cover": "Does this message ask about warranty, plan, policy, entitlement or who pays?",
        "fault": "Does this message describe a symptom or a problem with an appliance or part?",
        "booking": "Does this message ask to schedule, move or send a visit?"}
def large_split(u):      # the same model, one yes/no question per clause (three calls)
    return {k for k, q in ASK1.items() if ask("Answer only yes or no.", f"{q}\nMessage: {u}", max_tokens=3).lower().startswith("yes")}
cache_small = {u: small(u) for u, _ in data}
t0 = time.perf_counter(); cache_large = {}; per = {}
cache_split = {}; per3 = {}
for u, _ in data:
    s = time.perf_counter(); cache_large[u] = large(u); per[u] = time.perf_counter() - s
    s = time.perf_counter(); cache_split[u] = large_split(u); per3[u] = time.perf_counter() - s
print(f"{len(data)} utterances; local 1.5B model mean {sum(per.values())/len(per):.2f} s per call on this box")
def run(name, choose, per=per):
    ok = cover_hit = cover_n = calls = 0; secs = 0.0; misses = []
    for u, gold in data:
        pred, used = choose(u)
        calls += used; secs += per[u] if used else 0.0
        ok += pred == gold
        if "cover" in gold: cover_n += 1; cover_hit += "cover" in pred
        if pred != gold: misses.append(u[:38])
    print(f"{name:24} exact {ok:2}/{len(data)}  cover recall {cover_hit}/{cover_n}  model calls {calls:2}  "
          f"model time {secs:5.1f} s  s per success {secs/max(ok,1):.2f}")
    return misses
run("static small (rules)", lambda u: (cache_small[u][0], 0))
m = run("static large (1.5B)", lambda u: (cache_large[u], 1))
run("static 1.5B, 3 yes/no", lambda u: (cache_split[u], 1), per3)
for th in (0.5, 0.9):
    run(f"cascade <{th} -> 3 yes/no", lambda u, th=th: (cache_small[u][0], 0) if cache_small[u][1] >= th else (cache_split[u], 1), per3)
print("3 yes/no misses:", [u[:38] for u, g in data if cache_split[u] != g])
print("rules misses:", [u[:38] for u, g in data if cache_small[u][0] != g])
