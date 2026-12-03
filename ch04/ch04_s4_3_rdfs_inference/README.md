# Lab: RDFS Formal Semantics, Entailment Regimes and SHACL Interactions (`ch04_s4_3_rdfs_inference`)

Companion executed laboratory for **Section 4.3** of *The Ontology Engineering for Agentic AI Handbook* (Definitive Mastery Edition).

## Learning Objectives
1. Trace formal W3C RDFS entailment rules (`rdfs2`, `rdfs3`, `rdfs5`, `rdfs7`, `rdfs9`, `rdfs11`) and separate domain-relevant inferences from RDF/RDFS vocabulary/axiomatic noise.
2. Verify empirically that multiple `rdfs:domain` and `rdfs:range` declarations are **conjunctive (intersection)**, not disjunctive.
3. Compare **simple entailment**, **SPARQL 1.1 query-time property paths** (`a/rdfs:subClassOf*`), and **materialised RDFS closure**, including why deleting an inferred triple fails to survive recomputation.
4. Reproduce four classic RDFS traps: over-specific domain promotion (`note_431 → ServiceTicket`), range misclassification (`tech_ravi → Appliance`, `leaflet_431 → EligibilitySituation`), subproperty historical-data leakage, and silent loading of unknown typo predicates (`saf:ownss` → `typo_property_loaded`).
5. Demonstrate the **RDFS + SHACL range-masking hazard** (`pySHACL 0.40.2`): running `inference="rdfs"` before validation masks `range_used_as_guard` with a false green tick, and `inplace=True` mutates the caller's graph in place.
6. Measure **RDF lists (`rdf:List`)** versus **repeated predicates** versus **identifiable n-ary crew slots** on a Saffron service visit.
7. Verify the exact boundary between **RDFS** (ignores `owl:disjointWith` and `rdfs:comment`) and **OWL 2 DL** (HermiT catches `owl:disjointWith` contradictions while ignoring `rdfs:comment`).

## Execution
```bash
cd labs/ch04_s4_3_rdfs_inference
../../.venv-labs/bin/python rdfs_inference_lab.py
../../.venv-labs/bin/pytest -v tests/test_rdfs_inference_lab.py
```

## Lab-Only Identifiers (Registered under U49)
- Instances (430 block): `saf:note_431`, `saf:leaflet_431`, `saf:visit_431`, `saf:slot_431_1`, `saf:slot_431_2`.
- Schema test terms: `saf:DispatchRecord`, `saf:Note`, `saf:Leaflet`, `saf:EligibilitySituation`, `saf:assignedTo`, `saf:hasCurrentTerms`, `saf:hasHistoricalNote`, `saf:hasEligibilitySituation`, `saf:ownss` (deliberate typo fixture), `saf:crew`, `saf:crewMember`, `saf:hasCrewSlot`, `saf:slotPosition`, `saf:slotRole`, `saf:slotTechnician`.
- Named failure outcomes (registered under U50): `range_used_as_guard`, `typo_property_loaded`.
