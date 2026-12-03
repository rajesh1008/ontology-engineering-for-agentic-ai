# Section 5.3 Laboratory — SKOS, SKOS-XL, Integrity Rules & Mapping Closure

Accompanies **Section 5.3** of *The Ontology Engineering for Agentic AI Handbook*.

## Parts
- **Part A:** Multilingual SKOS lookup (`altLabel`, `hiddenLabel`, Hindi `@hi`) + intake gate rejecting paraphrases (`notation_not_in_scheme`) and raw labels (`label_sent_as_notation`).
- **Part B:** W3C **SKOS-XL** reified lexical entities (`skosxl:Label`, `skosxl:literalForm`, `skosxl:labelRelation`, label-level provenance) + normative `S55`–`S57` SPARQL CONSTRUCT dumb-down.
- **Part C:** W3C SKOS integrity rules `S13`, `S14` (`sh:uniqueLang`), and `S27` enforced via `pyshacl`.
- **Part D:** ROBOT/HermiT proof of transitive `skos:exactMatch` closure vs non-transitive `skos:closeMatch`.
