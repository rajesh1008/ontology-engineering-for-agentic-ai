# Lab: Safe Ontology Reuse and Modularisation (`ch03_s3_3_9_module_extraction`)

Companion executed laboratory for **Section 3.3.9** of *The Ontology Engineering for Agentic AI Handbook* (Definitive Mastery Edition).

## Learning Objectives
1. Compare five reuse strategies—**full import**, **MIREOT**, **BOT locality**, **TOP locality**, and **STAR ($\top\bot^*$) locality**—using **ROBOT v1.9.11** (OWL API + Syntactic Locality Module Extractor) and the **HermiT** OWL 2 DL reasoner.
2. Verify empirically that syntactically small MIREOT modules drop critical logical consequences (disjointness, existential/universal restrictions, equivalent-class definitions), causing silent inconsistency misses and wrong SPARQL answers.
3. Measure the formal boundary of **$\Sigma$-inseparability**: STAR and BOT preserve 100% of entailments and SPARQL answers strictly over the seed signature $\Sigma$, whereas queries asking for external subclasses outside $\Sigma$ require TOP or full import.
4. Trace syntactic $\bot$-locality, $\top$-locality, and STAR fixpoint extraction from first principles, including why omitting a property from $\Sigma$ makes universal restrictions $\forall r.C$ syntactically $\bot$-local.
5. Detect **cyclic imports** (`import_cycle_detected`) and **OWL 2 §3.4 diamond version conflicts** (`import_version_conflict`) in an import closure, and verify a refactored acyclic dependency graph.
6. Enforce **module contracts** via a **conservative-extension compatibility check** using HermiT entailment diffs over an exported signature $\Sigma_{\text{exp}}$.
7. Quantify **LLM semantic context-budget reduction** (`tiktoken` `cl100k_base`) for agent-specific semantic projections.

## Prerequisites
- Python 3.13 virtual environment (`../../.venv-labs`) with `rdflib==7.6.0`, `tiktoken==0.14.0`, and `pytest==9.2.0`.
- OpenJDK (Java 11+) and `../../tools/robot/robot.jar` (ROBOT v1.9.11, SHA-256 recorded in `FETCHED.txt`).
- Sibling lab folders `../ch02_s2_4_reference_sheet/`, `../ch03_s3_3_artifact_commitments/` (vendored PROV-O and team alignments), and `../ch03_s3_4_foundation_hooks/` (vendored BFO 2020 Core).

## Architecture
- `saffron_enterprise/saffron_enterprise_full.ttl` — Multi-department Saffron Enterprise OWL 2 DL ontology (Core Assets/Parties, Warranties/Claims, Field Dispatch/Fleet, Spare Parts/Warehouse, Billing/Finance, Compliance).
- `saffron_enterprise/saffron_abox_positive.ttl` — Consistent positive fixture (`saf:claim_391` triggers inferred `saf:CoveredClaim` membership).
- `saffron_enterprise/saffron_abox_negative.ttl` — Inconsistent negative fixture (`saf:claim_392` concerns `saf:comp_2291`, a `saf:Component`, clashing with `WarrantyClaim ⊑ ∀concernsAsset.Appliance` and `Appliance ⊥ Component`).
- `saffron_enterprise/modules/*.ttl` — Cyclic pair, diamond version-skew graph, clean refactored DAG, and safe vs breaking warranty module upgrades.
- `module_extraction_lab.py` — Runs Parts A–F, writes deterministic `run_output.txt` and `metrics.json`, and saves extracted modules under `extracted/`.
- `tests/test_module_extraction_lab.py` — Automated `pytest` regression suite verifying all positive and negative fixtures.

## Execution
```bash
cd labs/ch03_s3_3_9_module_extraction
../../.venv-labs/bin/python module_extraction_lab.py
../../.venv-labs/bin/pytest -v tests/test_module_extraction_lab.py
```

## Lab-Only Identifiers (Registered under U49)
- Instances (390 block): `saf:claim_391`, `saf:claim_392`, `saf:visit_391`.
- Classes & properties added for the multi-department enterprise modularisation fixture: `saf:DomainEntity`, `saf:Asset`, `saf:GasHob`, `saf:BurnerAssembly`, `saf:Agreement`, `saf:ExtendedWarranty`, `saf:InForceWarranty`, `saf:ExpiredWarranty`, `saf:RecallOrder`, `saf:ServiceRecord`, `saf:Claim`, `saf:WarrantyClaim`, `saf:CoveredClaim`, `saf:OutOfCoverageClaim`, `saf:GasSafetyClaim`, `saf:OperationalUnit`, `saf:DispatchZone`, `saf:RegionalHub`, `saf:FleetVehicle`, `saf:ServiceVan`, `saf:ElectricVan`, `saf:ToolKit`, `saf:GasTestingKit`, `saf:RoutePlan`, `saf:ShiftSchedule`, `saf:Facility`, `saf:Warehouse`, `saf:CentralDepot`, `saf:Supplier`, `saf:DepotStockItem`, `saf:PurchaseOrder`, `saf:StockTransfer`, `saf:BinLocation`, `saf:FinancialDocument`, `saf:Invoice`, `saf:CreditNote`, `saf:PaymentReceipt`, `saf:TaxLine`, `saf:CostCentre`, `saf:LedgerEntry`, `saf:ComplianceRecord`, `saf:ComplianceAudit`, `saf:SafetyIncident`, `saf:CalibrationRecord`, and their associated properties.
- Module ontology IRIs: `https://example.org/saffron-enterprise`, `https://example.org/saffron-mod/{kernel,dispatch,warranty,dispatch-cyclic,warranty-cyclic,booking-app-skew,booking-app-clean}`.
- New check outcomes (registered under U50): `import_cycle_detected`, `import_version_conflict`.

## Engineering Limitations
- Part F checks atomic concept subsumptions over $\Sigma_{\text{exp}}$ using HermiT; general deductive conservative-extension checking over arbitrary complex OWL 2 DL class expressions is undecidable (Lutz, Walther & Wolter, 2007; Cuenca Grau et al., 2008).
- Token counts measure canonicalised Turtle with registered prefixes under `tiktoken` `cl100k_base`; exact token counts vary across serialisations (Manchester syntax, Functional-Style syntax, JSON-LD) and tokenisers.

## Extension Exercises
1. Remove `saf:concernsAsset` from the Part C seed signature and re-run: observe how BOT and STAR drop `WarrantyClaim ⊑ ∀concernsAsset.Appliance` and why Q2 stops detecting the clash.
2. Add `saf:Refrigerator` to $\Sigma_{\text{elig}}$ and compare STAR vs BOT vs TOP on Q3.
3. Run ROBOT `extract --method MIREOT --intermediates minimal` vs `--intermediates none` on BFO 2020 and inspect the difference in intermediate classes.
