"""Chapter 78: one n-ary fact in three encodings from Gangemi and Presutti's list - StatementReification (RDF
reification), Situation, and NameNesting - then the same question asked of each, before and after a second
certification for the same person arrives. Teaching data (fictional).  Run from code/lab-pack:  python labs/ch78_nary.py"""
from rdflib import Graph, Namespace, Literal, RDF, XSD, BNode
E = Namespace("https://example.org/nary#"); D = lambda s: Literal(s, datatype=XSD.date)
CERTS = [("C-17", "2025-01-10", "2026-01-09"), ("C-31", "2026-02-01", "2027-01-31")]   # Meera, gas work, two periods
def build(n):
    reif, sit, nest = Graph(), Graph(), Graph()
    for cid, start, end in CERTS[:n]:
        st = E["stmt_" + cid]                                   # reification: the binary triple, then its context
        reif.add((E.Meera, E.certifiedFor, E.GasIntervention))
        for p, o in ((RDF.type, RDF.Statement), (RDF.subject, E.Meera), (RDF.predicate, E.certifiedFor),
                     (RDF.object, E.GasIntervention), (E.validFrom, D(start)), (E.validThrough, D(end)), (E.issuer, E.Register)):
            reif.add((st, p, o))
        c = E[cid]                                              # situation: an individual for the occurrence
        for p, o in ((RDF.type, E.CertificationSituation), (E.hasAgent, E.Meera), (E.hasScope, E.GasIntervention),
                     (E.validFrom, D(start)), (E.validThrough, D(end)), (E.hasIssuer, E.Register)):
            sit.add((c, p, o))
        nest.add((E.Meera, E.certifiedForGasFrom, D(start)))    # name nesting: arity pushed into property names
        nest.add((E.Meera, E.certifiedForGasThrough, D(end)))
    return {"reification": reif, "situation": sit, "name nesting": nest}
Q = {"reification": """SELECT ?f ?t WHERE { ?s a rdf:Statement ; rdf:subject e:Meera ; rdf:predicate e:certifiedFor ;
        rdf:object e:GasIntervention ; e:validFrom ?f ; e:validThrough ?t FILTER(?f <= ?d && ?d <= ?t) }""",
     "situation": """SELECT ?f ?t WHERE { ?c a e:CertificationSituation ; e:hasAgent e:Meera ; e:hasScope e:GasIntervention ;
        e:validFrom ?f ; e:validThrough ?t FILTER(?f <= ?d && ?d <= ?t) }""",
     "name nesting": """SELECT ?f ?t WHERE { e:Meera e:certifiedForGasFrom ?f ; e:certifiedForGasThrough ?t FILTER(?f <= ?d && ?d <= ?t) }"""}
P = "PREFIX e: <https://example.org/nary#> PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
for n in (1, 2):
    print(f"== {n} certification(s) for Meera; question: valid for gas work on 2025-06-01? on 2026-06-01? on 2026-01-20?")
    for name, g in build(n).items():
        ans = []
        for day in ("2025-06-01", "2026-06-01", "2026-01-20"):
            rows = list(g.query(P + Q[name].replace("?d", f'"{day}"^^<http://www.w3.org/2001/XMLSchema#date>')))
            ans.append(f"{day}: {'yes' if rows else 'no'}{' (' + str(len(rows)) + ' matches)' if len(rows) > 1 else ''}")
        print(f"   {name:13} {len(g):2} triples   " + "   ".join(ans))
