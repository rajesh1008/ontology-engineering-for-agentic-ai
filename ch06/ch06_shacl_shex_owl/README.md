# Chapter 6 Required Mastery Lab 8 — OWL 2 DL vs SHACL vs ShEx 2.1

Executable companion laboratory for Sections 6.1 and 6.2 (`R027` EPUB / `R028` Records):
- **Part A:** Live 3-way showdown on identical Saffron fixtures using ROBOT v1.9.11 (HermiT OWL 2 DL), `pyshacl 0.40.2` (SHACL Core Open & Closed), and `pyrudof 0.3.43` (ShEx 2.1 `CLOSED`).
- **Part B:** SHACL Core + SHACL-SPARQL guardrails (`sh:qualifiedValueShape` + `sh:nodeKind`, cross-graph certification join, `sh:Warning` 2017 strict vs tolerant policy, and pre-merge duplicate serial detection).
- **Part C:** SHACL-AF derivation rules (`sh:SPARQLRule` + `sh:TripleRule`) written into a disposable inferred graph delta.
- **Part D:** Shared `as_of` decision-time parity between SHACL-SPARQL and SPARQL `ASK` across inside/outside/missing-end-date fixtures.

## Run
```bash
.venv-labs/bin/python labs/ch06_shacl_shex_owl/shacl_shex_owl_lab.py
.venv-labs/bin/pytest -q labs/ch06_shacl_shex_owl/tests/test_shacl_shex_owl_lab.py
```
