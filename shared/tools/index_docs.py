"""Turn the front matter of pack/docs/*.md into RDF metadata (pack/bulletins.ttl)."""
from pathlib import Path
import yaml
from rdflib import Graph, Namespace, Literal, RDF, URIRef
from rdflib.namespace import DCTERMS, XSD

SAF = Namespace("https://example.org/saffron#")
P = Path(__file__).resolve().parent.parent / "pack"
g = Graph(); g.bind("saf", SAF); g.bind("dct", DCTERMS)

def load(path):
    text = path.read_text(encoding="utf-8")
    _, head, body = text.split("---", 2)
    return yaml.safe_load(head), body.strip()

for path in sorted((P / "docs").glob("SB-*.md")):
    meta, body = load(path)
    sb = SAF[meta["id"].replace("-", "_")]
    g.add((sb, RDF.type, SAF.ServiceBulletin))
    g.add((sb, SAF.name, Literal(meta["id"])))
    g.add((sb, DCTERMS.title, Literal(meta["title"])))
    g.add((sb, SAF.issuedOn, Literal(str(meta["issued"]), datatype=XSD.date)))
    g.add((sb, SAF.docPath, Literal(f"docs/{path.name}")))
    g.add((sb, SAF.status, Literal(meta.get("status", "current"))))
    for m in meta.get("models", []):  g.add((sb, SAF.appliesToModel, SAF[m]))
    for f in meta.get("faults", []):  g.add((sb, SAF.addressesFault, SAF[f]))
    for p in meta.get("parts", []):   g.add((sb, SAF.recommendsPart, SAF[p]))
    if "supersedes" in meta:   g.add((sb, DCTERMS.replaces, SAF[meta["supersedes"].replace("-", "_")]))
    if "supersededBy" in meta: g.add((sb, DCTERMS.isReplacedBy, SAF[meta["supersededBy"].replace("-", "_")]))
g.serialize(P / "bulletins.ttl", format="turtle")
print(f"indexed {len(list(g.subjects(RDF.type, SAF.ServiceBulletin)))} bulletins, {len(g)} triples")
