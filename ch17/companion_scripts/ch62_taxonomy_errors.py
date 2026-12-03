"""Chapter 62: METHONTOLOGY's evaluation activity, run as code. Gómez-Pérez's catalogue of taxonomy errors
(Ontological Engineering, 2004, Section 3.8.2) - inconsistency, incompleteness, redundancy - checked on three real
taxonomies: the Saffron pack, DUL 3.34 (pinned copy) and schema.org (data-vocabs copy). Semantic inconsistency
(classifying Airbus under Train) needs a person; everything else here is mechanical.
Run from code/lab-pack:  python labs/ch62_taxonomy_errors.py"""
from collections import defaultdict
from itertools import combinations
from rdflib import Graph, RDF, RDFS, OWL, URIRef, BNode
from rdflib.collection import Collection
def load(name):
    if name == "Saffron": return Graph().parse("pack/saffron-core.ttl") + Graph().parse("pack/data.ttl")
    if name == "DUL 3.34": return Graph().parse("labs/ch79/DUL-3.34.owl")
    return Graph().parse("/workspace/data-vocabs/schemaorg.ttl")
loc = lambda x: str(x).split("#")[-1].split("/")[-1]
def check(name):
    g = load(name)
    classes = {c for c in set(g.subjects(RDF.type, OWL.Class)) | set(g.subjects(RDF.type, RDFS.Class)) if isinstance(c, URIRef)}
    sup = defaultdict(set)
    for c, d in g.subject_objects(RDFS.subClassOf):
        if isinstance(c, URIRef) and isinstance(d, URIRef) and d != OWL.Thing and d != RDFS.Resource: sup[c].add(d)
    def ancestors(c):
        seen, todo = set(), list(sup[c])
        while todo:
            x = todo.pop()
            if x not in seen: seen.add(x); todo += sup[x]
        return seen
    anc = {c: ancestors(c) for c in classes | set(sup)}
    out = defaultdict(list)
    # inconsistency: circularity at distance 0, 1, n
    for c in anc:
        if c in sup[c]: out["circularity, distance 0"].append(loc(c))
        elif c in anc[c]: out["circularity, distance 1 or more"].append(loc(c))
    # disjointness as declared (pairwise and AllDisjointClasses)
    disj = set()
    for a, b in g.subject_objects(OWL.disjointWith): disj |= {(a, b), (b, a)}
    for n in g.subjects(RDF.type, OWL.AllDisjointClasses):
        ms = list(Collection(g, g.value(n, OWL.members)))
        disj |= {(a, b) for a in ms for b in ms if a != b}
    # inconsistency: common classes / common instances in disjoint decompositions
    for c in anc:
        for a, b in combinations(sorted(anc[c] | {c}, key=str), 2):
            if (a, b) in disj: out["common class in a disjoint decomposition"].append(f"{loc(c)} under {loc(a)} and {loc(b)}")
    types = defaultdict(set)
    for i, t in g.subject_objects(RDF.type):
        if t in anc or t in classes: types[i].add(t)
    for i, ts in types.items():
        allt = set(ts) | {x for t in ts for x in anc.get(t, ())}
        for a, b in combinations(sorted(allt, key=str), 2):
            if (a, b) in disj: out["common instance in a disjoint decomposition"].append(f"{loc(i)} in {loc(a)} and {loc(b)}")
        # redundancy: instance-of asserted for a class and for one of its superclasses
        for t in ts:
            for u in ts:
                if u != t and u in anc.get(t, ()): out["indirect repetition of instance-of"].append(f"{loc(i)}: {loc(t)} and {loc(u)}")
    # redundancy: indirect repetition of subclass-of
    for c in sup:
        for d in sup[c]:
            if any(d in anc[e] for e in sup[c] if e != d): out["indirect repetition of subclass-of"].append(f"{loc(c)} -> {loc(d)}")
    # incompleteness: sibling classes with no disjointness declared (disjoint knowledge omission, as candidates)
    kids = defaultdict(set)
    for c in sup:
        for d in sup[c]: kids[d].add(c)
    sib_groups = {p: ks for p, ks in kids.items() if len(ks) > 1}
    no_disj = [p for p, ks in sib_groups.items() if not any((a, b) in disj for a in ks for b in ks)]
    out["parents whose subclasses have no disjointness at all (candidates)"] = [f"{len(no_disj)} of {len(sib_groups)}"]
    # redundancy: identical formal definitions (same named superclasses and no other axioms on the class)
    sig = defaultdict(list)
    SDO = URIRef("https://schema.org/domainIncludes"); SDO2 = URIRef("http://schema.org/domainIncludes")
    own = defaultdict(set)
    for p_, c_ in list(g.subject_objects(RDFS.domain)) + list(g.subject_objects(SDO)) + list(g.subject_objects(SDO2)): own[c_].add(p_)
    for c in classes:
        restr = [d for d in g.objects(c, RDFS.subClassOf) if isinstance(d, BNode)] + list(g.objects(c, OWL.equivalentClass))
        if sup[c] and not own[c] and not restr: sig[frozenset(sup[c])].append(c)
    exh = len(list(g.subject_objects(OWL.disjointUnionOf))) + sum(1 for c, e in g.subject_objects(OWL.equivalentClass) if isinstance(e, BNode) and g.value(e, OWL.unionOf))
    print(f"\n== {name}: {len(classes)} classes, {sum(len(v) for v in sup.values())} named subclass-of links, {len(disj)//2} disjoint pairs")
    for k in ["circularity, distance 0", "circularity, distance 1 or more", "common class in a disjoint decomposition",
              "common instance in a disjoint decomposition", "indirect repetition of subclass-of", "indirect repetition of instance-of",
              "parents whose subclasses have no disjointness at all (candidates)"]:
        v = out.get(k, [])
        print(f"   {k:62} {len(v) if not k.startswith('parents') else v[0]:>8}   {'; '.join(v[:3]) if v and not k.startswith('parents') else ''}")
    same = [vs for vs in sig.values() if len(vs) > 1]
    print(f"   exhaustive decompositions declared (so external-instance errors are undetectable){'':0}{exh:>4}")
    print(f"   sibling groups with identical definitions (same parents, no own property or axiom) {len(same):>3}   "
          f"largest: {len(max(same, key=len)) if same else 0} under {[loc(x) for x in next(iter(sig.keys() if False else [k for k, v in sig.items() if v == max(same, key=len)]))] if same else ''}")
    if out.get("indirect repetition of subclass-of"): print("   all indirect repetitions:", "; ".join(out["indirect repetition of subclass-of"]))
for n in ("Saffron", "DUL 3.34", "schema.org"): check(n)
