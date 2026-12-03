# Section 5.2 Laboratory (Required Mastery Lab 2) — OWL 2 Modelling Workshop, Keys vs SHACL & ROBOT Explain Justifications

Accompanies **Section 5.2** of *The Ontology Engineering for Agentic AI Handbook*.

## What It Proves
- **Part A:** Property chains (`concerns ∘ ofModel ⊑ concernsModel`), `owl:hasValue` (`OpenTicket`), and live HermiT rejection of OWL 2 DL global non-simple-role violations (declaring a chained property `owl:FunctionalProperty`).
- **Part B:** `owl:hasKey (saf:serialNumber)` merging duplicate IRIs (`unit_521_dup` inherits `Fridge`), inconsistency once `owl:differentFrom` is added, and a `pyshacl` `sh:sparql` cross-node uniqueness gate catching duplicate serials before identity expansion.
- **Part C:** The vacuous `owl:allValuesFrom` trap (`EmptyVisit` with 0 assignees satisfies `OnlyGasTechVisit`), fixed by the **closure pattern** (`∃ ⊓ ∀`), plus `owl:oneOf` enumeration with and without `owl:AllDifferent`.
- **Part D:** Live **ROBOT v1.9.11 `explain` (HermiT)** minimal justifications (MUPS) for both **unsatisfiability** (`BadCombinedEntity`) and **inconsistency** (ETL bug `tech_ravi a Fridge`), followed by surgical ABox repair verified consistent.

## Lab-Only Identifiers (U49)
- Canonical Saffron IDs: `unit_FL340_2291` (`FL340-2291`), `tech_ravi`.
- Lab-only 520-block identifiers: `ticket_521`, `unit_521_dup`, `visit_521_empty`, `visit_522_gas`, `status_521_unknown`, `model_FL340`.

## Running
```bash
../../.venv-labs/bin/python owl_workshop_lab.py
../../.venv-labs/bin/pytest -q
```
