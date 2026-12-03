# Sections 3.2.4–3.2.6 Laboratory (Gap-Fill G4) — Mereology, Ontological Dependence & Worked OntoUML-to-OWL/SHACL Compilation

Accompanies **Sections 3.2.4–3.2.6** of *The Ontology Engineering for Agentic AI Handbook*.

## Parts
- **Part A (Mereology):** Separates transitive functional `componentOf` from non-transitive `memberOf` and `anatomicalPartOf` in HermiT, proving the transitivity fallacy is blocked (`igniter ∉ warehouse`, `ravi_arm ∉ team_pune`) while irreflexive proper parthood rejects self-parts.
- **Part B (Ontological Dependence):** Contrasts Specific Existential Dependence (non-migrating `inheresIn` on `TemperatureQuality`, enforced by HermiT `FunctionalProperty` + `pyshacl` bearer gate) against Generic Existential Dependence (`Appliance ⊑ ∃hasCompressor.Compressor`).
- **Part C (OntoUML → OWL 2 DL + SHACL):** Compiles a declarative Saffron OntoUML model (Kinds, Subkinds, Phase partition, Roles, Category, RoleMixin, Relators) into gUFO-aligned OWL 2 DL (verified with HermiT for phase overlap & dual-Kind clashes) AND SHACL Core shapes (catching incomplete Relator mediation `< 2` and phaseless appliances).

## Lab-Only Identifiers (U49)
- Canonical Saffron IDs: `cust_anita_k`, `unit_FL340_2291`, `unit_AW7_0817`, `tech_ravi`.
- Lab-only 320-block IDs: `valve_321`, `comp_321`, `igniter_321`, `lot_321`, `warehouse_pune`, `ravi_arm_321`, `team_pune`, `temp_q_321`, `orphan_q_321`, `rel_cust_321`, `bad_rel_321`.
