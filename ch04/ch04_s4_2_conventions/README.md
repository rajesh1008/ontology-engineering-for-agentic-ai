# Section 4.2 lab: naming, prefix, datatype, calendar, graph-layout and durable-reference conventions (fictional Saffron data)

Run from this folder with the book's lab environment (`.venv-labs`: Python 3.13.5, rdflib 7.6.0, owlrl 7.6.2, pySHACL 0.40.2); the sibling folder
`../ch02_s2_4_reference_sheet/` (the reference sheet) must sit next to this one:

    python conventions.py > run_output.txt

Executed on the box 2026-12-02 (IST, UTC+5:30). Three consecutive runs produced byte-identical output. No language model is called and no
network request is made at run time; the specification pages in `fetched/` were retrieved beforehand over HTTPS (see FETCHED.txt) and the script
only checks that the sentences and terms it relies on occur in them.

Parts:
- A: a naming policy as code, run on the 42 saf: IRIs of the reference sheet and on a batch of eight candidate IRIs.
- B: a prefix registry (with a retired namespace) checked against five Turtle files; SPARQL with a wrongly bound PREFIX.
- C: four layouts of one Turtle stanza, isomorphism and a readability lint.
- D: what OWL 2's datatype map lists (read from the saved specification); numbers and booleans as the parser stores them.
- E: calendar days and instants: five literals, equality versus sameTerm, lexical-form normalization, and a warranty boundary under three mapper policies.
- F: NFC, dash versus hyphen, a Cyrillic lookalike, a byte-order mark through six parse calls, a UTF-16 copy.
- G: a five-graph dataset, a role-based write gate, union versus named reads, SHACL-gated promotion with a provenance record, and a VoID / SPARQL Service Description generated from the data.
- H: blank nodes across parses and serializations, skolemization, a natural-key IRI, a relative IRI under two bases, and a citation check.
- I: a mistyped serial: deprecation, replacement chains and a loop, a migration, and owl:sameAs versus replacement under OWL 2 RL.

Lab-only identifiers (not on the reference sheet): saf:w1-w5 (calendar fixture), saf:r1-r6 (numbers), saf:b1-b6 (booleans), saf:mention_501, saf:mention_502,
saf:promotion_001, saf:FL304-2290 (the mistyped serial), saf:a/b/c, saf:W-65483fa1be and saf:W-ac07cfc1b5 (key-hash warranties), saf0: (a retired prefix),
the run graph gr:run/r-2026-12-02-001, the graph IRIs under https://example.org/saffron-graph/, and the example-only files written in memory.
