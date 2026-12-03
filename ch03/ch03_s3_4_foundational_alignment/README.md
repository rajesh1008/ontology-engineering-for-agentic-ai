# Lab: Deep Foundational Commitments and Cross-Foundation Alignment Proofs (`ch03_s3_4_foundational_alignment`)

Companion executed laboratory for **Sections 3.4.3–3.4.6 (Gap-Fill G2)** of *The Ontology Engineering for Agentic AI Handbook* (Definitive Mastery Edition).

## Learning Objectives
1. Model and validate **BFO 2020** realisable entities—**dispositions** (`BFO_0000016`), **functions** (`BFO_0000034`), and **roles** (`BFO_0000023`)—against **qualities** (`BFO_0000019`) using HermiT OWL 2 DL reasoning, and verify the ISO/IEC 21838-2:2021 removal of BFO 2.0 `process profile` (`BFO_0000144`) in favour of `history` (`BFO_0000182`).
2. Model **DOLCE/DUL** individual **qualities** (`dul:Quality`) versus shared **quality regions** (`dul:Region`) and **information objects** (`dul:InformationObject`) versus **realizations** (`dul:InformationRealization`).
3. Model **UFO/gUFO** **relators** (`gufo:Relator`), **extrinsic modes** (`gufo:ExtrinsicMode` capturing UFO-C reciprocal social commitments and claims), **intrinsic modes** (`gufo:IntrinsicMode`), and **qualities** (`gufo:Quality`).
4. Prove empirically with **HermiT** why seemingly natural `owl:equivalentClass` mappings across foundations (`bfo:continuant ≡ dul:Object` + `bfo:quality ≡ dul:Quality`, or `bfo:GDC ≡ dul:InformationEntity` + `bfo:material_entity ≡ dul:PhysicalObject`) trigger logical inconsistency and unsatisfiable classes.

## Execution
```bash
cd labs/ch03_s3_4_foundational_alignment
../../.venv-labs/bin/python foundational_alignment_lab.py
../../.venv-labs/bin/pytest -v tests/test_foundational_alignment_lab.py
```

## Lab-Only Identifiers (Registered under U49)
- BFO/DUL/gUFO alignment test classes & instances (340 block): `saf:CoolingFunction`, `saf:SealLeakDisposition`, `saf:TechnicianRole`, `saf:InternalTempQuality`, `saf:fn_cool_2291`, `saf:disp_leak_2291`, `saf:role_tech_ravi`, `saf:qual_temp_2291`, `saf:temp_q_2291`, `saf:temp_q_2295`, `saf:reg_4_0C`, `saf:W-std-2291_text`, `saf:W-std-2291_pdf_copy`, `saf:SaffronOrg`, `saf:commitment_repair_2291`, `saf:claim_cover_2291`, `saf:skill_gas_ravi`, `saf:temp_mode_2291`, `saf:q_test_341`, `saf:printed_manual_341`.
