"""Chapter 69: XD story cards, run as code (Hitzler et al. 2016, ch. 2, Tables 2.1-2.3).
1. size check: a story should be 1-2 sentences up to about two brief paragraphs, on one task;
2. order cards by priority and dependencies (cycles are an error);
3. generalise each story into instance-free sentences by replacing every pack individual it names
   with its class, the step the chapter shows by hand in Table 2.3."""
import re, yaml
from graphlib import TopologicalSorter, CycleError
from rdflib import Graph, Namespace, RDF, RDFS, Literal
S = Namespace("https://example.org/saffron#")
g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]: g.parse(f)
cards = yaml.safe_load(open("labs/ch69/stories.yaml"))

def cls(ind):
    t = next((o for o in g.objects(ind, RDF.type) if str(o).startswith(str(S))), None)
    return str(t).split("#")[-1] if t else "Thing"
# surface strings that name individuals: saf:name, serial numbers, local names of models/faults
names = {}
for s, o in g.subject_objects(S.name): names[str(o)] = cls(s)
for s, o in g.subject_objects(S.serialNumber): names[str(o)] = cls(s)
for s in set(g.subjects(RDF.type, S.ProductModel)) | set(g.subjects(RDF.type, S.Certification)):
    names[str(s).split("#")[-1]] = cls(s)
for s in g.subjects(S.addressesFault, None):
    for f_ in g.objects(s, S.addressesFault): names[str(f_).split("#")[-1]] = "Fault"

print("1. size and focus")
for c in cards:
    sents = len(re.findall(r"[.!?](\s|$)", c["story"])); verbs = len(re.findall(r"\b(checked|found|booked|sent|ordered|told|rang)\b", c["story"]))
    flag = "SPLIT" if sents > 2 or verbs > 3 else "ok"
    print(f"   {c['title']:<26} sentences={sents} actions={verbs} -> {flag}")

print("2. order (dependencies first, then priority)")
rank = {"high": 0, "medium": 1, "low": 2}
small = [c for c in cards if c["title"] != "Gas booking end to end"]
ts = TopologicalSorter({c["title"]: c["depends"] for c in small})
try:
    ts.prepare(); order = []
    while ts.is_active():
        ready = sorted(ts.get_ready(), key=lambda t: rank[next(c for c in small if c["title"] == t)["priority"]])
        order += ready; ts.done(*ready)
    print("   ", " -> ".join(order))
except CycleError as e:
    print("   cycle:", e.args[1])
bad = {"title": "Loop A", "depends": ["Loop B"]}, {"title": "Loop B", "depends": ["Loop A"]}
try: TopologicalSorter({c["title"]: c["depends"] for c in bad}).prepare()
except CycleError as e: print("   a two-card cycle is rejected:", " -> ".join(e.args[1]))

print("3. instance-free generalisation")
for c in small:
    text = c["story"]
    for surface in sorted(names, key=len, reverse=True):
        art = "an" if names[surface][0] in "AEIOU" else "a"
        text = re.sub(rf"(?<![\w-]){re.escape(surface)}(?![\w-])", f"{art} {names[surface]}", text)
    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "a date", text)
    left = re.findall(r"\b[A-Z][a-z]+day\b|\bStandard\b|\bGold\b", text)
    print(f"   [{c['title']}] {text}" + (f"   (still concrete: {left})" if left else ""))
