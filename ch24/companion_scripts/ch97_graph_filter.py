"""Chapter 97 lab: the official graph filter, without Neo4j.

Reimplements Lab 10's graph_filter (supersession walk + model applicability +
unknown-serial refusal) over the official pack in rdflib, and applies it to the
recorded Lab 10 top-3 lists. Saffron Appliances is fictional.

Run from code/lab-pack:

    .venv/bin/python labs/ch97_graph_filter.py
"""
from __future__ import annotations

import ast
import re
from collections import OrderedDict
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS

ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
OUT = ROOT / "outputs" / "ch97_graph_filter.txt"

# Lab 10 questions: (question, serial or None, expected bulletin)
QS = [
    ("My fridge is warm since we moved house last night", "FL340-2291", "SB-15"),
    ("There is ice building up on the back wall inside the fridge", None, "SB-06"),
    ("The washing machine makes a grinding noise when it empties", "AW7-9159", "SB-02"),
    ("The washing machine makes a grinding noise when it empties", "AW9-7737", "SB-13"),
    ("The burner on my hob clicks but will not light", "SN-441", "SB-11"),
    ("My oven will not light", None, "SB-12"),
    ("The air conditioner is blowing warm air", None, "SB-04"),
    ("Plates are still wet at the end of the cycle", None, "SB-07"),
    ("The door of the washer stays locked after the programme", None, "SB-05"),
    ("I can smell gas in the kitchen", "SN-441", "SB-08"),
    ("Fridge stopped cooling after the electricity went off", "FL340-2291", "SB-01"),
    ("Who pays if gas work is needed on a Standard plan?", None, "SB-09"),
]


def load_pack() -> Graph:
    g = Graph()
    g.parse(ROOT / "pack/saffron-core.ttl")
    g.parse(ROOT / "pack/data.ttl")
    g.parse(ROOT / "pack/bulletins.ttl")
    return g


def bulletin_by_name(g: Graph, name: str) -> URIRef | None:
    for s, _p, _o in g.triples((None, SAF.name, Literal(name))):
        return s
    # also try SB_11 style local names
    cand = URIRef(str(SAF) + name.replace("-", "_"))
    if (cand, SAF.name, Literal(name)) in g or (cand, None, None) in g:
        return cand
    return None


def live_bulletin(g: Graph, b: URIRef, hops: int = 5) -> URIRef:
    """Follow dcterms:isReplacedBy until a current bulletin, or keep b."""
    seen = set()
    cur = b
    for _ in range(hops):
        if cur in seen:
            break
        seen.add(cur)
        nxt = list(g.objects(cur, DCTERMS.isReplacedBy))
        if not nxt:
            break
        cur = nxt[0]
    return cur


def status_of(g: Graph, b: URIRef) -> str:
    vals = list(g.objects(b, SAF.status))
    return str(vals[0]) if vals else ""


def name_of(g: Graph, b: URIRef) -> str:
    vals = list(g.objects(b, SAF.name))
    return str(vals[0]) if vals else b.split("#")[-1].replace("_", "-")


def appliance_by_serial(g: Graph, serial: str) -> URIRef | None:
    for s, _p, _o in g.triples((None, SAF.serialNumber, Literal(serial))):
        return s
    return None


def model_of(g: Graph, appliance: URIRef) -> URIRef | None:
    mods = list(g.objects(appliance, SAF.ofModel))
    return mods[0] if mods else None


def applies_models(g: Graph, bulletin: URIRef) -> list[URIRef]:
    return list(g.objects(bulletin, SAF.appliesToModel))


class UnknownSerial(ValueError):
    pass


def graph_filter(g: Graph, ids: list[str], serial: str | None) -> list[str]:
    """Official filter: refuse unknown serials; swap superseded; keep model-applicable or model-free."""
    if serial and appliance_by_serial(g, serial) is None:
        raise UnknownSerial(f"UNKNOWN_SERIAL {serial}: refusing to answer without the model filter")
    model = None
    if serial:
        app = appliance_by_serial(g, serial)
        model = model_of(g, app) if app is not None else None
    out: list[str] = []
    for bid in ids:
        b = bulletin_by_name(g, bid)
        if b is None:
            continue
        live = live_bulletin(g, b)
        if status_of(g, live) and status_of(g, live) != "current":
            # no current successor — drop
            continue
        models = applies_models(g, live)
        if model is not None and models and model not in models:
            continue
        nid = name_of(g, live)
        if nid not in out:
            out.append(nid)
    return out


def is_bad(g: Graph, bid: str, serial: str | None) -> bool:
    b = bulletin_by_name(g, bid)
    if b is None:
        return True
    if status_of(g, b) == "superseded":
        return True
    if not serial:
        return False
    app = appliance_by_serial(g, serial)
    if app is None:
        return True
    model = model_of(g, app)
    models = applies_models(g, b)
    if models and model not in models:
        return True
    return False


def parse_lab10(path: Path) -> list[dict]:
    text = path.read_text()
    rows = []
    # two-line records
    pat = re.compile(
        r"\[(SB-\d+)\] '(.*?)' serial=(\S+)\n\s+"
        r"vector=(?P<vector>\[[^\]]*\])(?P<vb>!?)  "
        r"fulltext=(?P<fulltext>\[[^\]]*\])(?P<fb>!?)  "
        r"hybrid=(?P<hybrid>\[[^\]]*\])(?P<hb>!?)  "
        r"hybrid\+graph=(?P<graph>\[[^\]]*\])(?P<gb>!?)",
        re.S,
    )
    for m in pat.finditer(text):
        rec = {
            "want": m.group(1),
            "q": m.group(2),
            "serial": None if m.group(3) == "None" else m.group(3),
        }
        for key in ("vector", "fulltext", "hybrid", "graph"):
            rec[key] = ast.literal_eval(m.group(key) if key != "graph" else m.group("graph"))
        rows.append(rec)
    return rows


def main() -> None:
    g = Graph()
    g.parse(ROOT / "pack/saffron-core.ttl")
    g.parse(ROOT / "pack/data.ttl")
    g.parse(ROOT / "pack/bulletins.ttl")
    lines: list[str] = []
    def P(s=""):
        print(s); lines.append(s)

    P("ch97_graph_filter — official graph filter in rdflib, no Neo4j")
    P(f"pack triples: {len(g)}")
    # pack audit
    serials = sorted({str(o) for o in g.objects(None, SAF.serialNumber)})
    P(f"official serials in pack: {len(serials)}")
    for probe in ("FL-2291", "FL340-2291", "SN-441", "AW9-4410"):
        hit = appliance_by_serial(g, probe)
        P(f"  bind {probe!r}: {'FOUND '+str(hit).split('#')[-1] if hit else 'UNKNOWN_SERIAL'}")

    bulletins = sorted(g.subjects(None, None))  # collect by name
    names = []
    for s, o in g.subject_objects(SAF.name):
        if str(o).startswith("SB-"):
            names.append((str(o), s))
    names = sorted(set(names))
    free = [n for n, s in names if not applies_models(g, s)]
    superseded = [n for n, s in names if status_of(g, s) == "superseded"]
    replaced = list(g.subject_objects(DCTERMS.isReplacedBy))
    P(f"bulletins: {len(names)}; model-free (no appliesToModel): {free}")
    P(f"superseded: {superseded}; isReplacedBy edges: {len(replaced)}")
    for s, o in replaced:
        P(f"  {name_of(g,s)} -isReplacedBy-> {name_of(g,o)}")

    lab10 = ROOT / "outputs" / "lab10_hybrid.txt"
    rows = parse_lab10(lab10)
    P(f"\nparsed Lab 10 recorded lists: {len(rows)} questions from {lab10.name}")
    if len(rows) != 12:
        P(f"WARNING: expected 12 recorded questions, got {len(rows)}")

    agree = 0
    disagree = []
    P("\nPortable filter applied to recorded hybrid lists, vs recorded hybrid+graph:")
    for rec, (qt, serial, want) in zip(rows, QS):
        # prefer serial from recorded line
        serial = rec["serial"]
        try:
            portable = graph_filter(g, rec["hybrid"], serial)[:5]
        except UnknownSerial as e:
            portable = [f"REFUSED:{e}"]
        neo = rec["graph"]
        match = portable[: len(neo)] == neo or portable == neo
        # compare as lists of ids (portable may be longer or shorter)
        match = portable == neo
        mark = "AGREE" if match else "DISAGREE"
        if match:
            agree += 1
        else:
            disagree.append((want, serial, rec["hybrid"], neo, portable))
        P(f"  [{want}] serial={serial} hybrid={rec['hybrid']} neo={neo} rdflib={portable} {mark}")
    P(f"agreement: {agree}/{len(rows)}")
    for d in disagree:
        P(f"  disagree detail: want={d[0]} serial={d[1]} hybrid={d[2]} neo={d[3]} rdflib={d[4]}")

    P("\nbad@3 on recorded lists, and after the portable official filter:")
    P(f"{'method':<16} {'bad@3 raw':>9} {'bad@3 after filter':>18}  notes")
    for method in ("vector", "fulltext", "hybrid"):
        raw = 0
        after = 0
        refusals = 0
        for rec in rows:
            serial = rec["serial"]
            ids = rec[method]
            raw += any(is_bad(g, i, serial) for i in ids[:3])
            try:
                filtered = graph_filter(g, ids, serial)
            except UnknownSerial:
                refusals += 1
                continue
            after += any(is_bad(g, i, serial) for i in filtered[:3])
        P(f"{method:<16} {raw:>9} {after:>18}  unknown-serial refusals={refusals}")
    # recorded hybrid+graph
    raw_g = sum(any(is_bad(g, i, rec["serial"]) for i in rec["graph"][:3]) for rec in rows)
    P(f"{'hybrid+graph':<16} {raw_g:>9} {'(recorded Neo4j)':>18}")

    P("\nTeaching-string probe (not a Lab 10 question): bind FL-2291, used in earlier teaching chapters")
    try:
        graph_filter(g, ["SB-15", "SB-01", "SB-06"], "FL-2291")
        P("  unexpected: FL-2291 bound")
    except UnknownSerial as e:
        P(f"  {e}")
        alt = appliance_by_serial(g, "FL340-2291")
        P(f"  official pack serial for the FrostLine 340 teaching unit is FL340-2291 ({str(alt).split('#')[-1]})")

    P("\nUnknown serial already used in Lab 10, confirmed in rdflib:")
    try:
        graph_filter(g, ["SB-13", "SB-05", "SB-02"], "AW9-4410")
        P("  unexpected: AW9-4410 bound")
    except UnknownSerial as e:
        P(f"  {e}")

    OUT.write_text("\n".join(lines) + "\n")
    P(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
