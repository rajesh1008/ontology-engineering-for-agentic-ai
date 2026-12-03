# Section 2.4 lab: a reference sheet that checks itself (fictional Saffron data)

Run (from this folder, with the book's lab environment; the sibling Chapter 2 lab folders
must sit next to this one, because Part B reads their fixtures and Part C reads their
outputs and the output of the Section 1.3 lab):

    python check_sheet.py > run_output.txt

Executed on the box 2026-12-02 ~10:29 IST (UTC+5:30) with Python 3.13.5, rdflib 7.6.0
and pySHACL 0.40.2. Three consecutive runs produced byte-identical output
(sha256 c073c2f22d1d987c92d557409acdcb3c0e3656f43f0e7cc19bb53ebc1e640824).
No language model is called.

Files:
- reference_sheet.ttl: the Saffron reference sheet as RDF (people, appliances, warranties,
  tickets and id blocks, named outcomes with their naming rule, case floors and the unit
  types each floor owns).
- intakes.ttl: five intake forms (Bulletin, Certification holding, Part, a Gold plan with
  gaps, and a clinic encounter proposed into Saffron).
- shapes.ttl: one SHACL property shape per intake field plus a SPARQL scope rule.
- draft_fixture.ttl: a draft exercise fixture with three deliberate mistakes.
- check_sheet.py, run_output.txt.

Parts:
- A: SHACL validation of the intake forms (inference "none"); ADMIT or HOLD per form,
  with the failed fields.
- B: the fixtures of the Section 2.1, 2.2 and 2.3 labs and the draft fixture, compared
  with the sheet (ticket id blocks, ticket-to-appliance links, names, warranty dates,
  certifications, coveredUntil shortcuts, places written as strings).
- C: the named outcomes (tool refusals, stop reasons, duty outcomes) that appear in the
  Section 1.3, 2.1 and 2.3 lab outputs, checked against the sheet and its naming rule.
The pack excerpt in reference_sheet.ttl (ticket_103, ticket_104, ticket_105) is transcribed
from the Part VIII chapter text; the Lab 0 domain pack itself is not part of this folder.
