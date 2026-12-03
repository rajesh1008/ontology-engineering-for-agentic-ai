"""Chapter 68: UPON's lexicon chain (De Nicola et al., as summarised by Jain et al., ch. 9) on the Saffron pack.
application lexicon = words people use at the desk (ch59 utterances) and in the competency questions;
domain lexicon      = words the ontology offers (labels and local names in the pack);
reference lexicon   = their intersection; reference glossary = reference terms that also carry a definition."""
import re
from collections import Counter
from rdflib import Graph, RDFS, SKOS, RDF, OWL

STOP = set("""a an the is are was be been on in at of for to and or but it its this that they their them there
can could would will do does did not no yes still under any which who what when where how per with by from
again never just get got has have had more barely half one two our we you your i me my he she his her
some all so if then than as up out off over into about since after before also than very""".split())
CQS = ["Which technicians are currently certified for a gas intervention on a hob at site S on date D?",
       "Is this appliance covered by a warranty that covers the work type the ticket requires?",
       "Which service bulletins apply to the model of this appliance and address its fault?",
       "Which open tickets in a city have no technician who serves that city?"]

def stem(w):
    if len(w) > 4 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 4 and re.search(r"(s|x|ch|sh)es$", w): return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"): return w[:-1]
    return w
def words(text):
    return [stem(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2]

app = Counter()
for f in ["labs/ch59/utterances.tsv", "labs/ch59/heldout.tsv"]:
    for line in open(f):
        if line.startswith("#") or not line.strip(): continue
        app.update(words(line.split("\t")[0]))
for q in CQS: app.update(words(q))

g = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl", "pack/bulletins.ttl"]: g.parse(f)
dom, defined = set(), set()
terms = [s for s in set(g.subjects(RDF.type, OWL.Class)) | set(g.subjects(RDF.type, OWL.ObjectProperty))
         | set(g.subjects(RDF.type, OWL.DatatypeProperty)) | set(g.subjects(RDF.type, SKOS.Concept))]
for t in terms:
    local = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(t).split("#")[-1])
    labels = [str(o) for p in (RDFS.label, SKOS.prefLabel, SKOS.altLabel) for o in g.objects(t, p)]
    ws = set(words(" ".join([local] + labels)))
    dom |= ws
    if (t, SKOS.definition, None) in g or (t, RDFS.comment, None) in g: defined |= ws

ref = set(app) & dom
print(f"application lexicon: {len(app)} words from 40 desk utterances + {len(CQS)} CQs")
print(f"domain lexicon: {len(dom)} words from {len(terms)} classes, properties and concepts")
print(f"reference lexicon (both): {len(ref)} -> {sorted(ref)}")
gloss = ref & defined
print(f"reference glossary (reference words on a defined term): {len(gloss)} -> {sorted(gloss)}")
gaps = [(w, n) for w, n in app.most_common() if w not in dom]
print(f"application-only words: {len(gaps)}; most frequent: {gaps[:18]}")
print(f"domain-only words never used at the desk: {len(dom - set(app))} e.g. {sorted(dom - set(app))[:14]}")
