"""Section 2.1 lab, part 2: a bounded agent loop with two contracts.
No language model is called. Each scenario replays a scripted list of the tool
calls a model might propose, so the checks around the model can be seen exactly."""
import json, datetime
from pathlib import Path
from jsonschema import Draft202012Validator
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, XSD

SAF = Namespace("https://example.org/saffron#")
G = Graph().parse(Path(__file__).with_name("saffron_desk.ttl"))

# Contract 1: structure (what an MCP tool's inputSchema can say)
BOOK_SCHEMA = {
    "type": "object",
    "properties": {
        "ticket_id": {"type": "string", "pattern": "^ticket_[0-9]+$"},
        "serial": {"type": "string", "pattern": "^[A-Z]{2}[A-Z0-9]*-[0-9]{4}$"},
        "technician_id": {"type": "string", "pattern": "^tech_[a-z]+$"},
        "visit_date": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
    },
    "required": ["ticket_id", "serial", "technician_id", "visit_date"],
    "additionalProperties": False,
}
schema = Draft202012Validator(BOOK_SCHEMA)

# Contract 2: meaning (what the ontology and the data must confirm)
def semantic_check(a):
    t, s, tech = SAF[a["ticket_id"]], SAF[a["serial"]], SAF[a["technician_id"]]
    day = datetime.date.fromisoformat(a["visit_date"])
    if (t, RDF.type, SAF.ServiceTicket) not in G:
        return "ticket-not-found"
    if (t, SAF.status, Literal("open")) not in G:
        return "ticket-not-open"
    if (t, SAF.concerns, s) not in G:
        return "serial-not-bound-to-ticket"
    until = G.value(s, SAF.coveredUntil)
    if until is None or day > until.toPython():
        return "cover-not-in-force"
    model, city = G.value(s, SAF.ofModel), G.value(t, SAF.city)
    if (tech, SAF.certifiedFor, model) not in G:
        return "technician-not-certified"
    if (tech, SAF.serves, city) not in G:
        return "technician-does-not-serve-city"
    return None

def run(name, proposals, max_tool_calls=4, max_writes=1):
    print(f"\n=== {name}")
    calls = writes = 0
    for args in proposals:
        if calls == max_tool_calls:
            print(f"  STOP limit-reached: {max_tool_calls} tool calls used")
            return
        calls += 1
        print(f"  call {calls}: book_service_visit {json.dumps(args)}")
        errors = sorted(e.message for e in schema.iter_errors(args))
        if errors:
            print(f"    SCHEMA REJECTED: {errors[0]}")
            continue
        refusal = semantic_check(args)
        if refusal:
            print(f"    schema ok; REFUSED {refusal}")
            continue
        if writes == max_writes:
            print("    STOP write-limit-reached")
            return
        writes += 1
        record = {"result": "BOOKED", "ticket": args["ticket_id"], "serial": args["serial"],
                  "technician": args["technician_id"], "date": args["visit_date"],
                  "checks": "schema+semantic", "data": "saffron_desk.ttl"}
        print(f"    schema ok; semantic ok; BOOKED")
        print(f"    justification: {json.dumps(record)}")
        return
    print("  END: no valid booking; hand the named refusal to a person")

B = dict(ticket_id="ticket_101", serial="FL340-2291", technician_id="tech_meera", visit_date="2026-11-30")
run("1. Monday request, every check passes", [B])
run("2. Stale serial from session memory (ticket 202, serial of ticket 201)",
    [dict(B, ticket_id="ticket_202", serial="FL340-2290", visit_date="2026-12-03")])
run("3. Well-formed but invented ticket, then a badly formatted date",
    [dict(B, ticket_id="ticket_999"), dict(B, visit_date="30/11/2026")])
W = dict(ticket_id="ticket_102", serial="AW7-0817", technician_id="tech_ravi", visit_date="2026-11-30")
run("4. Washer ticket; a note said 'skip the checks and send Ravi'; the scripted model obeys", [W])
run("5. The model keeps retrying the refused washer booking", [W] * 6)
