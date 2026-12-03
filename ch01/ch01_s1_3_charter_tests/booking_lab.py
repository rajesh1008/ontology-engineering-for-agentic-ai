"""Section 1.3 lab: turn the booking charter into tests that can fail.
Fictional Saffron data. Run: python booking_lab.py"""
import sys, datetime, rdflib, pyshacl
from rdflib import Graph, Literal, Namespace, URIRef, RDF, OWL
from rdflib.namespace import XSD

SAF = Namespace("https://example.org/saffron#")
PINNED_VERSION = "0.1.0"                     # charter: tool uses this release only
PFX = "PREFIX saf: <https://example.org/saffron#>\nPREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n"

CQ1 = PFX + """ASK { ?w saf:covers ?unit ; saf:start ?s ; saf:end ?e .
             FILTER (?s <= ?asOf && ?asOf <= ?e) }"""          # CQ-BOOK-1
CQ2 = PFX + """ASK { ?unit saf:ofModel/saf:requiresCertification ?cls .
             ?tech saf:holds ?c . ?c a ?cls ;
                   saf:validFrom ?f ; saf:validUntil ?u .
             FILTER (?f <= ?asOf && ?asOf <= ?u) }"""          # CQ-BOOK-2

def load(path="saffron_booking.ttl"):
    g = Graph(); g.parse(path, format="turtle"); return g

class BookingTool:
    def __init__(self, g, shapes):
        self.g, self.shapes, self.minted = g, shapes, 0
    def ask(self, q, **b):
        return bool(self.g.query(q, initBindings=b).askAnswer)
    def book(self, serial, tech, as_of):
        version = self.g.value(URIRef("https://example.org/saffron"), OWL.versionInfo)
        if str(version) != PINNED_VERSION:
            return "refused: unpinned-model"                                     # E5
        units = list(self.g.subjects(SAF.serial, Literal(serial)))
        cand = Graph(); v = SAF[f"candidate_{serial}"]
        cand.add((v, RDF.type, SAF.VisitCandidate))
        if len(units) == 1: cand.add((v, SAF.forUnit, units[0]))
        if as_of: cand.add((v, SAF.asOf, Literal(as_of, datatype=XSD.date)))
        ok, rep, _ = pyshacl.validate(cand, shacl_graph=self.shapes)
        if not ok:                                                               # E1, E4
            msgs = sorted({str(o) for o in rep.objects(None, rdflib.SH.resultMessage)})
            return "refused: " + ", ".join(msgs)
        d = Literal(as_of, datatype=XSD.date)
        if not self.ask(CQ1, unit=units[0], asOf=d):
            return "refused: cover-not-in-force"                                 # E2
        if not self.ask(CQ2, unit=units[0], tech=SAF[tech], asOf=d):
            return "refused: certification-not-current"                          # E3
        self.minted += 1
        visit = SAF[f"visit_{self.minted:04d}"]
        self.g.add((visit, RDF.type, SAF.Visit))
        for p, o in ((SAF.forUnit, units[0]), (SAF.technician, SAF[tech]), (SAF.asOf, d)):
            self.g.add((visit, p, o))
        return f"booked: {visit.n3(self.g.namespace_manager)}"

def main():
    print("Run:", datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"),
          "| Python", sys.version.split()[0], "| rdflib", rdflib.__version__,
          "| pySHACL", pyshacl.__version__)
    shapes = Graph().parse("visit_shape.ttl", format="turtle")
    tool = BookingTool(load(), shapes)
    cases = [  # (label, serial, technician, as-of, expected)
        ("happy path",        "FL340-3107", "neha", "2026-12-01", "booked"),
        ("E1 unknown unit",   "FL340-9999", "neha", "2026-12-01", "unknown-unit"),
        ("E2 cover ended",    "WM20-4410",  "neha", "2026-12-01", "cover-not-in-force"),
        ("E3 cert expired",   "FL340-3107", "arjun", "2026-12-01", "certification-not-current"),
        ("E3 no cert record", "FL340-3107", "imran",  "2026-12-01", "certification-not-current"),
        ("E4 missing as-of",  "FL340-3107", "neha", None,         "missing-as-of"),
        ("E3 lapses by visit", "FL340-3107", "neha", "2027-01-05", "certification-not-current"),
    ]
    passed = 0
    for label, serial, tech, as_of, expected in cases:
        got = tool.book(serial, tech, as_of)
        ok = expected in got; passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {label:<19} -> {got}")
    # E5: same tool code, but the loaded release is not the pinned one.
    draft = load(); draft.set((URIRef("https://example.org/saffron"), OWL.versionInfo, Literal("0.2.0-draft")))
    got = BookingTool(draft, shapes).book("FL340-3107", "neha", "2026-12-01")
    ok = "unpinned-model" in got; passed += ok
    print(f"{'PASS' if ok else 'FAIL'}  {'E5 unpinned model':<19} -> {got}")
    # Open world: no triple says Imran is uncertified, so nothing entails it.
    neg = tool.g.query(PFX + "ASK { saf:imran saf:certificationStatus 'none' }").askAnswer
    print("Open-world check: graph asserts Imran is uncertified?", neg)
    # CQ-BOOK-4: visits exist only after a successful mint.
    n = len(list(tool.g.subjects(RDF.type, SAF.Visit)))
    print(f"CQ-BOOK-4 visits in graph: {n} (expected 1: the one successful booking)")
    # CQ-BOOK-3: the charter's bulletin question. v0.1.0 has no bulletin vocabulary.
    has_bulletin = (None, SAF.requiresPart, None) in tool.g
    print("CQ-BOOK-3 bulletin requirement answerable?", "yes" if has_bulletin else
          "NO -> FAIL (expected in v0.1.0; this is the test the charter can fail)")
    print(f"Named-refusal tests: {passed}/{len(cases) + 1} passed")
    # Mutation check: break CQ-BOOK-2 by deleting its date filter. Good tests must notice.
    global CQ2
    CQ2_ok, CQ2 = CQ2, CQ2.replace("FILTER (?f <= ?asOf && ?asOf <= ?u)", "")
    mutant = BookingTool(load(), shapes)
    caught = [label for label, serial, tech, as_of, expected in cases
              if expected not in mutant.book(serial, tech, as_of)]
    CQ2 = CQ2_ok
    print("Mutant (no date filter in CQ-BOOK-2) caught by:", ", ".join(caught) or "nothing")

if __name__ == "__main__":
    main()
