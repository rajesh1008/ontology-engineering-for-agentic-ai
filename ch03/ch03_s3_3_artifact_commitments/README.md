# Section 3.3 lab: classifying artifacts and testing their commitments (fictional Saffron data)

Run (from this folder, with the book's lab environment; the folders `ch02_s2_4_reference_sheet/` and
`ch03_s3_2_ontoclean_review/` must sit next to this one, because the lab loads the Saffron reference sheet
and the Section 3.2 domain theory and lab data from them):

    python artifact_commitments.py > run_output.txt

Executed on the box 2026-12-02 ~13:24 IST (UTC+5:30) with Python 3.13.5, rdflib 7.6.0 and owlrl 7.6.2.
Three consecutive runs produced byte-identical output
(sha256 fe8ad6e1391d70031c7b2d2ab96d72389a65d219b2a0c227799a0fffdc3a02af).
No language model is called. No network access at run time (the two W3C files are vendored; see FETCHED.txt).

Files:
- manifest.csv: the eight artifacts, each with its declared subject, declared richness, owner and standard of review.
- status_list.ttl (controlled list), glossary.ttl (glossary; two planted defects), fault_thesaurus.ttl (thesaurus;
  one planted SKOS S27 defect), browse_tree.ttl (the parts catalog's browsing tree, declared a taxonomy),
  task_scheduling.ttl (scheduling task ontology, version IRI 1.0.0), clinic_reuse.ttl (Harbour Clinic reuse fixture),
  application_booking.ttl (booking application ontology; one planted unbound tool parameter),
  alignment.ttl and alignment_ops.ttl (two teams' alignments to PROV-O).
- The domain theory is `../ch03_s3_2_ontoclean_review/revised_model.ttl` (the Section 3.2 reviewed taxonomy), used unchanged.
- pack/saffron-core.ttl (0.4.0) and pack/saffron-v0.3.ttl: copied unchanged from the v3 code bundle.
- vendor/prov-o.ttl and vendor/skos.rdf: W3C files fetched 2026-12-02 (FETCHED.txt has sources and hashes).
- catalog.csv: local resolution of owl:imports IRIs, with a sha256 pin where one is recorded.
- rules.csv and implementations.csv: a business-rules sheet and the checks that implement it.
- artifact_commitments.py, run_output.txt.

Parts: A declared vs measured richness and namespaces per artifact; B the lab-pack core 0.4.0 re-measured;
C six competency questions asked of the reference sheet plus each artifact; D each artifact type's own review
(list values in use, glossary definitions and SKOS S14, thesaurus S27 with and without the SKOS import, domain
consistency, task-model reuse, application parameter bindings and import pins); E a browsing tree read as
subclass axioms; F PROV-O reused four ways (no axioms, term-only profile, axiom-preserving profile, full import);
G business rules without an implementation.

Lab-only identifiers: gl:* glossary concepts, saf:CoolingFaults, saf:FaultThesaurus, saf:PartsCatalog, saf:DoorSeal,
saf:GasCertification, saf:TicketStatusList, saf:WaitingForPart, task:*, app:*, hc:req_301, hc:nurse_301,
hc:slot_301, hc:asg_301, hc:q_phlebotomy, rule ids BR-1 to BR-5. saf:Open and saf:Closed repeat the Section 3.2 lab;
comp_2291 repeats Sections 3.1 and 3.2; all other Saffron identifiers come from the Section 2.4.2 reference sheet.

Notes:
- owlrl 7.6.2 prp-key skips the last key property (issue U48); the lab removes owl:hasKey before calling owlrl and
  applies the rule itself (prp_key, copied from Sections 3.1 and 3.2).
- Clashes are found by query, not by counting owlrl's error messages (issue U52).
- The "measured richness" is a construct count, not a judgment: the script cannot tell a thesaurus from an informal
  is-a hierarchy (both use skos:broader), and it does not read definitions for meaning.
- The axiom-preserving profile copies the PROV-O triples whose subject and object are both in the reused signature.
  It is not a locality-based module and carries no conservative-extension guarantee.
