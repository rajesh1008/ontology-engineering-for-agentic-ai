"""Section 2.4 lab: a reference sheet that checks itself (fictional Saffron data).
Part A validates five intake forms with SHACL. Part B checks the Chapter 2 lab fixtures
(and one draft) against the reference sheet. Part C builds the ledger of named outcomes
the labs actually exercise."""
import re
from rdflib import Graph, Namespace, URIRef, Literal, RDF, RDFS
from rdflib.namespace import OWL, SH
from pyshacl import validate

SAF = Namespace("https://example.org/saffron#")
REF = Namespace("https://example.org/saffron-ref#")
sheet = Graph().parse("reference_sheet.ttl")
local = lambda u: str(u).split("#")[-1]

# ---------- Part A: intake forms against the intake shape
print("=== Part A: intake forms (SHACL, pySHACL)")
forms = Graph().parse("intakes.ttl") + sheet
conforms, report, _ = validate(forms, shacl_graph=Graph().parse("shapes.ttl"), inference="none")
problems = {}
for r in report.subjects(RDF.type, SH.ValidationResult):
    focus = report.value(r, SH.focusNode)
    shape = report.value(r, SH.sourceShape)
    field = report.value(shape, SH.name)
    if field is None:  # a SPARQL constraint reports the node shape; read the constraint's name
        field = report.value(report.value(r, SH.sourceConstraint), SH.name)
    msg = str(report.value(r, SH.resultMessage)).replace(str(REF), "ref:")
    if "Less than 1 values" in msg: msg = "missing"
    problems.setdefault(focus, []).append(f"{field}: {msg}")
for p in sorted(forms.subjects(RDF.type, REF.Proposal), key=str):
    found = sorted(problems.get(p, []), key=lambda f: (int(f.split()[0]), f))
    print(f"  {forms.value(p, RDFS.label):28} {'HOLD' if found else 'ADMIT'}")
    for f in found: print(f"      - {f}")
print(f"  conforms={conforms}; {sum(map(len, problems.values()))} violation(s) on {len(problems)} form(s)")

# ---------- Part B: lab fixtures against the sheet
print("\n=== Part B: lab fixtures against the reference sheet")
FIXTURES = [("2.1 saffron_desk.ttl", "../ch02_s2_1_agent_loop/saffron_desk.ttl"),
            ("2.2 saffron_policies.ttl", "../ch02_s2_2_retrieval_gap/saffron_policies.ttl"),
            ("2.3 saffron_2_3.ttl", "../ch02_s2_3_six_duties/saffron_2_3.ttl"),
            ("2.3 defects.ttl", "../ch02_s2_3_six_duties/defects.ttl"),
            ("draft_fixture.ttl", "draft_fixture.ttl")]
TBOX = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty}
def check(g):
    errors, warns = [], []
    for s in sorted(set(g.subjects()), key=str):
        if not str(s).startswith(str(SAF)) or set(g.objects(s, RDF.type)) & TBOX: continue
        name = local(s)
        if (s, None, None) not in sheet:
            warns.append(f"{name}: not on the sheet"); continue
        if name.startswith("ticket_"):
            block = sheet.value(s, REF.block)
            if block == REF.pack:
                errors.append(f"{name}: id collision; the domain pack uses it for {sheet.value(s, RDFS.comment)}")
                continue
            got, want = set(g.objects(s, SAF.concerns)), set(sheet.objects(s, SAF.concerns))
            if got and got != want:
                errors.append(f"{name}: concerns {sorted(map(local, got))}, sheet says {sorted(map(local, want))}")
        for p in (SAF.name, SAF.validFrom, SAF.validUntil):
            got, want = g.value(s, p), sheet.value(s, p)
            if got is not None and want is not None and got != want:
                errors.append(f"{name}: {local(p)} {got}, sheet says {want}")
        got, want = set(g.objects(s, SAF.certifiedFor)), set(sheet.objects(s, SAF.certifiedFor))
        if got and got != want:
            errors.append(f"{name}: certifiedFor {sorted(map(local, got))}, sheet says {sorted(map(local, want))}")
        until = g.value(s, SAF.coveredUntil)
        if until is not None:
            w = sheet.value(s, SAF.coveredBy)
            want = sheet.value(w, SAF.validUntil) if w else None
            if until != want:
                errors.append(f"{name}: coveredUntil {until}, sheet's warranty ends {want}")
        for p in (SAF.serves, SAF.inCity, SAF.city):
            for o in g.objects(s, p):
                if isinstance(o, Literal):
                    warns.append(f"{name}: {local(p)} \"{o}\" is a string; the sheet uses saf:{o}")
    return errors, warns
for label, path in FIXTURES:
    g = Graph().parse(path)
    errors, warns = check(g)
    verdict = "CONSISTENT" if not errors else "INCONSISTENT"
    print(f"  {label:26} {len(g):3} triples  {verdict}  errors={len(errors)} warnings={len(warns)}")
    for e in errors: print(f"      ERROR {e}")
    for w in warns: print(f"      warn  {w}")

# ---------- Part C: which named outcomes do the labs exercise?
print("\n=== Part C: named outcomes exercised by the Chapter 1 and 2 labs")
OUTPUTS = [("1.3", "../ch01_s1_3_charter_tests/run_output.txt"),
           ("2.1", "../ch02_s2_1_agent_loop/run_output.txt"),
           ("2.3", "../ch02_s2_3_six_duties/run_output.txt")]
STYLE = {REF.ToolRefusal: r"^[a-z]+(-[a-z]+)+$", REF.StopReason: r"^[a-z]+(-[a-z]+)+$",
         REF.DutyOutcome: r"^[a-z]+(_[a-z]+)+$"}
registered = {local(c): k for k in STYLE for c in sheet.subjects(RDF.type, k)}
seen = {}
for lab, path in OUTPUTS:
    for line in open(path, encoding="utf8"):
        codes = re.findall(r"(?:REFUSED|STOP|refused:) ([a-z-]+)", line)
        m = re.match(r"^\s+(J\d [a-z ]+?)\s+([a-z]+_[a-z_]+)\b", line)
        if m: codes.append(m.group(2))
        for c in codes: seen.setdefault(c, set()).add(lab)
for code in sorted(set(registered) | set(seen)):
    kind = local(registered[code]) if code in registered else "NOT ON SHEET"
    style = "ok" if code in registered and re.match(STYLE[registered[code]], code) else "-"
    labs = ", ".join(sorted(seen.get(code, []))) or "none yet"
    print(f"  {code:28} {kind:12} style={style:3} exercised by: {labs}")
untested = sorted(c for c in registered if c not in seen)
print(f"  {len(registered)} codes on the sheet; {len(registered) - len(untested)} exercised; "
      f"{len(untested)} named but untested: {', '.join(untested)}")
print(f"  codes in lab output missing from the sheet: {sorted(set(seen) - set(registered)) or 'none'}")
