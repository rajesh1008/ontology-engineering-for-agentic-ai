# Chapter 7 Powerhouse Lab — SPARQL 1.2, OBDA, ASP, Datalog, DRed, Stream & Paraconsistent Reasoning

Executable companion laboratory for Chapter 7 (`R028` EPUB / `R029` Records):
- **Part A:** W3C SPARQL 1.2 (`pyoxigraph 0.5.13`), transactional SPARQL Update, and live HTTP federated `SERVICE` filter pushdown (99.6% row reduction).
- **Part B:** OBDA / DL-Lite_R `PerfectRef` First-Order query rewriting into SQLite `UNION` with zero RDF materialisation.
- **Part C:** Potassco `clingo 5.8.3` Answer Set Programming: non-monotonic default/defeasible warranty retraction, stratified recursive Datalog bill-of-materials, and Contrary-to-Duty (CTD) deontic escalation.
- **Part D:** Deductive vs abductive vs inductive reasoning + autoepistemic `K` / Local Closed-World predicate evaluation.
- **Part E:** Incremental reasoning (DRed Delete-and-Rederive) + provenance semiring `(K, +, ×)` polynomial tracking.
- **Part F:** RSP-QL 15-minute sliding window stream processor + Belnap 4-valued paraconsistent logic (zero explosion).
- **Part G:** Multi-engine showdown comparing ROBOT HermiT, ROBOT ELK and OWL-RL live.

## Run
```bash
.venv-labs/bin/python labs/ch07_sparql_reasoning_beyond_owl/sparql_reasoning_lab.py
.venv-labs/bin/pytest -q labs/ch07_sparql_reasoning_beyond_owl/tests/test_sparql_reasoning_lab.py
```
