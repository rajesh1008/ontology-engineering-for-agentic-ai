# Section 3.4 lab: foundational ontologies through a thin hook (fictional Saffron data)

Run (from this folder, with the book's lab environment; the folders `ch02_s2_4_reference_sheet/`,
`ch03_s3_1_five_distinctions/`, `ch03_s3_2_ontoclean_review/` and `ch03_s3_3_artifact_commitments/` must sit next to
this one, because the lab loads the Saffron reference sheet, the Section 3.1 lab data, the Section 3.2 domain theory
and the Section 3.3 copy of PROV-O from them):

    python foundation_hooks.py > run_output.txt

Executed on the box 2026-12-02 ~14:23 IST (UTC+5:30) with Python 3.13.5, rdflib 7.6.0 and owlrl 7.6.2.
Three consecutive runs produced byte-identical output
(sha256 25bb5875f719f50de2ec79791afd150a2cab8fddbb31a12c5a54830bb779d827). One run takes about 20 seconds.
No language model is called. No network access at run time (the three foundation files are vendored; see FETCHED.txt).

Files:
- vendor/bfo-core.ttl (BFO 2020, ISO/IEC 21838-2 OWL), vendor/DUL-3.34.owl (DOLCE+DnS Ultralite 3.34), vendor/gufo.ttl (gUFO 1.0.0).
- hooks/hook_bfo.ttl, hooks/hook_dul.ttl, hooks/hook_gufo.ttl: three reviewed thin hooks (names only, no owl:imports).
- drafts/draft_*.ttl: a colleague's unreviewed additions per foundation ("a ticket is the repair job", "technician is a role").
- proposals/p4-p10: seven proposed alignment changes for the gate; reviews.csv: the review record of all ten proposals.
- catalog.csv: local resolution of owl:imports IRIs, with a sha256 pin for version IRIs only.
- licenses.csv: what each foundation file says about its license.
- foundation_hooks.py, run_output.txt.

Parts: A the three foundations (and PROV-O) measured as files, import pins, first cut under the root;
B eleven Saffron classes placed by the three hooks, and what each hook target brings with it;
C each hook plus the draft under four reuse states (no axioms, term-only, axiom-preserving profile, full import), clashes by query;
D four operational and two typological questions with the hook off, and on with a profile or a full import;
E the change-ticket gate on ten proposals and on copying each foundation's axioms.

Lab-only identifiers: hk:* (hook metadata), the hook ontology IRIs https://example.org/saffron-hook/*, the proposal module
IRIs (saffron-qualities, saffron-analytics, saffron-hook/bfo-eq, saffron-hook/places, saffron-hook/visits), proposal ids
P1-P10, question ids OQ1-OQ4, TQ1-TQ2. visit_301-304, ticket_301-303 and their facts repeat the Section 3.1 lab; all other
Saffron identifiers come from the Section 2.4.2 reference sheet and the Section 3.2 domain theory.

Notes:
- owlrl 7.6.2 prp-key skips the last key property (issue U48); the lab removes owl:hasKey before calling owlrl and applies
  the rule itself (prp_key, copied from Sections 3.1-3.3).
- Clashes are found by query, including owl:AllDisjointClasses expanded to pairs, not by owlrl's messages (issue U52).
- The axiom-preserving profile is a signature filter: the foundation terms the hook and draft use, plus their named
  ancestors, with the subClassOf and disjointness statements among them. It is not a locality-based module and carries no
  conservative-extension guarantee. OWL 2 RL ignores existential restrictions, so the full imports' richer axioms
  (for example BFO's participation and temporal relations) are mostly inert here.
- The hooks are teaching decisions, not the foundations' official alignments. Each foundation's own documentation decides.
