"""Chapter 74: a second mechanical reviewer for the LLM's CQ drafts - does each query respect the schema it was given?
Reads the drafts saved by ch74_cq_drafts.py and checks, for every 'subject a saf:Class ; saf:property ...' block,
that the property's rdfs:domain is that class (or a superclass), and that IRIs are not written as string literals.
Run from code/lab-pack:  python labs/ch74_review.py outputs/ch74_cq_drafts_example.txt"""
import re, sys
from rdflib import Graph, RDFS, URIRef
SAF = "https://example.org/saffron#"
core = Graph().parse("pack/saffron-core.ttl")
def sup(c): return {str(x)[len(SAF):] for x in core.transitive_objects(URIRef(SAF + c), RDFS.subClassOf)}
dom = {str(p)[len(SAF):]: str(d)[len(SAF):] for p, d in core.subject_objects(RDFS.domain) if str(p).startswith(SAF)}
individuals = {"G03", "GH200", "GasIntervention", "FrostLine340"}
text = open(sys.argv[1]).read()
for cid, verdict, body in re.findall(r"^--- (CQ\d) \(([^)]*)\)\n(.*?)(?=^--- |\Z)", text, re.M | re.S):
    if not body.strip(): continue
    issues = []
    for m in re.finditer(r"\?(\w+)\s+a\s+saf:(\w+)\s*;(.*?)(?:\.\s|\}|FILTER|\Z)", body, re.S):
        var, cls, rest = m.groups()
        for p in re.findall(r"saf:(\w+)", rest):
            if p in dom and dom[p] not in sup(cls):
                issues.append(f"saf:{p} used on a {cls}, but its domain is {dom[p]}")
    for lit in re.findall(r'"([^"]+)"', body):
        if lit in individuals or lit.replace("FlameLine ", "").replace("-", "") in individuals:
            issues.append(f'"{lit}" written as a string; the graph has an individual for it')
    if re.search(r'"\d{4}-\d{2}-\d{2}"(?!\^\^)', body): issues.append("date written as a plain string, not xsd:date")
    print(f"{cid} ({verdict}): " + ("; ".join(dict.fromkeys(issues)) if issues else "no schema violations found by this check"))
