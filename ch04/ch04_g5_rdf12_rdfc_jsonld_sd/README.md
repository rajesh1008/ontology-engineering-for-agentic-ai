# Chapter 4 Gap-Fill G5 Lab — RDFC-1.0, JSON-LD 1.1, RDF 1.2 & Served SD/VoID/DCAT 3

Executable companion laboratory for Sections 4.1.8, 4.1.9, 4.1.12, 4.2.5 and 4.2.12 (`R026` EPUB / `R027` Records):
- **Part A:** W3C RDFC-1.0 canonicalisation (`pyoxigraph 0.5.13` `CanonicalizationAlgorithm.RDFC_1_0` + `pyld 3.3.0` `URDNA2015`).
- **Part B:** W3C JSON-LD 1.1 scoped contexts, `@protected` term guards and framing (`pyld 3.3.0`).
- **Part C:** W3C RDF 1.2 triple terms (`<<( s p o )>>`), explicit `rdf:reifies`, annotation syntax `{| ... |}`, directional language-tagged strings (`@ar--rtl`), SPARQL 1.2 query, and `rdflib 7.6.0` `VERSION "1.2"` fail-early check (closes U59).
- **Part D:** Live ephemeral HTTP `GET /sparql` serving SPARQL 1.1 Service Description + VoID + DCAT 3, dual-parsed by `rdflib 7.6.0` and `pyoxigraph 0.5.13`.

## Run
```bash
.venv-labs/bin/python labs/ch04_g5_rdf12_rdfc_jsonld_sd/rdf12_rdfc_jsonld_sd_lab.py
.venv-labs/bin/pytest -q labs/ch04_g5_rdf12_rdfc_jsonld_sd/tests/test_rdf12_rdfc_jsonld_sd_lab.py
```
