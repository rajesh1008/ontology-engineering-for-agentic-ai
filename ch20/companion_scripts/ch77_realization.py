"""Chapter 77: information realization on Saffron's bulletins. Each bulletin (information object) is described in
two places: the graph record (pack/bulletins.ttl) and the markdown file's front matter (pack/docs/SB-*.md).
The script (1) counts how the pack links object and file today, (2) checks that the two descriptions agree on
issue date, faults and models, and (3) writes the pattern version: one realization node per file, with a
checksum, so a changed file is detectable.   Run from code/lab-pack:  python labs/ch77_realization.py"""
import re, hashlib, yaml
from rdflib import Graph, Namespace, Literal, RDF, XSD
SAF = Namespace("https://example.org/saffron#")
g = Graph().parse("pack/bulletins.ttl"); core = Graph().parse("pack/saffron-core.ttl")
loc = lambda x: str(x).split("#")[-1]
bulletins = sorted(g.subjects(RDF.type, SAF.ServiceBulletin), key=str)
print(f"(1) {len(bulletins)} bulletins; {sum(1 for b in bulletins if g.value(b, SAF.docPath))} carry saf:docPath directly "
      f"on the information object; realization nodes: {len(list(g.subjects(SAF.realizes, None)))}")
notation = {loc(c): str(n) for c, n in core.subject_objects(Namespace('http://www.w3.org/2004/02/skos/core#').notation)}
issues = []
for b in bulletins:
    path = "pack/" + str(g.value(b, SAF.docPath)); fm = yaml.safe_load(open(path).read().split("---")[1])
    gdate = str(g.value(b, SAF.issuedOn)); fdate = str(fm.get("issued"))
    gfaults = sorted(notation.get(loc(f), loc(f)) for f in g.objects(b, SAF.addressesFault)); ffaults = sorted(fm.get("faults") or [])
    gmodels = sorted(loc(m) for m in g.objects(b, SAF.appliesToModel)); fmodels = sorted(fm.get("models") or [])
    if gdate != fdate: issues.append(f"{loc(b)} issue date: graph {gdate}, file {fdate}")
    if gfaults != ffaults: issues.append(f"{loc(b)} faults: graph {gfaults}, file {ffaults}")
    if gmodels != fmodels: issues.append(f"{loc(b)} models: graph {gmodels}, file {fmodels}")
print(f"(2) disagreements between the graph record and the file: {len(issues)}")
for i in issues: print("    " + i)
r = Graph(); r.bind("saf", SAF)
for b in bulletins:
    path = "pack/" + str(g.value(b, SAF.docPath)); real = SAF[loc(b) + "_md"]
    r.add((real, RDF.type, SAF.BulletinFile)); r.add((real, SAF.realizes, b))
    r.add((real, SAF.docPath, Literal(path[5:]))); r.add((real, SAF.mediaType, Literal("text/markdown")))
    r.add((real, SAF.sha256, Literal(hashlib.sha256(open(path, "rb").read()).hexdigest())))
r.serialize("outputs/ch77_realizations.ttl", format="turtle")
ex = SAF.SB_08_md
print(f"(3) wrote {len(r)} triples to outputs/ch77_realizations.ttl, e.g. SB_08_md sha256 {str(r.value(ex, SAF.sha256))[:16]}...")
# (4) what the checksum buys: simulate a reissue of SB-08's file (in memory only) and verify against the stored hash
text = open("pack/docs/SB-08.md").read().replace("issued: 2026-03-02", "issued: 2026-11-20")
stored = str(r.value(ex, SAF.sha256)); now = hashlib.sha256(text.encode()).hexdigest()
print(f"(4) SB-08 file edited (issue date changed in the file only): stored hash matches? {stored == now} "
      f"-> the graph record for SB_08 (issuedOn {g.value(SAF.SB_08, SAF.issuedOn)}) is now unverified")
