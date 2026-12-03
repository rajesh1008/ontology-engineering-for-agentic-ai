"""Chapter 98 lab: reviewed front matter versus the official bulletin graph.

Lab 11 measured extraction against front-matter gold. This script asks whether
that gold agrees with the official RDF pack, and whether Lab 11's extracted
terms collide with official individuals under the wrong kind. Saffron is fictional.

Run from code/lab-pack:

    .venv/bin/python labs/ch98_gold_vs_graph.py
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import yaml
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
OUT = ROOT / "outputs" / "ch98_gold_vs_graph.txt"


def load_pack() -> Graph:
    g = Graph()
    g.parse(ROOT / "pack/saffron-core.ttl")
    g.parse(ROOT / "pack/data.ttl")
    g.parse(ROOT / "pack/bulletins.ttl")
    return g


def bulletin(g: Graph, name: str) -> URIRef | None:
    for s, _p, _o in g.triples((None, SAF.name, Literal(name))):
        return s
    return None


def local(term) -> str:
    s = str(term)
    if "#" in s:
        return s.rsplit("#", 1)[1]
    return s.rsplit("/", 1)[-1]


def norm_part(x: str) -> str:
    return x.replace("_", "-")


def front_matter(path: Path) -> dict:
    text = path.read_text()
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    return yaml.safe_load(parts[1]) or {}


def main() -> None:
    g = load_pack()
    lines: list[str] = []
    def P(s=""):
        print(s); lines.append(s)

    P("ch98_gold_vs_graph — reviewed front matter vs official bulletin graph")
    P(f"pack triples: {len(g)}")

    docs = sorted((ROOT / "pack/docs").glob("SB-*.md"))
    P(f"bulletin documents: {len(docs)}")

    rows = []
    field_agree = {"models": [0, 0], "faults": [0, 0], "parts": [0, 0], "supersedes": [0, 0]}
    mismatches = []
    missing_graph = []
    for path in docs:
        fm = front_matter(path)
        name = fm.get("id") or path.stem
        b = bulletin(g, name)
        if b is None:
            missing_graph.append(name)
            P(f"  {name}: front matter exists, no ServiceBulletin in the graph")
            continue
        g_models = sorted(local(m) for m in g.objects(b, SAF.appliesToModel))
        g_faults = sorted(local(m) for m in g.objects(b, SAF.addressesFault))
        g_parts = sorted(norm_part(local(m)) for m in g.objects(b, SAF.recommendsPart))
        # Front-matter "supersedes" is the successor's claim (dcterms:replaces).
        g_super = sorted(local(m).replace("_", "-") for m in g.objects(b, DCTERMS.replaces))
        # front matter supersedes is a single id or list
        raw_sup = fm.get("supersedes") or []
        if raw_sup and not isinstance(raw_sup, list):
            raw_sup = [raw_sup]
        f_models = sorted(fm.get("models") or [])
        f_faults = sorted(fm.get("faults") or [])
        f_parts = sorted(norm_part(str(p)) for p in (fm.get("parts") or []))
        f_super = sorted(str(x).replace("_", "-") for x in raw_sup)
        rec = dict(name=name, f_models=f_models, g_models=g_models,
                   f_faults=f_faults, g_faults=g_faults,
                   f_parts=f_parts, g_parts=g_parts,
                   f_super=f_super, g_super=g_super)
        rows.append(rec)
        for field, fv, gv in (
            ("models", f_models, g_models),
            ("faults", f_faults, g_faults),
            ("parts", f_parts, g_parts),
            ("supersedes", f_super, g_super),
        ):
            field_agree[field][1] += 1
            if fv == gv:
                field_agree[field][0] += 1
            else:
                mismatches.append((name, field, fv, gv))

    P("\nAgreement of reviewed front matter with the official RDF bulletin:")
    for field, (ok, n) in field_agree.items():
        P(f"  {field:<12} {ok}/{n}")
    P(f"documents with no graph bulletin: {missing_graph or 'none'}")

    P("Inverse check: predecessor isReplacedBy vs successor front-matter supersedes:")
    for s, o in g.subject_objects(DCTERMS.isReplacedBy):
        pred = next((str(x) for x in g.objects(s, SAF.name)), local(s).replace("_", "-"))
        succ = next((str(x) for x in g.objects(o, SAF.name)), local(o).replace("_", "-"))
        fm_succ = next((r["f_super"] for r in rows if r["name"] == succ), None)
        ok = pred in (fm_succ or [])
        P(f"  graph {pred} isReplacedBy {succ}; {succ} front supersedes={fm_succ} {'ALIGN' if ok else 'GAP'}")

    if mismatches:
        P("mismatches:")
        for name, field, fv, gv in mismatches:
            P(f"  {name} {field}: front={fv} graph={gv}")
    else:
        P("no field mismatches on models, faults, parts, or supersedes")

    # Lab 11 extraction disagreements were against front matter; confirm against the graph
    P("\nLab 11 model/fault/part extraction errors, checked against the official graph (not only front matter):")
    extract = {
        "models": {
            "SB-02": ( [], ["AquaWave9"] ),
            "SB-05": ( [], ["AquaWave9"] ),
            "SB-09": ( ["FrostLine520"], ["GH200"] ),
            "SB-11": ( ["AquaWave7"], ["GH200"] ),
        },
        "faults": {
            "SB-16": ( [], ["A15"] ),
        },
        "parts": {
            "SB-12": ( ["P-IG-200"], [] ),
            "SB-14": ( ["P-TC-200"], [] ),
            "SB-15": ( ["P-DF-12"], [] ),
        },
    }
    # + added, - missed, relative to front matter in lab11 output
    still = 0
    for field, items in extract.items():
        key = {"models": ("g_models",), "faults": ("g_faults",), "parts": ("g_parts",)}[field][0]
        for bid, (added, missed) in items.items():
            rec = next(r for r in rows if r["name"] == bid)
            graph_set = set(rec[key])
            # If the extractor missed X, is X actually in the graph?
            missed_in_graph = [m for m in missed if m in graph_set or norm_part(m) in graph_set]
            added_not_in_graph = [a for a in added if a not in graph_set and norm_part(a) not in graph_set]
            P(f"  {bid} {field}: missed {missed} (in graph: {missed_in_graph}); added {added} (not in graph: {added_not_in_graph})")
            if missed_in_graph or added_not_in_graph:
                still += 1
    P(f"Lab 11 extraction disagreements that remain disagreements with the official graph: {still}")

    # Official individuals extracted as the wrong kind in Lab 11 Step 4
    P("\nLab 11 staged terms that collide with official individuals, under a wrong kind:")
    # from lab11_extract.txt
    staged = [
        ("Gold", "symptom", "SB-09", "official plan name"),
        ("Standard", "symptom", "SB-09", "official plan name"),
        ("certified", "symptom", "SB-10", "certification status, not a symptom"),
        ("refused", "symptom", "SB-10", "booking outcome, not a symptom"),
        ("supervisor", "symptom", "SB-10", "role, not a symptom"),
        ("G03", "other", "SB-12", "official fault code"),
        ("igniter", "component", "SB-03 SB-11", "component word; official part is P-IG-200"),
    ]
    # confirm Gold / Standard exist as plan values
    plans = {str(o) for o in g.objects(None, SAF.plan)}
    P(f"  official plan literals in the pack: {sorted(plans)}")
    for term, kind, src, note in staged:
        P(f"  {term!r} extracted as {kind} from {src} — {note}")

    # definitions of the two terms Lab 11 promoted
    P("\nPromoted 0.5.0 concepts (from Lab 11 review) and whether the current loaded pack defines them:")
    # The default pack may be 0.4.0 core; be honest about what is loaded
    from rdflib.namespace import SKOS, RDFS
    for label in ("Rinse aid", "RinseAid", "Sealed system", "SealedSystem"):
        hits = []
        for s, o in g.subject_objects(SKOS.prefLabel):
            if label.lower() in str(o).lower() or label.lower() in local(s).lower():
                hits.append((local(s), "prefLabel", o))
        for s, o in g.subject_objects(RDFS.label):
            if label.lower() in str(o).lower():
                hits.append((local(s), "rdfs:label", o))
        P(f"  {label!r}: {hits or 'not in the loaded pack'}")
    # version of core
    # count triples already printed; also look at owl:versionInfo
    from rdflib.namespace import OWL
    versions = list(g.objects(None, OWL.versionInfo))
    P(f"owl:versionInfo on loaded graph: {versions or 'none'}")
    core = Graph(); core.parse(ROOT / "pack/saffron-core.ttl")
    P(f"saffron-core.ttl triples: {len(core)} (Lab 11 reported 298 -> 316 at 0.5.0 after the reviewed patch)")

    OUT.write_text("\n".join(lines) + "\n")
    P(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
