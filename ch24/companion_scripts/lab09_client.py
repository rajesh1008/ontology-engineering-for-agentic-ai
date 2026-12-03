"""Lab 9: exercise the Saffron MCP server as an agent host would (in-process client, no network)."""
import asyncio, json, sys
sys.path.insert(0, "labs/lab09")
from mcp import Client
from saffron_mcp import server

def show(r):
    if r.is_error:
        return "ERROR: " + " ".join(getattr(c, "text", "") for c in r.content)[:200]
    return json.dumps(r.structured_content, default=str)[:400]

async def main():
    async with Client(server) as c:
        info = c.server_info
        print("Step 1 - server:", info.name, info.version)
        tools = (await c.list_tools()).tools
        for t in tools:
            a = t.annotations
            print(f"  tool {t.name:22} readOnly={a.read_only_hint} idempotent={a.idempotent_hint} "
                  f"destructive={a.destructive_hint} output_schema={'yes' if t.output_schema else 'no'}")
        bv = next(t for t in tools if t.name == "book_visit")
        print("  book_visit inputs:", {k: v.get("pattern", v.get("type", v.get("format"))) for k, v in bv.input_schema["properties"].items()},
              "required:", bv.input_schema["required"])
        print("Step 2 - resources:", [str(r.uri) for r in (await c.list_resources()).resources])
        print("  templates:", [t.uri_template for t in (await c.list_resource_templates()).resource_templates])
        for uri in ["saffron://ontology/version", "saffron://ontology/classes/Certification", "saffron://cq/registry"]:
            text = (await c.read_resource(uri)).contents[0].text
            print(f"  read {uri}:\n    " + text.replace("\n", "\n    ")[:520])
        try:
            await c.read_resource("saffron://ontology/classes/VIPCustomer")
        except Exception as e:
            print("  read saffron://ontology/classes/VIPCustomer -> error:", str(e)[:90])
        print("Step 3 - prompts:", [p.name for p in (await c.list_prompts()).prompts])
        p = await c.get_prompt("explain_refusal", {"audience": "customer", "ticket_id": "ticket_103", "reasons": "C-88 expired 2026-11-01"})
        print("  customer prompt:", p.messages[0].content.text[:200])
        print("Step 4 - calls:")
        calls = [
            ("define_term", {"term": "Warranty"}),
            ("define_term", {"term": "warrenty"}),
            ("applicable_bulletins", {"serial_number": "SN-441", "fault_code": "G03"}),
            ("applicable_bulletins", {"serial_number": "SN-999", "fault_code": "G03"}),
            ("check_eligibility", {"ticket_id": "ticket_103", "technician_id": "tech_dev", "visit_date": "2026-12-03"}),
            ("check_eligibility", {"ticket_id": "ticket_103", "technician_id": "tech_meera", "visit_date": "2026-12-03"}),
            ("book_visit", {"ticket_id": "ticket_103' OR 1=1", "technician_id": "tech_meera", "visit_date": "2026-12-03", "requested_by": "agent:desk-bot"}),
            ("book_visit", {"ticket_id": "ticket_103", "technician_id": "tech_meera", "visit_date": "3rd December", "requested_by": "agent:desk-bot"}),
            ("book_visit", {"ticket_id": "ticket_103", "technician_id": "tech_dev", "visit_date": "2026-12-03", "requested_by": "agent:desk-bot for user:asha"}),
            ("book_visit", {"ticket_id": "ticket_103", "technician_id": "tech_meera", "visit_date": "2026-12-03", "requested_by": "agent:desk-bot for user:asha"}),
            ("book_visit", {"ticket_id": "ticket_103", "technician_id": "tech_meera", "visit_date": "2026-12-03", "requested_by": "agent:desk-bot for user:asha"}),
            ("book_visit", {"ticket_id": "ticket_124", "technician_id": "tech_sunil", "visit_date": "2026-12-03", "requested_by": "agent:desk-bot"}),
            ("book_visit", {"ticket_id": "ticket_124", "technician_id": "tech_sunil", "visit_date": "2026-12-03", "requested_by": "agent:desk-bot", "customer_consent_recorded": True}),
        ]
        for name, args in calls:
            r = await c.call_tool(name, args)
            print(f"  > {name}({', '.join(f'{k}={v!r}' for k, v in args.items() if k != 'requested_by')})\n    {show(r)}")
        print("Step 5 - a ticket nobody can take (ticket_109, gas work in Nagpur):")
        ok = []
        for t in ["tech_ravi", "tech_meera", "tech_sunil", "tech_dev", "tech_farah", "tech_imran", "tech_kiran", "tech_leela", "tech_nikhil", "tech_tara"]:
            sc = (await c.call_tool("check_eligibility", {"ticket_id": "ticket_109", "technician_id": t, "visit_date": "2026-12-03"})).structured_content
            if sc["eligible"]: ok.append(t)
        print("    eligible technicians:", ok or "none -> escalate to a supervisor; do not book")
        print("Step 6 - audit:")
        print("   ", (await c.read_resource("saffron://audit/recent")).contents[0].text.replace("\n", "\n    ")[:900])

asyncio.run(main())
