"""Section 3.2 lab: an OntoClean review of a Saffron taxonomy (fictional data; no language model).
A checks every subclass link against tagged meta-properties (rigidity, identity, unity, dependence);
B runs the same constraints as OWL 2 RL axioms over the classes (after Welty's OntOWLClean);
C shows what the draft and the reviewed taxonomy do to the same data; D tests identity over a part
swap; E prints the review log."""
import csv
from datetime import date
from itertools import product
from rdflib import Graph, Namespace, RDF, RDFS, OWL, BNode, Literal
from rdflib.collection import Collection
from owlrl import DeductiveClosure, OWLRL_Semantics

SAF = Namespace("https://example.org/saffron#")
SVC = Namespace("https://example.org/saffron-service#")
OC = Namespace("https://example.org/ontoclean#")
SHEET = "../ch02_s2_4_reference_sheet/reference_sheet.ttl"
AS_OF = date(2026, 11, 30)              # the reference sheet's Monday, Asia/Calcutta
n = lambda u: str(u).split("#")[-1].split("/")[-1]

# ---------- tags and the subclass links under review
TAGS = Graph().parse("metaproperties.ttl")
def tag(c, p): return TAGS.value(c, OC[p])
def crit(c, p): return {n(o) for o in TAGS.objects(c, OC[p])}
def subclass_links(model):
    g = Graph().parse(model)
    direct = sorted((s, o) for s, o in g.subject_objects(RDFS.subClassOf))
    up = {}
    for s, o in direct: up.setdefault(s, set()).add(o)
    def ancestors(c, seen=()):
        out = set()
        for p in up.get(c, ()):
            if p not in seen: out |= {p} | ancestors(p, seen + (p,))
        return out
    classes = sorted({c for e in direct for c in e})
    return direct, {c: ancestors(c) for c in classes}, classes

def check(sub, sup):
    """OntoClean constraints for 'sup subsumes sub'. Returns the failed checks."""
    bad = []
    if tag(sup, "rigidity") == OC.AntiRigid and tag(sub, "rigidity") != OC.AntiRigid:
        bad.append(f"R: anti-rigid {n(sup)} subsumes {n(tag(sub, 'rigidity')).lower()} {n(sub)}")
    if tag(sup, "identity") != OC.NoIdentity and tag(sub, "identity") == OC.NoIdentity:
        bad.append(f"I: {n(sup)} carries identity, {n(sub)} carries none")
    elif crit(sup, "ic") - crit(sub, "ic"):
        bad.append(f"I: {n(sub)} lacks {', '.join(sorted(crit(sup, 'ic') - crit(sub, 'ic')))}")
    if tag(sup, "unity") == OC.Unity and tag(sub, "unity") != OC.Unity:
        bad.append(f"U: {n(sup)} has unity, {n(sub)} has none")
    elif crit(sup, "uc") - crit(sub, "uc"):
        bad.append(f"U: {n(sub)} lacks {', '.join(sorted(crit(sup, 'uc') - crit(sub, 'uc')))}")
    if tag(sup, "unity") == OC.AntiUnity and tag(sub, "unity") != OC.AntiUnity:
        bad.append(f"U: anti-unity {n(sup)} subsumes {n(sub)}")
    if tag(sup, "dependence") == OC.Dependent and tag(sub, "dependence") != OC.Dependent:
        bad.append(f"D: dependent {n(sup)} subsumes independent {n(sub)}")
    elif crit(sup, "dependsOn") - crit(sub, "dependsOn"):
        bad.append(f"D: {n(sub)} is not dependent on {', '.join(sorted(crit(sup, 'dependsOn') - crit(sub, 'dependsOn')))}")
    return bad

def review(model):
    direct, anc, classes = subclass_links(model)
    untagged = [n(c) for c in classes if tag(c, "rigidity") is None]
    violations, contingent = {}, []
    for c in classes:
        for a in sorted(anc[c]):
            bad = check(c, a)
            if bad: violations[(c, a)] = bad
            elif tag(a, "rigidity") == OC.Rigid and tag(c, "rigidity") == OC.AntiRigid and (c, a) in direct:
                contingent.append(f"{n(c)} < {n(a)}")
    orphans = [n(c) for c in classes if tag(c, "rigidity") == OC.AntiRigid and tag(c, "identity") == OC.Carries
               and not any(tag(a, "rigidity") == OC.Rigid and crit(c, "ic") <= crit(a, "ic") for a in anc[c])]
    return direct, anc, classes, untagged, violations, contingent, orphans

print("=== A. Constraint check on tagged classes (rigidity, identity, unity, dependence)")
reviews = {}
for label, model in [("draft", "draft_model.ttl"), ("revised", "revised_model.ttl")]:
    direct, anc, classes, untagged, viol, cont, orphans = reviews[label] = review(model)
    links = sum(len(v) for v in anc.values())
    print(f"  {label}: {len(classes)} classes, {len(direct)} asserted links, {links} links with inherited ones; "
          f"untagged: {untagged or 'none'}")
    by_edge = {}
    for (c, a), bad in viol.items():
        by_edge.setdefault((c, a) in direct, []).append((c, a, bad))
    for asserted in (True, False):
        for c, a, bad in sorted(by_edge.get(asserted, []), key=lambda x: (n(x[0]), n(x[1]))):
            print(f"    {'VIOLATION' if asserted else 'inherited'} {n(c)} < {n(a)}: {' | '.join(bad)}")
    print(f"    anti-rigid sortals with no rigid class supplying their identity: {orphans or 'none'}")
    print(f"    permitted, membership changes over time: {', '.join(cont) or 'none'}")
_, anc, classes, *_ = reviews["revised"]
backbone = sorted(f"{n(c)} < {n(a)}" for c in classes for a in anc[c] if tag(c, "rigidity") == tag(a, "rigidity") == OC.Rigid
                  and not any(a in anc[m] for m in anc[c]))
print(f"  revised backbone (rigid classes only, direct links): {len(backbone)}")
for i in range(0, len(backbone), 4): print("    " + "; ".join(backbone[i:i + 4]))

print("\n=== B. The same constraints as OWL 2 RL axioms over classes as individuals (after OntOWLClean)")
META = {"rigidity": {OC.Rigid: OC.RigidClass, OC.SemiRigid: OC.NonRigidClass, OC.AntiRigid: OC.AntiRigidClass},
        "identity": {OC.Own: OC.SortalClass, OC.Carries: OC.SortalClass, OC.NoIdentity: OC.NonSortalClass},
        "unity": {OC.Unity: OC.UnityClass, OC.NoUnity: OC.NonUnityClass, OC.AntiUnity: OC.AntiUnityClass},
        "dependence": {OC.Dependent: OC.DependentClass, OC.Independent: OC.NonDependentClass}}
def meta_clashes(model):
    direct, _, classes = subclass_links(model)
    g = Graph().parse("oc_meta.ttl")
    for c in classes:
        for axis, m in META.items(): g.add((c, RDF.type, m[tag(c, axis)]))
    for s, o in direct: g.add((s, OC.subClassOf, o))
    DeductiveClosure(OWLRL_Semantics).expand(g)
    out = set()
    for c1, c2 in g.subject_objects(OWL.disjointWith):
        for x in set(g.subjects(RDF.type, c1)) & set(g.subjects(RDF.type, c2)):
            out.add((n(x), f"{n(c1)} and {n(c2)}"))
    for cc, c in g.subject_objects(OWL.complementOf):
        for x in set(g.subjects(RDF.type, cc)) & set(g.subjects(RDF.type, c)):
            out.add((n(x), f"{n(c)} and its complement"))
    A = Namespace("http://www.daml.org/2002/03/agents/agent-ont#")
    msgs = [str(m) for e in g.subjects(RDF.type, A.ErrorMessage) for m in g.objects(e, A.error)]
    return sorted(out), msgs
caught = {}
for label, model in [("draft", "draft_model.ttl"), ("revised", "revised_model.ttl")]:
    cl, msgs = meta_clashes(model)
    caught[label] = {x for x, _ in cl}
    comp = sum(1 for _, why in cl if "complement" in why)
    comp_msgs = sum(1 for m in msgs if m.startswith("Violation of complementarity"))
    print(f"  {label}: {len(cl)} clash(es) found by query in the meta-level graph; owlrl wrote {len(msgs)} error message(s)"
          + (f" ({comp} complement clashes by query, {comp_msgs} complement message(s) from owlrl)" if comp else ""))
    for x, why in cl: print(f"    {x}: typed {why}")
viol = reviews["draft"][4]
script_only = sorted(f"{n(c)} < {n(a)}" for (c, a) in viol if (c, a) in reviews["draft"][0]
                     and n(c) not in caught["draft"] and n(a) not in caught["draft"])
print(f"  asserted draft violations with no clash on either class: {', '.join(script_only) or 'none'}")

# ---------- C and D: the two taxonomies over the same data
def prp_key(g):
    """OWL 2 RL rule prp-key, written out (owlrl 7.6.2 skips the last key property; see Section 3.1.10)."""
    added = 0
    for c, lst in list(g.subject_objects(OWL.hasKey)):
        props = list(Collection(g, lst)); keyed = {}
        for x in g.subjects(RDF.type, c):
            if isinstance(x, BNode): continue
            for combo in product(*[sorted(g.objects(x, p)) for p in props]):
                keyed.setdefault(combo, set()).add(x)
        for xs in keyed.values():
            for a in xs:
                for b in xs:
                    if a != b and (a, OWL.sameAs, b) not in g:
                        g.add((a, OWL.sameAs, b)); added += 1
    return added
def closed(*files):
    g = Graph()
    for f in files: g.parse(f)
    asserted = len(g)
    keys = list(g.triples((None, OWL.hasKey, None)))
    for t in keys: g.remove(t)
    while True:
        DeductiveClosure(OWLRL_Semantics).expand(g)
        for t in keys: g.add(t)
        new = prp_key(g)
        for t in keys: g.remove(t)
        if not new: break
    for t in keys: g.add(t)
    return g, asserted
def cliques(g, xs):
    out, seen = [], set()
    for x in sorted(xs, key=str):
        if x in seen or isinstance(x, BNode): continue
        grp = {x} | {o for o in g.objects(x, OWL.sameAs)}
        seen |= grp
        out.append(" = ".join(sorted(n(y) for y in grp)))
    return out
def clashes(g):
    out = set()
    for c1, c2 in g.subject_objects(OWL.disjointWith):
        for x in set(g.subjects(RDF.type, c1)) & set(g.subjects(RDF.type, c2)):
            if not isinstance(x, BNode): out.add(f"{n(x)} is both {n(c1)} and {n(c2)}")
    return sorted(out)
draft, d_n = closed(SHEET, "draft_model.ttl", "saffron_3_2.ttl")
rev, r_n = closed(SHEET, "revised_model.ttl", "saffron_3_2.ttl")
print(f"\n=== C. Same data, two taxonomies (sheet + lab data; OWL 2 RL closure)")
print(f"  draft: {d_n} asserted triples, {len(draft)} after closure; revised: {r_n} asserted, {len(rev)} after closure")
print(f"  draft clashes: {clashes(draft) or 'none'}")
print(f"  revised clashes: {clashes(rev) or 'none'}")
def valid(g, r, on):
    f, t = g.value(r, SAF.validFrom), g.value(r, SAF.validUntil)
    return f is not None and f.toPython() <= on and (t is None or on <= t.toPython())
print(f"  customers on {AS_OF}:")
print(f"    draft (members of Customer): {', '.join(cliques(draft, draft.subjects(RDF.type, SAF.Customer)))}")
print(f"    revised (CustomerRelationship in force): "
      f"{', '.join(sorted(n(rev.value(r, SAF.party)) for r in rev.subjects(RDF.type, SAF.CustomerRelationship) if valid(rev, r, AS_OF)))}")
tue = date(2026, 12, 1)
print(f"  technicians on duty on {tue}:")
print(f"    draft (members of OnDutyTechnician): {', '.join(cliques(draft, draft.subjects(RDF.type, SAF.OnDutyTechnician)))}")
on_duty = sorted(n(rev.value(d, SAF.party)) for d in rev.subjects(RDF.type, SAF.DutyAssignment)
                 if rev.value(d, SAF.onDate).toPython() == tue)
print(f"    revised (DutyAssignment on that day): {', '.join(on_duty)}")
off = sorted(n(t) for t in rev.subjects(RDF.type, SAF.Technician) if n(t) not in on_duty)
print(f"    counterexample to 'every Technician is an OnDutyTechnician' on {tue}: {', '.join(off) or 'none'}")
for label, g in [("draft", draft), ("revised", rev)]:
    print(f"  {label} Refrigerator: {len(cliques(g, g.subjects(RDF.type, SAF.Refrigerator)))} individuals: "
          f"{'; '.join(cliques(g, g.subjects(RDF.type, SAF.Refrigerator)))}")
for label, g in [("draft", draft), ("revised", rev)]:
    w = sorted(n(x) for x in g.subjects(RDF.type, SAF.Asset) if (x, RDF.type, SAF.Warranty) in g)
    lot = sorted(n(x) for x in g.subjects(RDF.type, SAF.Component) if x == SAF.lot_301 or (x, SAF.memberOf, SAF.lot_301) in g)
    print(f"  {label}: warranties on the asset register: {len(w)} {w if w else ''}".rstrip()
          + f"; components to recall from lot_301: {len(lot)}" + (" (incl. lot_301 itself)" if "lot_301" in lot else ""))
def status(on):
    best = max((rev.value(s, SAF.validFrom).toPython(), n(rev.value(s, SAF.status)))
               for s in rev.subjects(SAF.ticket, SAF.ticket_304) if rev.value(s, SAF.validFrom).toPython() <= on)
    return f"{best[1]} since {best[0]}"
print(f"  ticket_304 status: draft types {sorted(n(t) for t in draft.objects(SAF.ticket_304, RDF.type) if 'Ticket' in str(t))}; "
      f"revised on 2026-11-25: {status(date(2026, 11, 25))}; on {AS_OF}: {status(AS_OF)}")

print(f"\n=== D. Identity over a part swap (FL340-2291, compressor replaced at visit_303 on 2026-10-27)")
for label, g in [("draft key (serial, compressorSerial)", draft), ("revised key (serial)", rev)]:
    names = [x for x in g.subjects(SAF.serial, Literal("FL340-2291"))]
    print(f"  {label}: {len(cliques(g, names))} individual(s): {'; '.join(cliques(g, names))}")
for label, g in [("draft", draft), ("revised", rev)]:
    a = g.value(SAF.ticket_101, SVC.forAsset)
    ws = sorted({w for w in g.objects(a, SAF.coveredBy)} | {w for w in g.subjects(SVC.coversAsset, a)}, key=str)
    if ws:
        w = ws[0]; f, t = g.value(w, SAF.validFrom).toPython(), g.value(w, SAF.validUntil).toPython()
        cover = f"{n(w)} {'IN FORCE' if f <= AS_OF <= t else 'ENDED'} ({f} to {t})"
    else:
        cover = "UNKNOWN (no warranty reaches this record)"
    f12 = sorted(n(t) for t in g.subjects(SAF.faultCode, Literal("F12"))
                 if (t, SVC.forAsset, a) in g or (t, SAF.concerns, a) in g)
    print(f"  {label}: ticket_101 -> {n(a)}; cover on {AS_OF}: {cover}; F12 tickets for this fridge: {len(f12)} ({', '.join(f12)})")
for on in [date(2026, 6, 12), tue]:
    parts = sorted(n(rev.value(i, SAF.part)) for i in rev.subjects(RDF.type, SAF.PartInstallation)
                   if (rev.value(i, SAF.whole), OWL.sameAs, SAF["FL340-2291"]) in rev and valid(rev, i, on))
    print(f"  revised: compressor in FL340-2291 on {on}: {', '.join(parts)}")

print("\n=== E. Review log for the draft (one row per asserted link)")
direct, anc, _, _, viol, _, _ = reviews["draft"]
rows = {r["edge"]: r["decision"] for r in csv.DictReader(open("review_decisions.csv"))}
for s, o in sorted(direct, key=lambda e: (n(e[0]), n(e[1]))):
    edge = f"{n(s)} < {n(o)}"
    checks = "".join(c for c in "RIUD" if any(b[0] == c for b in viol.get((s, o), []))) or "-"
    print(f"  {edge:32} fails {checks:4} {rows.get(edge, 'NO DECISION RECORDED')}")
