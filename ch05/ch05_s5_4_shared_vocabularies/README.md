# Section 5.4 Laboratory — Integrated Shared Vocabularies (PROV-O, OWL-Time, SOSA/SSN, QUDT, DCAT 3, DQV, ODRL 2.2)

Accompanies **Section 5.4** of *The Ontology Engineering for Agentic AI Handbook* (completing Chapter 5).

## Parts
- **Part A (PROV-O):** Agent booking decision trace with human delegation (`prov:actedOnBehalfOf`) and pinned ontology version.
- **Part B (OWL-Time):** Half-open `time:ProperInterval` boundary check proving `time:intervalMeets` vs a 1-day coverage gap.
- **Part C (SOSA/SSN + QUDT):** IoT fridge thermistor observations with QUDT °F → °C conversion (`49.1 °F` → `9.5 °C`, triggering fault `F12`).
- **Part D (DCAT 3 + DQV):** Versioned dataset catalogue entry gated by `dqv:QualityMeasurement` (`0.985 >= 0.95`).
- **Part E (ODRL 2.2):** Machine-readable agent policy enforcing purpose-constrained `odrl:Permission` + `odrl:Duty` vs overriding `odrl:Prohibition`.
- **Part F (Allow-List Linter):** Catches unapproved local twin (`saf:bulletinTitle` → `dcterms:title`).
