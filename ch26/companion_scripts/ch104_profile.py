"""Chapter 104: adopt schema.org as a *profile*, generated outward from the official Saffron graph.
1. Check every term in labs/ch104/profile.yaml against the schema.org vocabulary file (does it exist? is the
   mapped Saffron class inside the property's domainIncludes, allowing for schema.org subclasses?).
2. Generate JSON-LD for the product side, and account for every Saffron triple about a mapped class:
   published, deliberately not published, blocked by a domain check, or with no profile entry."""
import collections, json, yaml
from rdflib import Graph, Namespace, RDF, RDFS, Literal
from rdflib.namespace import SKOS
SAF = Namespace("https://example.org/saffron#"); S = Namespace("https://schema.org/")
V = Graph().parse("labs/ch104/schemaorg-current-https.ttl")
P = yaml.safe_load(open("labs/ch104/profile.yaml"))
G = Graph()
for f in ["pack/saffron-core.ttl", "pack/data.ttl"]: G.parse(f)
def supers(c):
    out, todo = set(), [c]
    while todo:
        x = todo.pop()
        if x in out: continue
        out.add(x); todo += list(V.objects(x, RDFS.subClassOf))
    return out
print(f"schema.org vocabulary: {len(V):,} triples, {len(set(V.subjects(RDF.type, RDFS.Class))):,} classes, "
      f"{len(set(V.subjects(RDF.type, RDF.Property))):,} properties")
print("\nStep 1 - terms in the profile:")
ok_cls = {}
for sc, tc in P["classes"].items():
    exists = (S[tc], RDF.type, RDFS.Class) in V
    ok_cls[sc] = S[tc] if exists else None
    print(f"   class    saf:{sc:14s} -> schema:{tc:22s} {'exists' if exists else 'MISSING'}")
ok_prop = {}
for sp, (tp, kind) in P["properties"].items():
    exists = (S[tp], RDF.type, RDF.Property) in V
    dom = set(V.objects(S[tp], S.domainIncludes))
    srcs = [c for c in G.objects(SAF[sp], RDFS.domain)]
    if not srcs:   # no declared domain: use the mapped classes whose instances actually carry the property
        srcs = sorted({SAF[c] for c in ok_cls for x in G.subjects(RDF.type, SAF[c]) if (x, SAF[sp], None) in G})
    verdicts = []
    for c in srcs:
        tc = ok_cls.get(str(c).split("#")[1])
        verdicts.append((str(c).split("#")[1], tc is not None and bool(supers(tc) & dom)))
    rng = set(V.objects(S[tp], S.rangeIncludes)); rn = sorted(str(r).split("/")[-1] for r in rng)
    if kind == "label": r_ok = S.Text in rng
    elif kind == "literal": r_ok = bool(rng & {S.Text, S.Date, S.DateTime})
    else:
        tgt = [str(r).split("#")[1] for r in G.objects(SAF[sp], RDFS.range)]
        r_ok = all(ok_cls.get(t) is not None and bool(supers(ok_cls[t]) & rng) for t in tgt)
    verdicts.append(("range " + "/".join(rn), r_ok))
    ok_prop[sp] = exists and all(v for _, v in verdicts)
    vd = ", ".join(f"{c} {'ok' if v else 'FAILS'}" if c.startswith("range") else f"{c} {'in domain' if v else 'NOT in domain'}" for c, v in verdicts) or "(no Saffron domain)"
    print(f"   property saf:{sp:14s} -> schema:{tp:26s} {'exists' if exists else 'MISSING':8s} {vd}")
    if exists and not all(v for _, v in verdicts):
        print(f"            schema:{tp} domainIncludes: {sorted(str(d).split('/')[-1] for d in dom)}")

print("\nStep 2 - generate outward, and account for every triple about a mapped class:")
acct = collections.Counter(); examples = collections.defaultdict(set); docs = []
for sc, tc in ok_cls.items():
    for s in G.subjects(RDF.type, SAF[sc]):
        doc = {"@context": "https://schema.org", "@type": str(tc).split("/")[-1], "@id": str(s).replace(str(SAF), "https://saffron.example/id/")}
        for p, o in G.predicate_objects(s):
            if p == RDF.type or p in (RDFS.label, SKOS.prefLabel, RDFS.comment): continue
            ln = str(p).split("#")[1]
            if ln in P["not_published"]: acct["not published (by decision)"] += 1; examples["not published (by decision)"].add(ln); continue
            if ln not in P["properties"]: acct["no profile entry"] += 1; examples["no profile entry"].add(ln); continue
            if not ok_prop[ln]: acct["blocked by domain/range check"] += 1; examples["blocked by domain/range check"].add(ln); continue
            tp, kind = P["properties"][ln]
            val = (str(o) if kind == "literal" else str(G.value(o, SKOS.prefLabel) or G.value(o, RDFS.label) or o) if kind == "label"
                   else {"@id": str(o).replace(str(SAF), "https://saffron.example/id/")})
            doc.setdefault(tp, []).append(val); acct["published"] += 1
        docs.append(doc)
for k in ["published", "not published (by decision)", "blocked by domain/range check", "no profile entry"]:
    print(f"   {k:30s} {acct[k]:4d}  {sorted(examples[k]) if examples[k] else ''}")
empty = [d for d in docs if len(d) == 3]
print(f"   documents with nothing but a type and an id: {len(empty)} ({collections.Counter(d['@type'] for d in empty)})")
docs = [d for d in docs if len(d) > 3]
print(f"   JSON-LD documents generated: {len(docs)} ({collections.Counter(d['@type'] for d in docs)})")
ex = next(d for d in docs if d["@type"] == "IndividualProduct")
print("\n   example:", json.dumps(ex, indent=None)[:400])
json.dump(docs, open("outputs/ch104_markup.jsonld", "w"), indent=1)
