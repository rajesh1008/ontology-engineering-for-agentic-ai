"""Chapter 102: metapaths and degree-weighted path counts (DWPC) on the real Hetionet v1.0.
Data: https://github.com/hetio/hetionet (hetionet-v1.0.json.bz2, downloaded to /workspace/data-hetionet)."""
import bz2, collections, json, sys, time

PATH = "/workspace/data-hetionet/hetionet-v1.0.json.bz2"
DISEASE = sys.argv[1] if len(sys.argv) > 1 else "multiple sclerosis"
W = 0.4                                                     # damping exponent, as in Negro et al.'s listing 4.17
t0 = time.time(); H = json.load(bz2.open(PATH))
nodes = {(n["kind"], n["identifier"]): n for n in H["nodes"]}
ab = H["kind_to_abbrev"]
def metaedge(e): return ab[e["source_id"][0]] + ab[e["kind"]] + ab[e["target_id"][0]]
print(f"Step 1 - loaded {len(nodes):,} nodes, {len(H['edges']):,} edges in {round(time.time() - t0)} s")
print(f"   metagraph: {len(H['metanode_kinds'])} node types, {len(H['metaedge_tuples'])} edge types")

count = collections.Counter(metaedge(e) for e in H["edges"])
prefix = collections.defaultdict(collections.Counter)
for (k, i), n in nodes.items(): prefix[k][str(i).split(":")[0] if ":" in str(i) else "numeric (Entrez Gene)" if k == "Gene" else str(i)[:2]] += 1
print("\nStep 2 - identifiers come from ontologies and registries:")
for k in ["Disease", "Compound", "Gene", "Anatomy", "Biological Process", "Side Effect", "Symptom", "Pharmacologic Class"]:
    print(f"   {k:20} {dict(prefix[k].most_common(2))}")
print("   edges per type (selected):", {m: count[m] for m in ["CtD", "CpD", "CbG", "DaG", "CrC", "DrD", "GpBP", "GiG"]})

src = collections.defaultdict(collections.Counter)
for e in H["edges"]:
    m = metaedge(e)
    if m in ("CtD", "DaG", "CbG"):
        s = e["data"].get("source") or ",".join(e["data"].get("sources", []))
        src[m][s] += 1
print("\nStep 3 - where edges come from (top sources):")
for m in ("CtD", "DaG", "CbG"): print(f"   {m}: {dict(src[m].most_common(4))}")
lic = collections.Counter(n["data"].get("license", "(none recorded)") for n in nodes.values())
print("   node licences:", dict(lic.most_common(6)))

# ---------- adjacency for the metaedges we need (undirected for 'both')
adj = collections.defaultdict(lambda: collections.defaultdict(set))
for e in H["edges"]:
    m = metaedge(e); s, t = tuple(e["source_id"]), tuple(e["target_id"])
    if m in ("CbG", "DaG", "CtD", "CrC", "DrD", "CpD"):
        adj[m][s].add(t); adj[m + "^"][t].add(s)
deg = lambda m, n: len(adj[m].get(n, ()))
dis = next(k for k, n in nodes.items() if k[0] == "Disease" and n["name"] == DISEASE)
treats = adj["CtD^"][dis]; palliates = adj["CpD^"][dis]
print(f"\nStep 4 - {DISEASE} ({dis[1]}): {len(treats)} compounds treat it, {len(palliates)} palliate it, "
      f"{len(adj['DaG'][dis])} associated genes")

def paths(metapath, c):
    """All (node list, metaedge list) paths for metapath from compound c to the disease."""
    out = [([c], [])]
    for m in metapath:
        out = [(p + [n], ms + [m]) for p, ms in out for n in adj[m].get(p[-1], ())]
    return [(p, ms) for p, ms in out if p[-1] == dis]

def pdp(p, ms):                                              # path-degree product
    v = 1.0
    for a, b, m in zip(p, p[1:], ms):
        rev = m[:-1] if m.endswith("^") else m + "^"
        v *= deg(m, a) ** -W * deg(rev, b) ** -W
    return v

# metapaths, written as sequences of directed metaedges from the compound's side
METAPATHS = {"CbGaD": ["CbG", "DaG^"], "CrCtD": ["CrC", "CtD"], "CtDrD": ["CtD", "DrD"]}
compounds = [k for k in nodes if k[0] == "Compound"]
for name, mp in METAPATHS.items():
    rows = []
    for c in compounds:
        ps = paths(mp, c)
        if name == "CrCtD": ps = [(p, ms) for p, ms in ps if p[1] != c]
        if name == "CtDrD": ps = [(p, ms) for p, ms in ps if p[1] != dis]   # do not use the answer itself
        if ps: rows.append((c, len(ps), sum(pdp(p, ms) for p, ms in ps)))
    def auroc(key):
        # every known treatment counts; one with no path scores 0 and ties with negatives that also have none
        neg = [c for c in compounds if c not in treats]
        sc = {r[0]: key(r) for r in rows}
        wins = sum((sc.get(p, 0) > sc.get(n, 0)) + 0.5 * (sc.get(p, 0) == sc.get(n, 0)) for p in treats for n in neg)
        return wins / (len(treats) * len(neg)) if treats else float("nan")
    print(f"\nStep 5 - metapath {name}: {len(rows)} compounds have at least one path;"
          f" AUROC for known treatments  PC {auroc(lambda r: r[1]):.2f}  DWPC {auroc(lambda r: r[2]):.2f}")
    for label, key in (("by PC  ", lambda r: -r[1]), ("by DWPC", lambda r: -r[2])):
        top = sorted(rows, key=key)[:6]
        print(f"   top 6 {label}: " + "; ".join(
            f"{nodes[c]['name']}{' [treats]' if c in treats else ' [palliates]' if c in palliates else ''}"
            f" ({n} paths, DWPC {d:.3f}, binds {deg('CbG', c)} genes)" if name == "CbGaD" else
            f"{nodes[c]['name']}{' [treats]' if c in treats else ' [palliates]' if c in palliates else ''} ({n}, {d:.3f})"
            for c, n, d in top))
    known = sorted(treats, key=lambda c: nodes[c]["name"])
    have = {r[0]: r for r in rows}
    print(f"   known treatments with a path: {sum(c in have for c in known)}/{len(known)}  "
          + ", ".join(f"{nodes[c]['name']}" + (f" ({have[c][2]:.3f})" if c in have else "") for c in known))
print(f"\n({round(time.time() - t0)} s)")
