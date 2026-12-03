"""Chapter 62: generate METHONTOLOGY's ad hoc binary relation table (name, source concept, max cardinality,
target concept, mathematical properties, inverse) from the formal model, and diff it against the first-cut
intermediate representation written in the chapter.   Run from code/lab-pack:  python labs/ch62_ir.py"""
from rdflib import Graph, RDF, RDFS, OWL
g = Graph().parse("pack/saffron-core.ttl"); SAF = "https://example.org/saffron#"
loc = lambda x: str(x).split("#")[-1] if x is not None else "-"
rows = {}
for p in sorted(g.subjects(RDF.type, OWL.ObjectProperty), key=str):
    if not str(p).startswith(SAF): continue
    inv = g.value(p, OWL.inverseOf) or next(g.subjects(OWL.inverseOf, p), None)
    math = [m for m, t in (("symmetric", OWL.SymmetricProperty), ("transitive", OWL.TransitiveProperty)) if (p, RDF.type, t) in g]
    rows[loc(p)] = (loc(g.value(p, RDFS.domain)), "1" if (p, RDF.type, OWL.FunctionalProperty) in g else "N",
                    loc(g.value(p, RDFS.range)), ",".join(math) or "-", loc(inv))
print(f"Ad hoc binary relation table generated from saffron-core 0.4.0 ({len(rows)} relations):")
print(f"  {'relation':16} {'source':15} {'max':3} {'target':15} {'math':6} inverse")
for r, (s, c, t, m, i) in rows.items(): print(f"  {r:16} {s:15} {c:3} {t:15} {m:6} {i}")
# the first-cut IR from the chapter text (relation: source, target)
FIRST_CUT = {"concerns": ("ServiceTicket", "Appliance"), "covers": ("Warranty", "Appliance"),
             "assignedTo": ("ServiceTicket", "Technician"), "certifiedFor": ("Technician", "ProductFamily")}
print("\nDrift between the chapter's first-cut IR and the formal model:")
for r, (s, t) in FIRST_CUT.items():
    if r not in rows:
        flipped = [k for k, v in rows.items() if (v[0], v[2]) == (t, s)]
        print(f"  {r:13} not in the model" + (f"; the model has the reverse direction: {flipped}" if flipped else ""))
    elif (rows[r][0], rows[r][2]) != (s, t):
        print(f"  {r:13} IR says {s} -> {t}; model says {rows[r][0]} -> {rows[r][2]}")
    else: print(f"  {r:13} agrees")
print("\nInverse pairs:")
pairs = [(r, v[4]) for r, v in rows.items() if v[4] != "-" and v[4] in rows and r < v[4]]
for a, b in pairs:
    A, B = rows[a], rows[b]
    if "-" in (A[0], A[2], B[0], B[2]):
        print(f"  {a}/{b}: one side declares no source or target; the inverse axiom is the only place they are stated")
    elif (B[0], B[2]) != (A[2], A[0]): print(f"  {a}/{b}: CONTRADICT ({A[0]}->{A[2]} vs {B[0]}->{B[2]})")
    else: print(f"  {a}/{b}: mirror correctly")
