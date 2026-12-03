"""Chapter 111 worked example: a release gate that classifies an ontology change as PATCH, MINOR or MAJOR from the
triples themselves, compares that with the version the author declared, and lists every consumer in the lab pack
that mentions a changed term (competency questions, shapes, the MCP server, the Lab 12 gold set).
Run from code/lab-pack:  python labs/ch111_release_gate.py OLD.ttl NEW.ttl"""
import sys, re, pathlib
from rdflib import Graph, URIRef, RDF, RDFS, OWL
from rdflib.namespace import SKOS

SAF = "https://example.org/saffron#"
LABELS = {RDFS.label, SKOS.prefLabel, SKOS.altLabel, SKOS.hiddenLabel, RDFS.comment, SKOS.definition}
MEANING = {RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range, OWL.equivalentClass, OWL.disjointWith,
           OWL.inverseOf, SKOS.broader, SKOS.inScheme, RDF.type}
CONSUMERS = ["pack/cqs.yaml", "pack/shapes.ttl", "labs/lab09/saffron_mcp.py", "labs/lab12/gold.yaml"]

def load(p): g = Graph(); g.parse(p); return g
def terms(g): return {s for s in g.subjects() if isinstance(s, URIRef) and str(s).startswith(SAF)}
def version(g): return next((str(o) for o in g.objects(None, OWL.versionInfo)), "?")
def short(t): return str(t).replace(SAF, "saf:")
def facts(g, t, preds): return {(p, o) for p, o in g.predicate_objects(t) if p in preds}

old, new = load(sys.argv[1]), load(sys.argv[2])
vo, vn = version(old), version(new)
T_old, T_new = terms(old), terms(new)
removed, added = T_old - T_new, T_new - T_old
deprecated = {t for t in T_new if (t, OWL.deprecated, None) in new and (t, OWL.deprecated, None) not in old}
meaning_changed, label_removed, label_added = {}, {}, {}
for t in T_old & T_new:
    mo, mn = facts(old, t, MEANING), facts(new, t, MEANING)
    if mo - mn: meaning_changed[t] = sorted(f"-{short(p).split('#')[-1]} {short(o)}" for p, o in mo - mn)
    lo, ln = facts(old, t, LABELS), facts(new, t, LABELS)
    if lo - ln: label_removed[t] = sorted(f"{p.split('#')[-1].split('/')[-1]} '{o}'" for p, o in lo - ln)
    if ln - lo: label_added[t] = len(ln - lo)

# rules: removing a term or taking away a meaning statement can break a consumer -> MAJOR;
# adding terms or deprecating -> MINOR; removing a label an agent may match on -> MINOR (behaviour change), never PATCH;
# only added/edited wording with nothing removed -> PATCH.
if removed or meaning_changed: need = "MAJOR"
elif added or deprecated or label_removed: need = "MINOR"
elif label_added: need = "PATCH"
else: need = "NONE"
def bump(a, b):
    A, B = [int(x) for x in a.split(".")], [int(x) for x in b.split(".")]
    if B[0] > A[0]: return "MAJOR"
    if B[1] > A[1]: return "MINOR" if A[0] > 0 else "MINOR (0.x: may be breaking)"
    if B[2] > A[2]: return "PATCH"
    return "NONE"
declared = bump(vo, vn)
print(f"Release gate: {sys.argv[1]} ({vo}) -> {sys.argv[2]} ({vn})")
print(f"  terms: {len(T_old)} -> {len(T_new)}; added {len(added)}, removed {len(removed)}, newly deprecated {len(deprecated)}")
print(f"  meaning statements removed on {len(meaning_changed)} kept term(s); labels removed on {len(label_removed)}; labels added on {len(label_added)}")
for t, ch in sorted(meaning_changed.items())[:6]: print(f"    meaning  {short(t)}: {', '.join(ch[:3])}")
for t in sorted(removed)[:6]: print(f"    removed  {short(t)}")
for t, ch in sorted(label_removed.items())[:6]: print(f"    label-   {short(t)}: {', '.join(ch[:4])}")
print(f"  required bump: {need}; declared bump: {declared}")
ok = (need == "MAJOR" and declared.startswith(("MAJOR", "MINOR (0.x"))) or (need == "MINOR" and declared.startswith(("MINOR", "MAJOR"))) or need in ("PATCH", "NONE")
print(f"  version check: {'PASS' if ok else 'FAIL - the declared version understates the change'}")
touched = removed | set(meaning_changed) | set(label_removed) | deprecated
hits = []
for f in CONSUMERS:
    text = pathlib.Path(f).read_text()
    for t in sorted(touched):
        local = str(t).split("#")[-1]
        n = len(re.findall(rf"(?:saf:|#){re.escape(local)}\b", text))
        if n: hits.append((f, short(t), n))
    if label_removed and f.endswith("gold.yaml"):
        for t, ch in label_removed.items():
            for c in ch:
                lab = c.split("'")[1]
                if re.search(rf"\b{re.escape(lab)}\b", text, re.I): hits.append((f, f"text '{lab}' (removed label of {short(t)})", 1))
print(f"  consumers that mention a changed term: {len(hits)}")
for f, t, n in hits: print(f"    {f}: {t} x{n}")
