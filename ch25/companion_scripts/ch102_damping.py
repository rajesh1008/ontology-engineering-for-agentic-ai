"""Chapter 102, extra step: how much damping? Sweeps the DWPC exponent W for metapath CbGaD on Hetionet v1.0,
and prints one worked path with the degrees that DWPC divides by. Data as in ch102_hetionet.py."""
import bz2, collections, json, time
H = json.load(bz2.open("/workspace/data-hetionet/hetionet-v1.0.json.bz2"))
nodes = {(n["kind"], n["identifier"]): n for n in H["nodes"]}; ab = H["kind_to_abbrev"]
me = lambda e: ab[e["source_id"][0]] + ab[e["kind"]] + ab[e["target_id"][0]]
adj = collections.defaultdict(lambda: collections.defaultdict(set))
for e in H["edges"]:
    m = me(e)
    if m in ("CbG", "DaG", "CtD"):
        s, t = tuple(e["source_id"]), tuple(e["target_id"]); adj[m][s].add(t); adj[m + "^"][t].add(s)
deg = lambda m, n: len(adj[m].get(n, ()))
compounds = [k for k in nodes if k[0] == "Compound"]
name = lambda k: nodes[k]["name"]

def run(disease, Ws, show_path_for=None):
    dis = next(k for k, n in nodes.items() if k[0] == "Disease" and n["name"] == disease)
    treats = adj["CtD^"][dis]; neg = [c for c in compounds if c not in treats]
    P = {}
    for c in compounds:
        ps = [(c, g) for g in adj["CbG"].get(c, ()) if dis in adj["DaG^"].get(g, ())]
        if ps: P[c] = ps
    print(f"\n{disease}: {len(treats)} known treatments, {len(P)} compounds with a CbGaD path")
    if show_path_for:
        c = next(k for k in compounds if name(k) == show_path_for)
        print(f"   worked paths for {show_path_for} (binds {deg('CbG', c)} genes; {disease} has {deg('DaG', dis)} genes):")
        for _, g in sorted(P[c], key=lambda x: name(x[1])):
            d = [deg("CbG", c), deg("CbG^", g), deg("DaG^", g), deg("DaG", dis)]
            print(f"      {show_path_for} -binds-> {name(g)} -associates-> {disease}: degrees {d}, "
                  f"path-degree product at W=0.4 = {(d[0]*d[1]*d[2]*d[3]) ** -0.4:.4f}")
    for W in Ws:
        sc = {c: sum((deg("CbG", c) * deg("CbG^", g) * deg("DaG^", g) * deg("DaG", dis)) ** -W for _, g in ps) for c, ps in P.items()}
        wins = sum((sc.get(p, 0) > sc.get(n, 0)) + 0.5 * (sc.get(p, 0) == sc.get(n, 0)) for p in treats for n in neg)
        top = sorted(sc, key=lambda c: -sc[c])
        t10 = top[:10]; t25 = top[:25]
        print(f"   W={W:<4} AUROC {wins/(len(treats)*len(neg)):.3f}  known in top 10: {sum(c in treats for c in t10):2d}  "
              f"in top 25: {sum(c in treats for c in t25):2d}  mean genes bound by top 10: {sum(deg('CbG', c) for c in t10)/10:5.1f}  "
              f"top 3: {', '.join(name(c) + ('*' if c in treats else '') for c in top[:3])}")

Ws = [0, 0.2, 0.4, 0.5, 0.7, 1.0]
run("hypertension", Ws, show_path_for="Amiloride")
run("multiple sclerosis", Ws)
print("\n(* = a known treatment in Hetionet's CtD edges)")
