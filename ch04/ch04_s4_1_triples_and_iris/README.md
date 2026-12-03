# Section 4.1 lab: triples, IRIs, literals, serializations, blank nodes and named graphs (fictional Saffron data)

Run from this folder with the book's lab environment; the sibling lab folders `ch02_s2_4_reference_sheet/`,
`ch03_s3_1_five_distinctions/` and `ch03_s3_4_foundation_hooks/` must sit next to this one:

    python triples_and_iris.py > run_output.txt

Executed on the box 2026-12-02 (IST, UTC+5:30) with Python 3.13.5 and rdflib 7.6.0. Three consecutive runs produced
byte-identical output (sha256 recorded in the book's records). No language model is called and no network request is made
at run time; the HTTP records in `fetched/` were obtained beforehand (see FETCHED.txt).

Files:
- triples_and_iris.py, run_output.txt
- fixtures/: the ownership slice in Turtle three ways (two prefix labels; an http namespace), three JSON-LD payloads,
  an untyped warranty export, labels and values, a visit with blank-node quantities and a later correction,
  RDF 1.1 reification and RDF 1.2 Turtle examples (a triple term with an annotation; a directional language string), an extraction batch, a JSON-LD tool payload, and the approved predicate list v1.
- fetched/: response headers and bodies for three BFO PURLs (see FETCHED.txt).

Parts:
- A: term kinds by position, datatypes, the TBox/ABox split, Anita's triples as N-Triples, Chapter 3's distinctions as triples.
- B: prefix labels vs namespaces; one-character IRI changes; two names for one fridge; BFO_0000015 as a name;
  ontology IRI vs version IRI vs bytes (pinned copy, the file behind the version IRI, the file behind the ontology IRI).
- C: typed vs untyped dates under a SPARQL filter; value vs term equality; an ill-typed date; language tags; an RDF 1.2 directional string.
- D: one slice through Turtle, N-Triples, JSON-LD, RDF/XML and TriG; three JSON-LD payloads checked by isomorphism.
- E: blank nodes across parses, a later write, skolemization.
- F: a dataset with four named graphs; graph-scoped questions; TriG and N-Quads round trips; RDF 1.1 reification; RDF 1.2 Turtle.
- G: the predicate intake gate (admitted / predicate_not_approved / context_minted_predicate).
All identifiers in the 500 block (bulletin_501, claim_501, claim_502), W-std-9999 and the saffron-graph IRIs are lab-only.
