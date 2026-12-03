# Section 2.3 lab: six duties, one request (fictional Saffron data)

Run (from this folder, with the book's lab environment):

    python six_duties.py > run_output.txt

Executed on the box 2026-12-02 (IST, UTC+5:30) with Python 3.13.5, rdflib 7.6.0,
OWL-RL 7.6.2 and pySHACL 0.40.2. Three consecutive runs produced byte-identical output
(sha256 ceeba84b545f3521792a382123d5518aec8bd5a4c275041a9f2e41f6a3bdd7a6).
Re-run 2026-12-02 (IST) after the defect ticket was renumbered ticket_203
(the Part VIII domain pack uses ticket_105 for another visit); output otherwise unchanged.
No language model is called.

Files: saffron_2_3.ttl (small ontology + data), defects.ttl (two deliberate data-entry
defects, Part A only), shapes.ttl (SHACL shapes), six_duties.py, run_output.txt.

- Part A: RDFS inference, OWL RL inference (owlrl) and SHACL validation (pySHACL, with
  inference "none" and "rdfs") over the same two defects.
- Part B: a simplified, deterministic domain/range check of two SPARQL queries, in the
  spirit of the Ontology-based Query Check of Allemang and Sequeda (2024). It is not
  their implementation: it reads only basic graph patterns and explicit `?x a C` typing.
  The queries run over the data after RDFS inference, so a StandardWarranty is a Warranty.
- Part C: a duty trace for one WhatsApp request under four scenarios. The message time
  is fixed at Monday 30 November 2026 09:10 in Asia/Calcutta (a fixed UTC+5:30 offset is
  used because the box has no tz database; India has no daylight saving time).
- Part D: the eight-question readiness test applied to three example profiles
  (answers are illustrative inputs, not survey data).
