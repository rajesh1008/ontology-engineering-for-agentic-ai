"""Chapter 60: Fannader's ontological modalities used as a checklist against the Saffron pack. Reads the team's
commitments (labs/ch60/modalities.yaml) and asks whether the ontology and data can keep each promise:
spans need a start and an end, instants one date, identity modalities a property that actually tells individuals
apart, and a continuous assertion must not outlive the span-shaped record it summarises.
Reference date for 'now': 2026-11-28.   Run from code/lab-pack:  python labs/ch60_modalities.py"""
import yaml
from collections import Counter
from datetime import date
from rdflib import Graph, Namespace, RDF, RDFS
S = Namespace("https://example.org/saffron#"); NOW = date(2026, 11, 28)
g = Graph().parse("pack/saffron-core.ttl") + Graph().parse("pack/data.ttl") + Graph().parse("pack/bulletins.ttl")
loc = lambda x: str(x).split("#")[-1]
mod = yaml.safe_load(open("labs/ch60/modalities.yaml")); props = mod.pop("properties")
findings = []
for cls, m in mod.items():
    inds = set(g.subjects(RDF.type, S[cls])) | {i for sub in g.subjects(RDFS.subClassOf, S[cls]) for i in g.subjects(RDF.type, sub)}
    t = m["temporality"]
    if t == "span":
        for edge in ("start", "end"):
            p = m.get(edge)
            if not p: findings.append(f"{cls}: committed to span, but the ontology has no {edge} property"); continue
            missing = [i for i in inds if g.value(i, S[p]) is None]
            if missing: findings.append(f"{cls}: {len(missing)}/{len(inds)} individuals lack {p}")
    if t == "instant":
        missing = [i for i in inds if g.value(i, S[m["at"]]) is None]
        if missing: findings.append(f"{cls}: {len(missing)} individuals lack {m['at']}")
    idp = m["identity"]
    if idp not in ("social", "none"):
        vals = Counter(str(g.value(i, S[idp])) for i in inds)
        dup = {v: n for v, n in vals.items() if n > 1}
        if dup: findings.append(f"{cls}: identity by {idp}, but values repeat: {dup}")
    elif idp == "social":
        names = Counter(str(g.value(i, S.name)) for i in inds)
        findings.append(f"{cls}: identity is social; the pack holds only a name for {len(inds)} individuals "
                        f"({sum(1 for n in names.values() if n > 1)} repeated), so two people with one name could not be told apart")
    print(f"{cls:16} {m['realm']:11} {m['instantiation']:8} {t:10} identity={idp:12} individuals={len(inds)}")
# structure: a continuous Appliance with span-shaped Warranty - more than one cover at a time?
for a, n in Counter(g.subjects(S.coveredBy, None)).items():
    if n > 1:
        ws = [(loc(w), str(g.value(w, S.validFrom)), str(g.value(w, S.validUntil))) for w in g.objects(a, S.coveredBy)]
        findings.append(f"{loc(a)} is coveredBy {n} warranties: {ws}")
# a continuous property summarising a span-shaped record
# The pack does not say which certificate a model's work needs. Assumption for this lab (teaching case), by category:
NEEDS = {"GasHob": "GasIntervention", "Oven": "GasIntervention", "Refrigerator": "RefrigerantHandling", "AirConditioner": "RefrigerantHandling"}
scope_models = {}
for m, cat in g.subject_objects(S.hasCategory):
    if loc(cat) in NEEDS: scope_models.setdefault(NEEDS[loc(cat)], set()).add(loc(m))
for tech in sorted(g.subjects(RDF.type, S.Technician), key=str):
    for model in g.objects(tech, S.certifiedFor):
        need = [s for s, ms in scope_models.items() if loc(model) in ms]
        for scope in need:
            certs = [c for c in g.subjects(S.holder, tech) if loc(g.value(c, S.scope)) == scope]
            live = [c for c in certs if date.fromisoformat(str(g.value(c, S.validUntil))) >= NOW]
            if not live:
                why = f"expired {g.value(certs[0], S.validUntil)}" if certs else "no Certification record"
                findings.append(f"{loc(tech)} certifiedFor {loc(model)} (continuous), but {scope} certification: {why}")
print(f"\nfindings ({len(findings)}):")
for f in findings: print(" -", f)
