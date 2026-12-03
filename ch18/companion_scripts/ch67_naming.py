"""Chapter 67: lint Saffron's names against Kendall and McGuinness's naming guidance (2019, section 5.5).
Rules checked: (1) no spaces, underscores or special characters in local names; (2) UpperCamelCase classes,
lowerCamelCase properties; (3) property names should not embed a domain or range class name (limits reuse);
(4) property names should read as verbs or verb phrases where possible; (5) the local name should match the
preferred label, so the IRI and the terminology agree.   Run from code/lab-pack:  python labs/ch67_naming.py"""
import re, sys
from rdflib import Graph, RDF, RDFS, OWL
from rdflib.namespace import SKOS
path = sys.argv[1] if len(sys.argv) > 1 else "pack/saffron-core.ttl"
g = Graph().parse(path); SAF = "https://example.org/saffron#"
loc = lambda x: str(x)[len(SAF):]
classes = sorted(loc(c) for c in g.subjects(RDF.type, OWL.Class) if str(c).startswith(SAF))
objprops = sorted(loc(p) for p in g.subjects(RDF.type, OWL.ObjectProperty) if str(p).startswith(SAF))
props = sorted(objprops + [loc(p) for p in g.subjects(RDF.type, OWL.DatatypeProperty) if str(p).startswith(SAF)])
words = lambda n: [w.lower() for w in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", n)]
# Rule 4 applies to object properties (relationships); attributes such as status or name are conventionally nouns.
# A heuristic, not a parser: the first word must be one of these verb forms seen in English property names.
VERBS = {"addresses", "applies", "assigned", "attends", "certified", "concerns", "covered", "covers", "fits", "has", "is",
         "lives", "owned", "owns", "raised", "recommends", "replaced", "requires", "serves", "supersedes", "provides"}
findings = []
for c in classes:
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", c): findings.append(("2 class case / 1 characters", c))
for p in props:
    if not re.fullmatch(r"[a-z][A-Za-z0-9]*", p): findings.append(("2 property case / 1 characters", p))
    pw = words(p)
    for c in classes:
        for cw, what in ((words(c), c), (words(c)[-1:], f"{c} (head noun '{words(c)[-1]}')")):
            if cw and any(pw[i:i + len(cw)] == cw for i in range(len(pw))):
                findings.append(("3 embeds class name", f"{p} contains {what}")); break
    if p in objprops and pw[0] not in VERBS: findings.append(("4 relationship not named as a verb", p))
for x in classes + props:
    lab = g.value(g.namespace_manager.expand_curie("saf:" + x) if False else __import__("rdflib").URIRef(SAF + x), RDFS.label)
    if lab is not None:
        squash = re.sub(r"[^a-z0-9]", "", str(lab).lower())
        if squash != x.lower(): findings.append(("5 label differs from name", f"{x} / label '{lab}'"))
    else: findings.append(("5 no label", x))
print(f"{path}: {len(classes)} classes, {len(props)} properties, {len(findings)} findings")
for rule in sorted({f[0] for f in findings}):
    items = [f[1] for f in findings if f[0] == rule]
    print(f"  rule {rule} ({len(items)}): " + "; ".join(items))
