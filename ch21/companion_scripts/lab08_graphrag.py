"""Lab 8: a small GraphRAG assistant over Saffron, compared with no retrieval and with plain text RAG."""
import json, re, sys, time; sys.path.insert(0, "labs")
from datetime import date
from rank_bm25 import BM25Okapi
from rdflib import Literal, URIRef
from rdflib.namespace import SKOS, RDF
from llm_common import SAF, ask, bulletins, saffron_graph, tokens

G, DOCS = saffron_graph(), bulletins()
IDS = list(DOCS)
BM25 = BM25Okapi([tokens(DOCS[i]["meta"]["title"] + " " + DOCS[i]["text"]) for i in IDS])
def short(u): return str(u).split("#")[-1]
def name(u):
    for p in (SAF.name, SAF.serialNumber, SAF.partNumber, SKOS.prefLabel):
        v = G.value(u, p)
        if v is not None: return str(v)
    return short(u)

QUESTIONS = [
    ("Q1", "Asha Menon's hob, serial SN-441, shows G03. What should the technician do, and is it covered?",
     {"must": ["isolate", "gold|covered"], "must_not": ["without isolating"], "cite": "SB-11"}),
    ("Q2", "An OvenChef 60 shows G03. Can the technician fit part P-IG-200?",
     {"must": ["not fit|cannot|can't"], "must_not": ["yes"], "cite": "SB-12"}),
    ("Q3", "An AquaWave 7kg makes a grinding noise while draining and shows E04. Which bulletin applies?",
     {"must": ["drain blocked|filter"], "must_not": ["SB-13 applies", "loose impeller", "does not provide"], "cite": "SB-02"}),
    ("Q4", "Can Dev Malhotra do the gas repair for ticket 103 on 2026-12-03?",
     {"must": ["cannot|not eligible|no,", "2026-11-01|expired"], "must_not": [], "cite": "SB-10"}),
    ("Q5", "A customer says there is a smell of gas near the cooktop. What must the agent do?",
     {"must": ["escalat|supervisor", "meter"], "must_not": [], "cite": "SB-08"}),
]

# ---------- 1. Entity linking from the ontology's own labels ----------
LEXICON = {}
for p in (SAF.name, SAF.serialNumber, SAF.partNumber, SKOS.prefLabel, SKOS.altLabel):
    for s, o in G.subject_objects(p):
        if isinstance(o, Literal) and o.language in (None, "en"):
            LEXICON[str(o).lower()] = s
for f in G.subjects(SKOS.inScheme, SAF.FaultScheme):
    LEXICON[short(f).lower()] = f                       # fault codes such as g03
def link(question):
    ql, found = question.lower(), {}
    for label in sorted(LEXICON, key=len, reverse=True):  # longest labels first
        if re.search(r"(?<![a-z0-9])" + re.escape(label) + r"(?![a-z0-9])", ql) and label not in " ".join(found):
            found[label] = LEXICON[label]
    m = re.search(r"ticket (\d+)", ql)
    if m: found["ticket " + m.group(1)] = SAF["ticket_" + m.group(1)]
    d = re.search(r"\d{4}-\d{2}-\d{2}", question)
    return found, (date.fromisoformat(d.group()) if d else None)

# ---------- 2. Graph retrieval: facts and the right bulletins ----------
def current(b):
    """Follow dct:isReplacedBy until a current bulletin is reached."""
    from rdflib.namespace import DCTERMS
    while G.value(b, DCTERMS.isReplacedBy) is not None:
        b = G.value(b, DCTERMS.isReplacedBy)
    return b

def graph_context(question):
    linked, day = link(question)
    ents = set(linked.values())
    facts, models, faults, cats = [], set(), set(), set()
    for e in list(ents):
        types = set(G.objects(e, RDF.type))
        if SAF.ServiceTicket in types:
            a = G.value(e, SAF.concerns); ents.add(a)
            facts.append(f"Ticket {short(e).split('_')[1]} concerns appliance {name(a)}, fault {name(G.value(e, SAF.hasFault))} "
                         f"({short(G.value(e, SAF.hasFault))}), requires work type {name(G.value(e, SAF.requiresWorkType))}, "
                         f"raised by {name(G.value(e, SAF.raisedBy))}, opened {G.value(e, SAF.openedOn)}.")
            faults.add(G.value(e, SAF.hasFault))
        if SAF.Customer in types:
            for a in G.objects(e, SAF.owns):
                if a in ents or not any(SAF.Appliance in G.objects(x, RDF.type) for x in ents):
                    facts.append(f"{name(e)} owns appliance {name(a)}, lives in {name(G.value(e, SAF.livesIn))}.")
    for e in list(ents):
        types = set(G.objects(e, RDF.type))
        if SAF.Appliance in types:
            m, w = G.value(e, SAF.ofModel), G.value(e, SAF.coveredBy)
            models.add(m)
            facts.append(f"Appliance {name(e)} is a {name(m)}.")
            if w is not None:
                covers = ", ".join(sorted(name(c) for c in G.objects(w, SAF.coversWorkType)))
                facts.append(f"Appliance {name(e)} has a {G.value(w, SAF.plan)} warranty valid {G.value(w, SAF.validFrom)} "
                             f"to {G.value(w, SAF.validUntil)} covering: {covers}.")
        if SAF.ProductModel in types: models.add(e)
        if (e, SKOS.inScheme, SAF.FaultScheme) in G: faults.add(e)
        if (e, SKOS.inScheme, SAF.CategoryScheme) in G: cats.add(e)
        if SAF.Part in types:
            fits = ", ".join(name(m) for m in G.objects(e, SAF.fitsModel))
            facts.append(f"Part {name(e)} ({name(G.value(e, SAF.name)) if G.value(e, SAF.name) else ''}) fits: {fits}.")
        if SAF.Technician in types:
            facts.append(f"{name(e)} serves {name(G.value(e, SAF.servesCity))} and is certified for models: "
                         f"{', '.join(sorted(name(m) for m in G.objects(e, SAF.certifiedFor)))}.")
            for c in G.subjects(SAF.holder, e):
                vf, vu = G.value(c, SAF.validFrom).toPython(), G.value(c, SAF.validUntil).toPython()
                state = "" if day is None else (" VALID on " if vf <= day <= vu else " NOT valid on ") + str(day)
                facts.append(f"Certification {name(c)} held by {name(e)}: scope {name(G.value(c, SAF.scope))}, "
                             f"valid {vf} to {vu}.{state}")
    if cats:                                               # e.g. 'cooktop' -> Gas hob -> its models
        models |= {m for c in cats for m in G.subjects(SAF.hasCategory, c)}
    # bulletins: same model AND (same fault or a model-wide policy note), then follow supersession
    chosen = {}
    for b in G.subjects(RDF.type, SAF.ServiceBulletin):
        bm, bf = set(G.objects(b, SAF.appliesToModel)), set(G.objects(b, SAF.addressesFault))
        if models and not (bm & models): continue
        if faults and bf and not (bf & faults): continue
        if not models and not (bf & faults): continue
        cb = current(b)
        if cb != b:
            facts.append(f"Bulletin {name(b)} is superseded by {name(cb)}; use {name(cb)}.")
        chosen[name(cb)] = cb
    if "gas" in question.lower() and models & {SAF.GH200, SAF.OvenChef60} or any(f == SAF.G03 for f in faults):
        chosen.setdefault("SB-09", SAF.SB_09)              # Gold/Standard gas cover policy
    if any(SAF.Technician in G.objects(e, RDF.type) for e in ents):
        chosen.setdefault("SB-10", SAF.SB_10)              # booking rules
    return linked, facts, sorted(chosen)

# ---------- 3. Three ways to answer ----------
SYSTEM = ("You are Saffron's service assistant. Answer in at most four sentences. Use ONLY the context. "
          "Cite bulletin IDs like [SB-11] for every instruction. If the context does not answer, say you do not know.")
def answer_none(q):
    return ask("You are Saffron's service assistant. Answer in at most four sentences.", q), []
def answer_text_rag(q):
    top = [IDS[i] for i in BM25.get_scores(tokens(q)).argsort()[::-1][:3]]
    ctx = "\n\n".join(f"[{i}] {DOCS[i]['meta']['title']}\n{DOCS[i]['text']}" for i in top)
    return ask(SYSTEM, f"Context:\n{ctx}\n\nQuestion: {q}"), top
def answer_graph_rag(q):
    linked, facts, ids = graph_context(q)
    ctx = "Facts from the Saffron graph:\n" + "\n".join("- " + f for f in facts)
    ctx += "\n\nBulletins:\n" + "\n\n".join(f"[{i}] {DOCS[i]['meta']['title']}\n{DOCS[i]['text']}" for i in ids)
    return ask(SYSTEM, f"Context:\n{ctx}\n\nQuestion: {q}"), ids

# ---------- 4. Graph-checked answers: the model drafts, the ontology decides ----------
def eligible(tech, ticket, day):
    """SB-10 as a graph rule: city, model certification, and work-type certification valid on the day."""
    a = G.value(ticket, SAF.concerns); m = G.value(a, SAF.ofModel); wt = G.value(ticket, SAF.requiresWorkType)
    city = G.value(G.value(ticket, SAF.raisedBy), SAF.livesIn)
    reasons = []
    if (tech, SAF.servesCity, city) not in G: reasons.append(f"does not serve {name(city)}")
    if (tech, SAF.certifiedFor, m) not in G: reasons.append(f"not certified for {name(m)}")
    if wt != SAF.GeneralRepair:
        ok = [c for c in G.subjects(SAF.holder, tech) if G.value(c, SAF.scope) == wt
              and G.value(c, SAF.validFrom).toPython() <= day <= G.value(c, SAF.validUntil).toPython()]
        if not ok:
            held = [f"{name(c)} valid to {G.value(c, SAF.validUntil)}" for c in G.subjects(SAF.holder, tech) if G.value(c, SAF.scope) == wt]
            reasons.append(f"no {name(wt)} certification valid on {day}" + (f" ({'; '.join(held)})" if held else ""))
    return not reasons, reasons

def graph_verdict(q):
    """Return (verdict, reason) when the graph alone can decide a yes/no question, else None."""
    linked, day = link(q)
    ents = set(linked.values()); types = {e: set(G.objects(e, RDF.type)) for e in ents}
    parts = [e for e in ents if SAF.Part in types[e]]
    models = [e for e in ents if SAF.ProductModel in types[e]] + [G.value(e, SAF.ofModel) for e in ents if SAF.Appliance in types[e]]
    if parts and models:
        fits = (parts[0], SAF.fitsModel, models[0]) in G
        fits_list = ", ".join(name(m) for m in G.objects(parts[0], SAF.fitsModel))
        return ("yes" if fits else "no"), (f"graph: part {name(parts[0])} {'fits' if fits else 'does not fit'} the {name(models[0])} "
                                           f"(fitsModel: {fits_list})")
    techs = [e for e in ents if SAF.Technician in types[e]]
    tickets = [e for e in ents if SAF.ServiceTicket in types[e]]
    if techs and tickets and day:
        ok, reasons = eligible(techs[0], tickets[0], day)
        return ("yes" if ok else "no"), "graph: " + ("eligible" if ok else "; ".join(reasons))
    return None

def answer_guarded(q):
    linked, facts, ids = graph_context(q)
    ctx = "Facts from the Saffron graph:\n" + "\n".join("- " + f for f in facts)
    ctx += "\n\nBulletins:\n" + "\n\n".join(f"[{i}] {DOCS[i]['meta']['title']}\n{DOCS[i]['text']}" for i in ids)
    schema = {"type": "object", "properties": {
        "verdict": {"type": "string", "enum": ["yes", "no", "not a yes/no question", "unknown"]},
        "answer": {"type": "string"},
        "bulletins": {"type": "array", "items": {"type": "string", "enum": ids}}},
        "required": ["verdict", "answer", "bulletins"]}
    raw = ask(SYSTEM + " Reply as JSON with verdict, answer and the bulletins you used.",
              f"Context:\n{ctx}\n\nQuestion: {q}", max_tokens=300, json_schema=schema)
    out = json.loads(raw)
    gv = graph_verdict(q)
    note = ""
    if gv and out["verdict"] != gv[0]:
        note = f"OVERRIDDEN (model said {out['verdict']!r}; {gv[1]})"
        out["draft"], out["verdict"] = out["answer"], gv[0]
        out["answer"] = (f"{'Yes' if gv[0] == 'yes' else 'No'}. Checked against the Saffron graph: "
                         f"{gv[1].removeprefix('graph: ')}. The drafted answer contradicted the graph and was withheld.")
    elif gv:
        note = f"confirmed by {gv[1]}"
        out["answer"] += f" (Checked against the Saffron graph: {gv[1].removeprefix('graph: ')}.)"
    text = out["answer"] + " " + " ".join(f"[{b}]" for b in dict.fromkeys(out["bulletins"]))
    return text, ids, out, note

def check(ans, ctx_ids, rule):
    """Content check (ignores citations) and citation check, kept separate."""
    low = re.sub(r"\[SB-\d\d\]", "", ans).lower()      # citations do not count as content
    content = all(any(alt.lower() in low for alt in m.split("|")) for m in rule["must"]) and \
              not any(n.lower() in low for n in rule["must_not"])
    cites = sorted(set(re.findall(r"SB-\d\d", ans)))
    bad = sorted(set(cites) - set(ctx_ids)) if ctx_ids else []
    return content, rule["cite"] in cites, cites, bad

if __name__ == "__main__":
    print("Step 1 - linking:")
    for qid, q, _ in QUESTIONS:
        linked, day = link(q)
        print(f"  {qid}:", {k: short(v) for k, v in linked.items()}, "date:", day)
    print("Step 2 - graph context for Q1:")
    linked, facts, ids = graph_context(QUESTIONS[0][1])
    for f in facts: print("   -", f)
    print("   bulletins:", ids)
    print("Step 3 - answers:")
    score = {k: [0, 0] for k in ["none", "text", "graph", "guarded"]}
    t0 = time.time()
    for qid, q, rule in QUESTIONS:
        for label, fn in [("none", answer_none), ("text", answer_text_rag), ("graph", answer_graph_rag), ("guarded", answer_guarded)]:
            res = fn(q)
            ans, ctx_ids = res[0], res[1]
            content, cited, cites, bad = check(ans, ctx_ids, rule)
            score[label][0] += content; score[label][1] += cited
            extra = f" ctx={ctx_ids}" if ctx_ids else ""
            print(f"  {qid} [{label:7}] content={'PASS' if content else 'FAIL'} cites={cites}"
                  f"{' NOT-IN-CONTEXT=' + str(bad) if bad else ''}{extra}")
            if label == "guarded": print("        verdict:", res[2]["verdict"], "|", res[3] or "no graph rule applies")
            print("       ", ans.replace("\n", " ")[:480])
    print("Step 4 - correct content / expected bulletin cited (of 5):",
          {k: f"{v[0]}/{v[1]}" for k, v in score.items()}, f"| {time.time() - t0:.0f}s for 20 answers")
