"""Lab 9: a production-shaped MCP server over the Saffron ontology (mcp SDK 2.x).
Resources for meaning, prompts for wording, annotated tools for finding, checking and acting,
schema-level input validation, structured results and errors, SHACL-guarded writes, PROV audit."""
import difflib, hashlib, os, re, uuid, yaml
from datetime import date, datetime, timezone
from typing import Annotated, Literal as Lit
from pydantic import BaseModel, Field
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, XSD
from rdflib.namespace import SKOS, DCTERMS, PROV
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, ResourceError
from mcp.types import ToolAnnotations

SAF = Namespace("https://example.org/saffron#")
CORE = os.environ.get("SAFFRON_CORE", "pack/saffron-core.ttl")   # the harness points this at the version under test
FILES = [CORE, "pack/data.ttl", "pack/bulletins.ttl"]
ONT = Graph().parse(CORE)
DATA = Graph()
for f in FILES: DATA.parse(f)
SHAPES = Graph().parse("outputs/shapes-0.4.1.ttl")
AUDIT = Graph(); AUDIT.bind("prov", PROV); AUDIT.bind("saf", SAF)
VERSION = str(next(ONT.objects(None, OWL.versionInfo)))
FINGERPRINT = hashlib.sha256(b"".join(open(f, "rb").read() for f in FILES)).hexdigest()[:12]

server = MCPServer("saffron-ontology", version=VERSION, instructions=(
    "Saffron service-desk tools (fictional company). Look up unfamiliar words with define_term; never guess. "
    "Always call check_eligibility before book_visit. Show customers the customer_message only; "
    "supervisors may see supervisor_note."))

def short(u): return str(u).split("#")[-1]
def label(u):
    for p in (SAF.name, RDFS.label, SKOS.prefLabel, SAF.serialNumber):
        v = DATA.value(u, p)
        if v is not None: return str(v)
    return short(u)

# ---------------- Resources: meaning the agent can read, not call ----------------
@server.resource("saffron://ontology/version", mime_type="application/json")
def ontology_version() -> dict:
    """Ontology version and a fingerprint of the files this server loaded."""
    return {"ontology": "https://example.org/saffron", "version": VERSION, "fingerprint": FINGERPRINT}

@server.resource("saffron://ontology/classes/{name}", mime_type="text/markdown")
def class_card(name: str) -> str:
    """A class's definition, parents and the properties whose domain it is."""
    c = SAF[name]
    if (c, RDF.type, OWL.Class) not in ONT:
        raise ResourceError(f"No class named {name!r} in Saffron {VERSION}.")
    parents = [label(p) for p in ONT.objects(c, RDFS.subClassOf) if (p, RDF.type, OWL.Class) in ONT]
    props = sorted(f"{short(p)} -> {short(ONT.value(p, RDFS.range)) if ONT.value(p, RDFS.range) else '?'}"
                   for p in ONT.subjects(RDFS.domain, c))
    return (f"# {ONT.value(c, RDFS.label) or name}\n{ONT.value(c, SKOS.definition) or '(no definition)'}\n\n"
            f"Parents: {', '.join(parents) or 'none'}\n\nProperties:\n" + "\n".join("- " + p for p in props))

@server.resource("saffron://cq/registry", mime_type="application/yaml")
def cq_registry() -> str:
    """The competency questions this ontology version promises to answer."""
    reg = yaml.safe_load(open("pack/cqs.yaml"))
    return yaml.safe_dump([{"id": c["id"], "question": c["question"]} for c in reg["cqs"]], sort_keys=False)

@server.resource("saffron://audit/recent", mime_type="text/turtle")
def audit_recent() -> str:
    """PROV-O records of every write this server performed since it started."""
    return AUDIT.serialize(format="turtle")

# ---------------- Prompts: reviewed wording for the three audiences ----------------
@server.prompt(title="Explain a refused booking")
def explain_refusal(audience: Lit["customer", "supervisor"], ticket_id: str, reasons: str) -> str:
    """Wording rules from SB-14: customers hear what happens next; supervisors get the full reason."""
    if audience == "customer":
        return (f"Write two friendly sentences to the customer about ticket {ticket_id}. Do not mention internal rules, "
                f"certificates or staff names. Say we are arranging a qualified technician and will confirm a time today.")
    return (f"Write a short note for the supervisor about ticket {ticket_id}. State exactly why the booking was refused, "
            f"including certificate names and dates: {reasons}. Suggest the next step.")

# ---------------- Tools ----------------
READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)
TicketId = Annotated[str, Field(pattern=r"^ticket_\d{3}$", description="e.g. ticket_103")]
TechId = Annotated[str, Field(pattern=r"^tech_[a-z]+$", description="e.g. tech_meera")]
Day = Annotated[date, Field(description="ISO date of the visit, e.g. 2026-12-03")]

class Term(BaseModel):
    term: str; found: bool; iri: str | None = None; definition: str | None = None; did_you_mean: list[str] = []

@server.tool(title="Define a business term", annotations=READ)
def define_term(term: Annotated[str, Field(min_length=2, max_length=60)]) -> Term:
    """Agreed meaning of a Saffron term (class, property or vocabulary concept). Unknown terms return found=false."""
    labels = {}
    for p in (RDFS.label, SKOS.prefLabel, SKOS.altLabel):
        for s, o in ONT.subject_objects(p):
            if isinstance(o, Literal) and o.language in (None, "en"): labels[str(o).lower()] = s
    s = labels.get(term.lower())
    if s is None:
        return Term(term=term, found=False, did_you_mean=difflib.get_close_matches(term.lower(), labels, n=3, cutoff=0.6))
    d = ONT.value(s, SKOS.definition) or ONT.value(s, RDFS.comment)
    return Term(term=term, found=True, iri=str(s), definition=str(d) if d else None)

class Bulletin(BaseModel):
    id: str; title: str; issued: str; replaces: str | None = None

@server.tool(title="Current bulletins for a model and fault", annotations=READ)
def applicable_bulletins(serial_number: Annotated[str, Field(pattern=r"^[A-Z0-9]+-[0-9]{3,4}$")],
                         fault_code: Annotated[str, Field(pattern=r"^[A-Z]\d{2}$")]) -> list[Bulletin]:
    """Current (not superseded) bulletins that apply to the appliance's model and the fault code."""
    a = next(DATA.subjects(SAF.serialNumber, Literal(serial_number)), None)
    if a is None:
        raise ToolError(f"UNKNOWN_SERIAL: no appliance with serial {serial_number}. Ask the customer to re-read the label.")
    m, f = DATA.value(a, SAF.ofModel), SAF[fault_code]
    out = []
    for b in DATA.subjects(SAF.appliesToModel, m):
        if (b, SAF.addressesFault, f) in DATA and str(DATA.value(b, SAF.status)) == "current":
            old = next(DATA.subjects(DCTERMS.isReplacedBy, b), None)
            out.append(Bulletin(id=label(b), title=str(DATA.value(b, DCTERMS.title)),
                                issued=str(DATA.value(b, SAF.issuedOn)), replaces=label(old) if old else None))
    return out

class Eligibility(BaseModel):
    ticket_id: str; technician_id: str; visit_date: date; eligible: bool
    reasons: list[str]; warnings: list[str] = []

def _trial_visit(ticket, tech, day):
    v = SAF[f"visit_{short(ticket)}_{short(tech)}_{day.isoformat()}"]
    trial = Graph(); trial += DATA
    trial.add((v, RDF.type, SAF.ServiceVisit)); trial.add((v, SAF.attends, ticket))
    trial.add((v, SAF.assignedTo, tech)); trial.add((v, SAF.visitDate, Literal(day, datatype=XSD.date)))
    return v, trial

def _check(ticket_id, technician_id, visit_date):
    t, tech = SAF[ticket_id], SAF[technician_id]
    if (t, RDF.type, SAF.ServiceTicket) not in DATA: raise ToolError(f"UNKNOWN_TICKET: {ticket_id} does not exist.")
    if (tech, RDF.type, SAF.Technician) not in DATA: raise ToolError(f"UNKNOWN_TECHNICIAN: {technician_id} does not exist.")
    if str(DATA.value(t, SAF.status)) != "open":
        raise ToolError(f"TICKET_NOT_OPEN: {ticket_id} is {DATA.value(t, SAF.status)}; only open tickets can be booked.")
    v, trial = _trial_visit(t, tech, visit_date)
    _, rg, _ = validate(trial, shacl_graph=SHAPES, ont_graph=ONT, inference="rdfs", allow_warnings=True)
    SH = Namespace("http://www.w3.org/ns/shacl#")
    reasons, warnings = [], []
    for r in rg.subjects(SH.focusNode, v):
        msg = str(rg.value(r, SH.resultMessage)).replace(str(SAF), "")
        (reasons if rg.value(r, SH.resultSeverity) == SH.Violation else warnings).append(msg)
    return v, trial, sorted(reasons), sorted(warnings)

@server.tool(title="Check a booking without making it", annotations=READ)
def check_eligibility(ticket_id: TicketId, technician_id: TechId, visit_date: Day) -> Eligibility:
    """Run the booking rules (city, model certification, work-type certification valid on the date, cover) and explain."""
    _, _, reasons, warnings = _check(ticket_id, technician_id, visit_date)
    return Eligibility(ticket_id=ticket_id, technician_id=technician_id, visit_date=visit_date,
                       eligible=not reasons, reasons=reasons, warnings=warnings)

class Candidate(BaseModel):
    technician_id: str; name: str; warnings: list[str] = []

@server.tool(title="Find technicians who may take a ticket on a date", annotations=READ)
def find_eligible_technicians(ticket_id: TicketId, visit_date: Day) -> list[Candidate]:
    """All technicians for whom check_eligibility would pass on that date. Empty list: escalate to a supervisor."""
    out = []
    for tech in sorted(DATA.subjects(RDF.type, SAF.Technician)):
        _, _, reasons, warnings = _check(ticket_id, short(tech), visit_date)
        if not reasons: out.append(Candidate(technician_id=short(tech), name=label(tech), warnings=warnings))
    return out

class Booking(BaseModel):
    status: Lit["BOOKED", "ALREADY_BOOKED", "REFUSED", "NEEDS_CONSENT"]
    customer_message: str; supervisor_note: str; audit_id: str | None = None

@server.tool(title="Book a service visit",
             annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
def book_visit(ticket_id: TicketId, technician_id: TechId, visit_date: Day,
               requested_by: Annotated[str, Field(min_length=3, description="who asked, e.g. agent:desk-bot for user:asha")],
               customer_consent_recorded: bool = False) -> Booking:
    """Book a technician for an open ticket. Refuses if any rule is violated; asks for consent if the work is chargeable."""
    v = SAF[f"visit_{ticket_id}_{technician_id}_{visit_date.isoformat()}"]
    if (v, RDF.type, SAF.ServiceVisit) in DATA:          # idempotent: the same request twice books once
        return Booking(status="ALREADY_BOOKED", customer_message="Your visit is already booked.",
                       supervisor_note=f"Duplicate request ignored for {short(v)}.")
    v, trial, reasons, warnings = _check(ticket_id, technician_id, visit_date)
    if reasons:
        return Booking(status="REFUSED",
                       customer_message="We are arranging a qualified technician and will confirm a time with you today.",
                       supervisor_note=f"Refused {ticket_id} with {technician_id} on {visit_date}: " + " ".join(reasons))
    if warnings and not customer_consent_recorded:
        return Booking(status="NEEDS_CONSENT",
                       customer_message="This repair is not covered by your warranty. We need your written consent to the charge before we book.",
                       supervisor_note="Chargeable work: " + " ".join(warnings))
    for tr in trial.triples((v, None, None)): DATA.add(tr)
    DATA.set((SAF[ticket_id], SAF.status, Literal("scheduled")))
    act = SAF[f"act_{uuid.uuid4().hex[:8]}"]
    for tr in [(act, RDF.type, PROV.Activity), (act, PROV.generated, v),
               (act, PROV.wasAssociatedWith, Literal(requested_by)),
               (act, PROV.endedAtTime, Literal(datetime.now(timezone.utc).replace(microsecond=0), datatype=XSD.dateTime)),
               (act, SAF.ontologyVersion, Literal(f"{VERSION}+{FINGERPRINT}"))]:
        AUDIT.add(tr)
    if warnings: AUDIT.add((act, RDFS.comment, Literal("Customer consent recorded: " + " ".join(warnings))))
    return Booking(status="BOOKED", customer_message=f"Your technician visit is booked for {visit_date:%d %B %Y}.",
                   supervisor_note=f"{label(SAF[technician_id])} booked for {ticket_id} on {visit_date}.", audit_id=short(act))

if __name__ == "__main__":
    server.run()     # stdio by default
