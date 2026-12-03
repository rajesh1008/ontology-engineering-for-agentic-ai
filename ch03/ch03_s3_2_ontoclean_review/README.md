# Section 3.2 lab: an OntoClean review of a Saffron taxonomy (fictional Saffron data)

Run (from this folder, with the book's lab environment; the Section 2.4 lab folder
`ch02_s2_4_reference_sheet/` must sit next to this one, because the lab loads the
Saffron reference sheet from it):

    python ontoclean_review.py > run_output.txt

Executed on the box 2026-12-02 ~12:24 IST (UTC+5:30) with Python 3.13.5, rdflib 7.6.0 and
owlrl 7.6.2. Three consecutive runs produced byte-identical output
(sha256 7305f37908d01d434fbae4003366008f1fc3f4bbc641728f3181cceed5ded448).
No language model is called.

Files:
- draft_model.ttl: the workshop taxonomy before review (17 subclass links, a serial-plus-compressor
  key, ticket status recorded by retyping).
- revised_model.ttl: the same taxonomy after review (rigid backbone, roles under kinds, relators for
  customer relationships, duty, status and part installation, a serial key).
- metaproperties.ttl: OntoClean tags for all 22 classes (rigidity, identity and identity criteria,
  unity and unity criteria, dependence and what a class depends on).
- oc_meta.ttl: the OntoClean constraints as OWL 2 RL axioms over classes treated as individuals
  (after Welty's OntOWLClean, FOIS 2006).
- saffron_3_2.ttl: lab-only data (Chapter 3 tickets use the 300 block; org_cafe_301, the duty roster,
  svc:asset_2291_a/b, comp_2291_a, the part installations, ticket_304 and its status history, lot_301
  and its igniters are lab-only; ticket_301/302, visit_301/303, comp_2291 and cr_* repeat Section 3.1).
- review_decisions.csv: the decision recorded for each draft link (Part E joins it to the checks).
- ontoclean_review.py, run_output.txt.

Parts: A constraint check over tagged classes (incl. inherited links, anti-rigid sortals without a
rigid identity supplier, the revised backbone); B the same constraints run by owlrl over a punned
meta-level graph; C what each taxonomy does to the same data; D identity over a compressor swap;
E the review log.

Notes:
- owlrl 7.6.2 prp-key skips the last key property (Section 3.1.10, issue U48); the lab removes
  owl:hasKey before calling owlrl and applies the rule itself (prp_key, copied from Section 3.1).
- owlrl 7.6.2 cls-com error messages name the complemented class rather than the offending
  individual, so two different complement clashes produce one identical message; Part B therefore
  finds clashes by query and prints owlrl's message count beside them.
