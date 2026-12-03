"""Chapter 111 lab: the service-bulletin grant as a tool, checked against the pack.
Saffron is fictional. Run from code/lab-pack:  python labs/ch111_fetch_bulletin.py
"""
from pathlib import Path
from rdflib import Graph, Namespace, Literal

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
G = Graph()
for f in ("saffron-core.ttl", "data.ttl", "bulletins.ttl"): G.parse(ROOT / "pack" / f)
short = lambda u: str(u).split("#")[-1]

def fetch_bulletin(bulletin_id, caller, purpose):
    if not bulletin_id.startswith("SB-") or "/" in bulletin_id:
        return "REFUSED", "not an official bulletin identifier (raw paths are not accepted)"
    b = G.value(None, SAF.name, Literal(bulletin_id))
    if b is None or G.value(b, SAF.docPath) is None:
        return "REFUSED", "no such bulletin"
    if purpose != "servicing":
        return "REFUSED", f"purpose {purpose!r} is not granted for bulletins"
    if str(G.value(b, SAF.status)) != "current":
        return "REFUSED", f"{bulletin_id} is {G.value(b, SAF.status)}; fetch its replacement instead"
    models = set(G.objects(b, SAF.appliesToModel)); mine = set(G.objects(caller, SAF.certifiedFor))
    if models and not models & mine:
        return "REFUSED", f"{G.value(caller, SAF.name)} is not certified for {sorted(short(m) for m in models)}"
    path = ROOT / "pack" / str(G.value(b, SAF.docPath))
    if not path.exists(): return "ERROR", f"granted, but docPath {path.name} is missing: a broken published interface"
    return "ALLOWED", f"{path.relative_to(ROOT)} ({len(path.read_text().split())} words)"

print("1. Every bulletin's docPath resolves to a file?")
bs = sorted(G.subjects(SAF.docPath, None), key=lambda b: str(G.value(b, SAF.name)))
missing = [str(G.value(b, SAF.name)) for b in bs if not (ROOT / "pack" / str(G.value(b, SAF.docPath))).exists()]
print(f"   {len(bs)} bulletins with docPath; missing files: {missing or 'none'}")
print("\n2. Calls")
calls = [("SB-11", SAF.tech_dev, "servicing"), ("SB-03", SAF.tech_dev, "servicing"), ("SB-12", SAF.tech_dev, "servicing"),
         ("SB-14", SAF.tech_dev, "servicing"), ("SB-02", SAF.tech_dev, "servicing"), ("SB-11", SAF.tech_dev, "marketing"), ("docs/SB-11.md", SAF.tech_dev, "servicing")]
for bid, who, pur in calls:
    v, why = fetch_bulletin(bid, who, pur)
    print(f"   fetch_bulletin({bid!r}, {G.value(who, SAF.name)}, {pur!r}) -> {v}: {why}")
print(f"\n   Dev Malhotra is certified for: {sorted(short(m) for m in G.objects(SAF.tech_dev, SAF.certifiedFor))}")
