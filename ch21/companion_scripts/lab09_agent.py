"""Lab 9: a tiny agent loop. The local model sees only what the MCP server advertises and can only act through it."""
import asyncio, json, sys
sys.path.insert(0, "labs"); sys.path.insert(0, "labs/lab09")
from mcp import Client
from saffron_mcp import server
from llm_common import ask

TASK = ("Asha Menon's ticket is ticket_103. She wants a visit on 2026-12-03. Dev Malhotra (tech_dev) is free that day: "
        "book him if the rules allow it; otherwise book Meera Joshi (tech_meera) if she is allowed. Then tell me what happened.")

async def main():
    async with Client(server) as c:
        tools = (await c.list_tools()).tools
        catalogue = "\n".join(f"- {t.name}: {t.description} Inputs: {json.dumps(t.input_schema['properties'])}" for t in tools)
        system = (f"{c.server_info.name} instructions: {c.instructions}\nYou are a service-desk agent. Tools:\n{catalogue}\n"
                  "Reply with JSON: the next tool and its arguments, or tool='final_answer' with a short answer. One step at a time. "
                  "Use requested_by='agent:desk-bot for user:asha'.")
        # Each tool's own input schema becomes part of the decoding grammar: the model can only emit valid calls.
        def strip(sch):   # drop titles/descriptions; spell \d as [0-9], which llama.cpp's grammar converter handles
            return {k: (strip(v) if isinstance(v, dict) else v.replace("\\d", "[0-9]") if k == "pattern" else v)
                    for k, v in sch.items() if k not in ("title", "description")}
        options = [{"type": "object", "properties": {"tool": {"const": t.name},
                    "arguments": {**strip(t.input_schema), "additionalProperties": False}},
                    "required": ["tool", "arguments"]} for t in tools]
        options.append({"type": "object", "properties": {"tool": {"const": "final_answer"}, "answer": {"type": "string"}},
                        "required": ["tool", "answer"]})
        schema = {"oneOf": options}
        history, seen, booked, nudged = f"Task: {TASK}", set(), False, False
        for step in range(1, 7):
            raw = ask(system, history, max_tokens=400, json_schema=schema)
            try:
                move = json.loads(raw)
            except json.JSONDecodeError:
                print(f"Step {step} - unparseable reply, stopping: {raw[:200]}"); break
            if move["tool"] == "final_answer":
                # host-side goal check: the task asked for a booking or a clear refusal of both candidates
                if not booked and not nudged:
                    nudged = True
                    print(f"Step {step} - final answer rejected by host (no booking made yet): {move['answer'][:160]}")
                    history += ("\nHost: your answer describes a next step you have not taken. "
                                "Take it now with a tool call, or explain why it is impossible.")
                    continue
                print(f"Step {step} - final answer: {move['answer']}"); break
            call = json.dumps([move["tool"], move["arguments"]], sort_keys=True)
            if call in seen:                       # host policy: an identical call twice is a loop
                print(f"Step {step} - host stopped a repeated call: {move['tool']}({json.dumps(move['arguments'])})"); break
            seen.add(call)
            r = await c.call_tool(move["tool"], move["arguments"])
            result = (" ".join(getattr(x, "text", "") for x in r.content) if r.is_error
                      else json.dumps(r.structured_content, default=str))
            print(f"Step {step} - {move['tool']}({json.dumps(move['arguments'])})\n         -> {'ERROR ' if r.is_error else ''}{result[:300]}")
            if move["tool"] == "book_visit" and not r.is_error and r.structured_content.get("status") == "BOOKED":
                booked = True
            history += f"\nYou called {move['tool']}({json.dumps(move['arguments'])}). Result: {result}"
        print("Audit records written:", (await c.read_resource("saffron://audit/recent")).contents[0].text.count("prov:Activity"))

asyncio.run(main())
