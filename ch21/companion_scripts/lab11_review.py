"""Lab 11, part B: catch extraction errors with a consistency shape, apply a human review as a versioned patch,
and prove the competency questions did not change."""
import csv, json, re, sys, yaml; sys.path.insert(0, "labs")
from datetime import datetime, timezone
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, XSD
from rdflib.namespace import SKOS, PROV, OWL, DCTERMS
from llm_common import SAF, saffron_graph

SH = Namespace("http://www.w3.org/ns/shacl#")
ext = json.load(open("labs/lab11/extractions.json"))
G = saffron_graph()
PARTNO = {str(G.value(p, SAF.partNumber)): p for p in G.subjects(RDF.type, SAF.Part)}

# ---------- Step 5: would the extracted metadata be consistent with the ontology? ----------
trial = Graph(); trial += G
for b in list(trial.subjects(RDF.type, SAF.ServiceBulletin)):
    for p in (SAF.appliesToModel, SAF.addressesFault, SAF.recommendsPart): trial.remove((b, p, None))
for bid, e in ext.items():
    b = SAF[bid.replace("-", "_")]
    for m in e["models"]: trial.add((b, SAF.appliesToModel, SAF[m]))
    for f in e["faults"]: trial.add((b, SAF.addressesFault, SAF[f]))
    for pn in e["parts"]: trial.add((b, SAF.recommendsPart, PARTNO[pn]))
shape = Graph().parse(data="""
@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix saf: <https://example.org/saffron#> .
saf:RecommendedPartFitsShape a sh:NodeShape ; sh:targetClass saf:ServiceBulletin ;
  sh:sparql [ sh:message "Recommends {?pn}, which fits none of the bulletin's models." ;
    sh:select "PREFIX saf: <https://example.org/saffron#> SELECT $this ?pn WHERE { $this saf:recommendsPart ?p . ?p saf:partNumber ?pn . FILTER NOT EXISTS { $this saf:appliesToModel ?m . ?p saf:fitsModel ?m } }" ] .
""", format="turtle")
for name, g in [("reviewed metadata", G), ("LLM-extracted metadata", trial)]:
    ok, rg, _ = validate(g, shacl_graph=shape)
    found = sorted(f"{str(rg.value(r, SH.focusNode)).split('#')[1]}: {rg.value(r, SH.resultMessage)}"
                   for r in rg.subjects(RDF.type, SH.ValidationResult))
    print(f"Step 5 - {name}: conforms={ok}", *[f"\n     {x}" for x in found])

# ---------- Step 6: apply the human decisions as a SPARQL Update patch ----------
stg = Graph().parse("labs/lab11/staging.ttl")
rows = list(csv.DictReader(open("labs/lab11/decisions.csv")))
REVIEWER = "reviewer:priya (fictional service-knowledge lead)"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
ins = []
for r in rows:
    c = SAF[r["id"]]; label = str(stg.value(c, SKOS.prefLabel))
    src = " , ".join(f"saf:{str(s).split('#')[1]}" for s in stg.objects(c, PROV.wasDerivedFrom))
    if r["decision"] == "altLabel":
        ins.append(f'saf:{r["target"]} skos:altLabel "{label}"@en .')
    elif r["decision"] == "newConcept":
        cid = re.sub(r"[^A-Za-z]", "", label.title())
        ins.append(f'saf:{r["target"]} a skos:ConceptScheme .\nsaf:{cid} a skos:Concept ; skos:inScheme saf:{r["target"]} ; '
                   f'skos:prefLabel "{label.replace("-", " ").capitalize()}"@en ; skos:editorialNote "{r["reviewer_note"]}"@en ; '
                   f'prov:wasDerivedFrom {src} ; prov:wasAttributedTo "{REVIEWER}" ; dct:created "{now}"^^xsd:dateTime .')
patch = ("PREFIX saf: <https://example.org/saffron#>\nPREFIX skos: <http://www.w3.org/2004/02/skos/core#>\n"
         "PREFIX owl: <http://www.w3.org/2002/07/owl#>\nPREFIX prov: <http://www.w3.org/ns/prov#>\n"
         "PREFIX dct: <http://purl.org/dc/terms/>\nPREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n"
         'DELETE { <https://example.org/saffron> owl:versionInfo ?v } INSERT { <https://example.org/saffron> owl:versionInfo "0.5.0" }\n'
         "WHERE { <https://example.org/saffron> owl:versionInfo ?v } ;\nINSERT DATA {\n" + "\n".join(ins) + "\n}")
open("labs/lab11/patch-0.5.0-reviewed-terms.ru", "w").write(patch)
core = Graph().parse("pack/saffron-core.ttl"); before = len(core)
core.update(patch)
core.serialize("labs/lab11/saffron-core-0.5.0.ttl", format="turtle")
from collections import Counter
print("Step 6 - decisions:", dict(Counter(r["decision"] for r in rows)),
      f"| core {before} -> {len(core)} triples, version {next(core.objects(None, OWL.versionInfo))}")
for s, o in core.subject_objects(SKOS.prefLabel):
    if (s, PROV.wasAttributedTo, None) in core: print(f"     new concept {str(s).split('#')[1]}: {o!r} from {[str(x).split('#')[1] for x in core.objects(s, PROV.wasDerivedFrom)]}")

# ---------- Step 7: regression and effect ----------
reg = yaml.safe_load(open("pack/cqs.yaml")); lock = yaml.safe_load(open("pack/cqs.lock.yaml"))
def answers(core_file):
    g = Graph()
    for f in [core_file, "pack/data.ttl", "pack/bulletins.ttl"]: g.parse(f)
    return g, {c["id"]: sorted(str(r[0]) for r in g.query(reg["prefix"] + c["sparql"])) for c in reg["cqs"]}
g_old, a_old = answers("pack/saffron-core.ttl"); g_new, a_new = answers("labs/lab11/saffron-core-0.5.0.ttl")
same = [k for k in a_old if a_old[k] == a_new[k]]
expected_ok = [c["id"] for c in reg["cqs"] if a_new[c["id"]] == (c["expect"] if c["expect"] is not None else lock.get(c["id"]))]
print(f"Step 7 - CQ answers unchanged: {len(same)}/{len(a_old)}; matching registry/lock: {len(expected_ok)}/{len(a_old)}")
def link(g, text):
    lab = {str(o).lower(): s for p in (SKOS.prefLabel, SKOS.altLabel) for s, o in g.subject_objects(p)}
    return sorted(str(lab[l]).split("#")[1] for l in lab if re.search(r"\b" + re.escape(l) + r"\b", text.lower()))
for text in ["The door lock is stuck after the wash", "Loud grinding when the drum empties"]:
    print(f"        link {text!r}: 0.4.0 -> {link(g_old, text)}   0.5.0 -> {link(g_new, text)}")
