"""Chapter 83 worked example: a System Entity Structure (SES) for Saffron's appliance descriptions, written in
Zeigler and Hammonds' natural-language sentences, checked against the SES axioms, and pruned under a pragmatic
frame into the slice one agent may see.  Run from code/lab-pack:  python labs/ch83_ses.py"""
import re, json, collections

def parse(path):
    """Return aspects[entity] -> {aspectName: [children]}, specs[entity] -> {specName: [choices]}, vars[entity] -> [names]."""
    aspects, specs, vars_ = collections.defaultdict(dict), collections.defaultdict(dict), collections.defaultdict(list)
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("#"): continue
        s = s.rstrip("!")
        items = lambda t: [x.strip() for x in re.split(r",\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+", t) if x.strip()]
        if m := re.match(r"(?:From the (\w+) perspective, )?(\w+) is made of (.+)", s):
            persp, ent, rest = m.groups(); aspects[ent].setdefault(f"{ent}-{persp}Dec" if persp else f"{ent}-Dec", []).extend(items(rest))
        elif m := re.match(r"(\w+) can be (.+) in (\w+)", s):
            ent, rest, name = m.groups(); specs[ent][f"{ent}-{name}Spec"] = items(rest)
        elif m := re.match(r"(?:From the (\w+) perspective, )?(\w+) has (.+)", s):
            persp, ent, rest = m.groups(); vars_[ent].append((persp, items(rest)))
    return aspects, specs, vars_

def check(aspects, specs, vars_):
    problems = []
    for ent, asp in aspects.items():                        # valid brothers: no two children of one node share a label
        for a, kids in asp.items():
            for k, n in collections.Counter(kids).items():
                if n > 1: problems.append(f"valid brothers: '{k}' appears {n} times under aspect {a}")
    def walk(ent, path):                                    # strict hierarchy: no label twice down any path
        if ent in path: problems.append(f"strict hierarchy: '{ent}' recurs on path {' > '.join(path + [ent])}"); return
        for kids in aspects.get(ent, {}).values():
            for k in kids: walk(k, path + [ent])
    for r in sorted(aspects): walk(r, [])
    for ent, vs in vars_.items():                           # uniformity: one label, one set of variables
        if len({tuple(sorted(v)) for _, v in vs}) > 1:
            problems.append(f"uniformity: '{ent}' has different variables in different places: {[(p or '-', v) for p, v in vs]}")
    return sorted(set(problems))

def prune(ent, aspects, specs, vars_, frame, depth=0, out=None):
    """Choose one aspect per entity and one entity per specialization, as the frame says; return the pruned tree."""
    node = {"entity": ent}
    vs = [v for _, vv in vars_.get(ent, []) for v in vv]
    if vs: node["variables"] = vs
    for sname, choices in specs.get(ent, {}).items():
        pick = frame["specialize"][sname]; node[sname] = pick
        for k in aspects.get(pick, {}).values():
            node.setdefault("parts", []).extend(prune(c, aspects, specs, vars_, frame) for c in k)
    asp = aspects.get(ent, {})
    if asp:
        chosen = frame["aspect"].get(ent, next(iter(asp)))
        node["aspect"] = chosen
        node.setdefault("parts", []).extend(prune(c, aspects, specs, vars_, frame) for c in asp[chosen])
    return node

def leaves(n): return n.get("variables", []) + [v for p in n.get("parts", []) for v in leaves(p)]

A, S, V = parse("labs/ch83/appliance.ses.txt")
print("1. The family (unpruned)")
for e, asp in A.items():
    for a, kids in asp.items(): print(f"   {e:<15} aspect {a:<28} -> {', '.join(kids)}")
for e, sp in S.items():
    for s, ch in sp.items(): print(f"   {e:<15} specialization {s:<20} -> {' | '.join(ch)}")
allvars = sorted({v for vs in V.values() for _, vv in vs for v in vv})
print(f"   variables across the whole family: {len(allvars)}")
print("\n2. Axiom check on the family:", check(A, S, V) or "no violations")
B = parse("labs/ch83/bad.ses.txt")
print("   Axiom check on labs/ch83/bad.ses.txt:")
for p in check(*B): print("    -", p)

print("\n3. Pruning under pragmatic frames")
frames = {
  "book a visit (booking agent)": {"aspect": {"Appliance": "Appliance-serviceDec", "Coverage": "Coverage-policyDec"},
                                    "specialize": {"Appliance-categorySpec": "gasHob"}},
  "quote a repair (parts desk)":  {"aspect": {"Appliance": "Appliance-partsDec"}, "specialize": {"Appliance-categorySpec": "washer"}},
}
for name, fr in frames.items():
    t = prune("Appliance", A, S, V, fr); lv = leaves(t)
    print(f"   frame '{name}': {len(lv)} of {len(allvars)} variables -> {', '.join(lv)}")
    hidden = sorted(set(allvars) - set(lv))
    print(f"      not visible to this frame: {', '.join(hidden)}")
    if name.startswith("book"):
        json.dump(t, open("labs/ch83/pruned-booking.json", "w"), indent=1)

print("\n4. Constrained pruning: rules the pruner must obey")
rules = [("gasHob chosen in category", lambda t: "certificationRequired" in leaves(t), "GasSafety (with certificationRequired) must be in the slice"),
         ("booking frame", lambda t: "margin" not in leaves(t) and "unitCost" not in leaves(t), "no cost or margin data in a customer-facing slice")]
bad = {"aspect": {"Appliance": "Appliance-commercialDec"}, "specialize": {"Appliance-categorySpec": "gasHob"}}
for label, fr in [("booking frame as designed", frames["book a visit (booking agent)"]), ("booking frame pointed at the commercial aspect", bad)]:
    t = prune("Appliance", A, S, V, fr)
    res = [(why, ok(t)) for _, ok, why in rules]
    print(f"   {label}: " + "; ".join(f"{'ok' if r else 'VIOLATED'}: {why}" for why, r in res))
