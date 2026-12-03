"""Chapter 72 lab: how good is the competency-question suite? Mutation testing on the Saffron pack.
Each mutant changes the data or the TBox in one way; the CQ suite 'kills' it if any CQ answer changes.
Saffron is fictional. Run from code/lab-pack:  python labs/ch72_mutation.py"""
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
import yaml
from rdflib import Graph, Namespace, RDF, RDFS, Literal
from rdflib.namespace import XSD
ROOT = Path(__file__).resolve().parents[1]; P = ROOT / "pack"
SAF = Namespace("https://example.org/saffron#")
REG = yaml.safe_load((P / "cqs.yaml").read_text())
tbox = Graph().parse(P / "saffron-core.ttl")
data = Graph().parse(P / "data.ttl"); data.parse(P / "bulletins.ttl")
short = lambda u: str(u).split("#")[-1]
def answers(g, cqs=None):
    return {c["id"]: tuple(sorted(str(r[0]) for r in g.query(REG["prefix"] + c["sparql"]))) for c in (cqs or REG["cqs"])}
base = answers(tbox + data)
mutants = []
for p in sorted({p for _, p, _ in data if str(p).startswith(str(SAF))}, key=str):
    mutants.append(("drop property", short(p), lambda g, p=p: g.remove((None, p, None))))
for c in sorted({o for o in data.objects(None, RDF.type) if str(o).startswith(str(SAF))}, key=str):
    mutants.append(("drop rdf:type", short(c), lambda g, c=c: g.remove((None, RDF.type, c))))
def shift(prop, days):
    def m(g):
        for s, o in list(g.subject_objects(prop)):
            g.remove((s, prop, o)); g.add((s, prop, Literal(o.toPython() + timedelta(days=days), datatype=XSD.date)))
    return m
for prop in (SAF.validFrom, SAF.validUntil, SAF.openedOn, SAF.visitDate, SAF.issuedOn):
    for d in (-1, 1, 365):
        mutants.append(("shift date", f"{short(prop)} {d:+d}d", shift(prop, d)))
def swap(a, b):
    def m(g):
        for s, o in list(g.subject_objects(SAF.status)):
            if str(o) in (a, b): g.remove((s, SAF.status, o)); g.add((s, SAF.status, Literal(b if str(o) == a else a)))
    return m
mutants += [("swap value", "status open<->resolved", swap("open", "resolved")), ("swap value", "status current<->superseded", swap("current", "superseded"))]
for p, d in sorted(tbox.subject_objects(RDFS.domain), key=lambda x: str(x[0])):
    mutants.append(("TBox drop domain", short(p), lambda g, p=p, d=d: g.remove((p, RDFS.domain, d))))

results = defaultdict(list)
for kind, name, fn in mutants:
    g = Graph(); [g.add(t) for t in tbox]; [g.add(t) for t in data]
    fn(g); a = answers(g)
    killers = [k for k in base if a[k] != base[k]]
    results[kind].append((name, killers))
print(f"CQ suite: {len(REG['cqs'])} questions; {len(mutants)} mutants\n")
tot_k = 0
for kind, rs in results.items():
    k = sum(1 for _, ks in rs if ks); tot_k += k
    print(f"{kind:<17} killed {k:>2}/{len(rs):<3} survivors: {[n for n, ks in rs if not ks]}")
print(f"\nmutation score: {tot_k}/{len(mutants)} = {tot_k/len(mutants):.0%}")
print(f"data-only mutation score (excluding TBox mutants): "
      f"{sum(1 for k, rs in results.items() if k != 'TBox drop domain' for _, ks in rs if ks)}/"
      f"{sum(len(rs) for k, rs in results.items() if k != 'TBox drop domain')}")
kc = defaultdict(int)
for rs in results.values():
    for _, ks in rs:
        for k in ks: kc[k] += 1
print("mutants killed per CQ: " + ", ".join(f"{k}={kc.get(k, 0)}" for k in base))

EXTRA = yaml.safe_load((ROOT / "labs/ch72/extra_cqs.yaml").read_text())["cqs"]
suite = REG["cqs"] + EXTRA
base2 = answers(tbox + data, suite)
print("\nSecond pass with three targeted CQs (labs/ch72/extra_cqs.yaml):")
for c in EXTRA: print(f"   {c['id']}: {len(base2[c['id']])} rows, e.g. {list(base2[c['id']])[:2]}")
killed2 = defaultdict(lambda: [0, 0])
for kind, name, fn in mutants:
    g = Graph(); [g.add(t) for t in tbox]; [g.add(t) for t in data]
    fn(g); a = answers(g, suite)
    killed2[kind][1] += 1; killed2[kind][0] += any(a[k] != base2[k] for k in base2)
    if kind != "TBox drop domain" and not any(a[k] != base2[k] for k in base2): print(f"   still surviving: {kind} {name}")
for kind, (k, n) in killed2.items(): print(f"   {kind:<17} killed {k:>2}/{n}")
t = sum(k for k, n in killed2.values()); dn = sum(n for kd, (k, n) in killed2.items() if kd != "TBox drop domain")
print(f"   mutation score: {t}/{len(mutants)} = {t/len(mutants):.0%}; data-only: {sum(k for kd, (k, n) in killed2.items() if kd != 'TBox drop domain')}/{dn}")
