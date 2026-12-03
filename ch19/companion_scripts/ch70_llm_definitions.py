"""Chapter 70: an LLM at step 5/6 of the method, with the checks that make its output usable.
The local 1.5B model drafts a definition for each Saffron property Chapter 66 found undefined;
four mechanical checks decide which drafts reach a human reviewer."""
import re, sys, time
sys.path.insert(0, "labs")
from llm_common import ask
from rdflib import Graph, RDF, RDFS, OWL, SKOS, Namespace
S = Namespace("https://example.org/saffron#")
g = Graph(); g.parse("pack/saffron-core.ttl")
def label(x):
    l = g.value(x, RDFS.label) or g.value(x, SKOS.prefLabel)
    return str(l) if l else re.sub(r"([a-z])([A-Z])", r"\1 \2", str(x).split("#")[-1]).lower()
props = sorted([p for p in set(g.subjects(RDF.type, OWL.ObjectProperty)) | set(g.subjects(RDF.type, OWL.DatatypeProperty))
                if str(p).startswith(str(S)) and (p, SKOS.definition, None) not in g], key=str)
SYSTEM = ("You write one-sentence definitions for an ontology glossary. Use the form: "
          "'Relates a <domain> to the <range> that ...' or 'The <range> on which ...'. "
          "Do not repeat the term being defined. Answer with the sentence only.")
rows, t0 = [], time.perf_counter()
for p in props:
    d, r = g.value(p, RDFS.domain), g.value(p, RDFS.range)
    dl, rl = (label(d) if d else "thing"), (label(r) if r else "value")
    out = ask(SYSTEM, f"Term: '{label(p)}'. Domain: {dl}. Range: {rl}.", max_tokens=60).strip().split("\n")[0]
    low = out.lower(); n = len(out.split())
    checks = {
        "not circular": label(p).lower() not in low,
        "names domain": d is None or dl.lower().split()[-1] in low,
        "names range": r is None or str(r).startswith(str(OWL)) or rl.lower().split()[-1].replace("xsd:", "") in low
                       or "XMLSchema" in str(r),
        "8-35 words": 8 <= n <= 35}
    rows.append((label(p), out, checks))
elapsed = time.perf_counter() - t0
print(f"properties without a definition: {len(props)}; drafted in {elapsed:.0f}s ({elapsed/len(props):.1f}s each)")
for k in ["not circular", "names domain", "names range", "8-35 words"]:
    print(f"   {k:<13} {sum(c[k] for _, _, c in rows)}/{len(rows)}")
ok = [r for r in rows if all(r[2].values())]
print(f"pass all four checks -> to human review: {len(ok)}/{len(rows)}")
print("examples that passed:")
for l, o, _ in ok[:4]: print(f"   {l}: {o}")
print("examples that failed:")
for l, o, c in [r for r in rows if not all(r[2].values())][:5]:
    print(f"   {l}: {o}  [failed: {', '.join(k for k, v in c.items() if not v)}]")
