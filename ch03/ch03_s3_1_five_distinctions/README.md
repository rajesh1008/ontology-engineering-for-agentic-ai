# Section 3.1 lab: five distinctions, executed (fictional Saffron data)

Run (from this folder, with the book's lab environment; the Section 2.4 lab folder
`ch02_s2_4_reference_sheet/` must sit next to this one, because the lab loads the
Saffron reference sheet from it):

    python five_distinctions.py > run_output.txt

Executed on the box 2026-12-02 ~11:19 IST (UTC+5:30) with Python 3.13.5, rdflib 7.6.0,
owlrl 7.6.2 and pySHACL 0.40.2. Three consecutive runs produced byte-identical output
(sha256 1aae52df0b602033f6bd277bf08169d7fb0ddf7437bbdcb27555d7d7f27d200b).
No language model is called.

Files:
- draft_model.ttl, draft_data.ttl: a generated draft with five modeling mistakes
  (part-of as subclass, roles as disjoint kinds, a key that does not identify, the design
  merged with its units, a warranty date on the design).
- revised_model.ttl: the reviewed slice (kinds, components with transitive partOf,
  relationships with dates, visit events, a serial key).
- saffron_3_1.ttl: lab-only data (Chapter 3 tickets use the 300 block; AW7-0950,
  comp_2291, motor_2291, the customer and employment relationships and the visits are
  lab-only and not on the reference sheet).
- service_sheet.csv: the "last visit" spreadsheet the events replace.
- shapes.ttl: SHACL field contract for visit quantities (unit required; allowed units).
- five_distinctions.py, run_output.txt.

Parts: A how-many test (designs vs units; three-valued cover); B is-a vs part-of;
C roles, relationships and time (disjoint-role clash in the draft); D events vs summary
columns; E identifiers and keys (owl:hasKey, owl:sameAs, owl:differentFrom); F values with
units (SHACL field contract and a conversion tool that refuses).

Note on owlrl 7.6.2: its prp-key implementation compares every key property except the
last (loop `range(0, len(pis) - 1)` in owlrl/OWLRL.py), so a one-property key merges every
keyed instance of the class. Part E prints owlrl's own result on four appliances; the lab
removes owl:hasKey before calling owlrl and applies the rule itself (`prp_key`).
