# Section 5.1 Laboratory — Formal Knowledge Representation, Description Logics & OWL 2 Primer (Required Mastery Lab 1)

This laboratory accompanies **Section 5.1** of *The Ontology Engineering for Agentic AI Handbook* (Definitive Mastery Edition).

## What It Proves
1. **Part A — First-Principles Miniature $\mathcal{ALC}$ Tableau Prover (`dl_owl_primer_lab.py`):** implements NNF conversion, GCI absorption, deterministic $\sqcap/\forall$ expansion, nondeterministic $\sqcup$ branching, fresh $\exists$-witness generation with subset blocking, and clash detection; proves subsumption via unsatisfiability reduction, finds an open-world finite counter-model, and detects an incoherent class (`GhostApplianceCustomer`).
2. **Part B — First-Principles Miniature $\mathcal{EL}$ Consequence-Based Classifier (`CR1`–`CR5`):** classifies Saffron's $\mathcal{EL}$ hierarchy including transitive `partOf` role composition (`RefrigerantValve ⊑ FridgeComponent`) and `CoveredFridge ⊑ CoveredAppliance` in deterministic polynomial time with zero branches.
3. **Part C — Live Engine Showdown (ROBOT v1.9.11 HermiT vs ELK vs Python `owlrl` vs `pyshacl`):** contrasts OWL 2 DL, OWL 2 EL, OWL 2 RL, and closed-world SHACL on the same Saffron ontology; proves incoherence vs inconsistency, OWA vs SHACL completeness, and non-UNA `owl:sameAs` vs `owl:differentFrom`.
4. **Part D — Five-Syntax W3C OWL 2 Conversion & Round-Trip (`ROBOT convert`):** converts between Turtle (`.ttl`), Functional-Style Syntax (`.ofn`), Manchester Syntax (`.omn`), OWL/XML (`.owx`), and RDF/XML (`.owl`) and verifies identical HermiT entailments after round-trip.
5. **Part E — Direct Semantics Punning Isolation (HermiT):** verifies that punning `saf:Fridge` as both `owl:Class` and `saf:ProductLine` individual keeps class and individual interpretations disjoint under Direct Semantics.

## Lab-Only Identifiers (U49 Registry)
- Canonical Saffron identifiers used unchanged from §2.4.2: `cust_anita_k`, `unit_FL340_2291` (`FL340-2291`), `unit_AW7_0817` (`AW7-0817`), `w_std_2291`, `xw_5530`, `tech_ravi`.
- Lab-only 510-block identifiers: `ticket_511`, `ticket_512`, `unit_512_a`, `unit_512_b`, `valve_511`, `bad_511`, `manual_fl340`, `fridge_alias`.

## Running
```bash
../../.venv-labs/bin/python dl_owl_primer_lab.py
../../.venv-labs/bin/pytest -q
```
