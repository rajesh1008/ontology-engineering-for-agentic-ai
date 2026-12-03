"""Chapter 85 worked example: Kendall and McGuinness's minimal metadata set as a SHACL profile, measured on Saffron
0.5.0, patched for three terms, turned into generated documentation, and read by an agent's define() tool that
will not present a proposed definition as official.  Run from code/lab-pack:  python labs/ch85_metadata.py"""
from collections import Counter
from rdflib import Graph, Namespace, OWL, RDF, RDFS
from rdflib.namespace import SKOS
from pyshacl import validate

SAF = Namespace("https://example.org/saffron#"); AV = Namespace("https://spec.edmcouncil.org/fibo/ontology/FND/Utilities/AnnotationVocabulary/")
SH = Namespace("http://www.w3.org/ns/shacl#")
profile = Graph().parse("labs/ch85/metadata-profile.ttl")
core = Graph().parse("labs/lab11/saffron-core-0.5.0.ttl")

def coverage(g, title):
    ok, rg, _ = validate(g, shacl_graph=profile, inference="none")
    classes = sorted(g.subjects(RDF.type, OWL.Class), key=str)
    missing = Counter()
    complete = set(classes)
    for r in rg.subjects(RDF.type, SH.ValidationResult):
        name = next((str(n) for sh in rg.objects(r, SH.sourceShape) for n in profile.objects(sh, SH.name)), None)
        missing[name] += 1; complete.discard(next(rg.objects(r, SH.focusNode)))
    print(f"{title}: {len(complete)} of {len(classes)} classes meet the minimal set")
    for k in ["label", "definition", "definition source", "status", "status date", "steward"]:
        print(f"   {k:<18} missing on {missing.get(k, 0):>2} of {len(classes)}")
    return complete

print("1. Measure Saffron 0.5.0 against the profile")
coverage(core, "   before patch")
patched = core + Graph().parse("labs/ch85/metadata-patch.ttl")
print("\n2. After labs/ch85/metadata-patch.ttl (three terms)")
done = coverage(patched, "   after patch")
print("   complete:", [str(c).split("#")[1] for c in sorted(done, key=str)])

print("\n3. Generated documentation (labs/ch85/glossary.md), never hand-written")
lines = ["| Term | Definition | Source | Status | Steward |", "|---|---|---|---|---|"]
for c in sorted(patched.subjects(RDF.type, OWL.Class), key=str):
    v = lambda p: next((str(o) for o in patched.objects(c, p)), "")
    lines.append(f"| {v(RDFS.label)} | {v(SKOS.definition)} | {v(AV.adaptedFrom) or v(AV.definitionOrigin) or '-'} | "
                 f"{(v(SAF.status) + ' ' + v(SAF.statusDate)).strip() or 'undocumented'} | {v(SAF.steward) or '-'} |")
open("labs/ch85/glossary.md", "w").write("\n".join(lines) + "\n")
for l in lines[:2] + [l for l in lines[2:] if "Warranty" in l or "Certification" in l]: print("   " + l[:170])

print("\n4. The agent's define() tool reads pedigree, not just the definition")
def define(label):
    c = next((s for s in patched.subjects(RDFS.label, None) if str(next(patched.objects(s, RDFS.label))).lower() == label.lower()), None)
    if c is None: return f"'{label}': no such term in the ontology"
    v = lambda p: next((str(o) for o in patched.objects(c, p)), None)
    status, dfn = v(SAF.status), v(SKOS.definition)
    if status == "approved":
        return f"{label}: {dfn} [approved {v(SAF.statusDate)}; source: {v(AV.adaptedFrom) or v(AV.definitionOrigin)}; steward: {v(SAF.steward)}]"
    if status in ("proposed", "provisional"):
        return (f"{label}: there is no approved definition yet. A {status} wording exists ('{dfn}') from "
                f"{v(AV.adaptedFrom) or 'an unrecorded source'}; open issue: {(v(SKOS.editorialNote) or 'none recorded').rstrip('.')}. Ask {v(SAF.steward)}.")
    return f"{label}: definition '{dfn}' has no recorded status or source; treat as unofficial."
for t in ["Warranty", "Extended warranty", "Service visit"]: print("   " + define(t))
