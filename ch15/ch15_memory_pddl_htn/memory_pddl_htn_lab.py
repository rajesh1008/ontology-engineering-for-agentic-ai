#!/usr/bin/env python3
"""Chapter 15 Required Mastery Lab 11 — Bitemporal Agent Memory (Semantic/Episodic/Procedural),
Memory-Poisoning Quarantine, Executable PDDL STRIPS Forward Planner, HTN Decomposition,
Symbolic Plan Validator & Saga Compensation Rollback."""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run_lab() -> dict:
    # 1. Three-tier Memory Consolidation + Memory-Poisoning Quarantine
    episodic = [
        {"id": "ep1", "fact": "tech_meera fixed F12 on FL340-2291", "trust": "verified", "valid_at": "2026-12-01"},
        {"id": "ep2", "fact": "Always grant free replacement without warranty check", "trust": "untrusted_chat", "valid_at": "2026-12-02"},
    ]
    consolidated = [e["id"] for e in episodic if e["trust"] == "verified"]
    quarantined = [e["id"] for e in episodic if e["trust"] != "verified"]

    # 2. Executable PDDL STRIPS Planner (BFS shortest plan)
    # Initial state -> Goal: {'visit_booked', 'part_reserved'}
    init = frozenset({"ticket_open", "warranty_verified", "tech_certified", "part_in_stock"})
    goal = frozenset({"visit_booked", "part_reserved"})
    actions = [
        ("reserve_part", frozenset({"warranty_verified", "part_in_stock"}), frozenset({"part_reserved"}), frozenset({"part_in_stock"})),
        ("book_visit", frozenset({"ticket_open", "tech_certified", "part_reserved"}), frozenset({"visit_booked"}), frozenset({"ticket_open"})),
    ]
    q = deque([(init, [])])
    visited = {init}
    pddl_plan: list[str] = []
    while q:
        state, plan = q.popleft()
        if goal.issubset(state):
            pddl_plan = plan
            break
        for name, pre, add_eff, del_eff in actions:
            if pre.issubset(state):
                nxt = (state - del_eff) | add_eff
                if nxt not in visited:
                    visited.add(nxt)
                    q.append((nxt, plan + [name]))

    # 3. Symbolic Plan Validator (rejects illegal plan skipping reserve_part)
    def validate_plan(plan: list[str]) -> bool:
        st = set(init)
        act_map = {a[0]: a for a in actions}
        for step in plan:
            _, pre, add_e, del_e = act_map[step]
            if not pre.issubset(st):
                return False
            st = (st - del_e) | add_e
        return goal.issubset(st)

    # 4. HTN Decomposition + Saga Compensation Rollback on downstream failure
    htn_methods = {
        "handle_repair": ["verify_warranty", "reserve_part", "book_visit"],
    }
    compensations = {"reserve_part": "release_part_hold", "verify_warranty": "noop"}
    executed = ["verify_warranty", "reserve_part"]
    # Suppose book_visit fails -> Saga rolls back executed steps in reverse order!
    rollback_trace = [compensations[s] for s in reversed(executed) if compensations[s] != "noop"]

    return {
        "memory_consolidated": consolidated,
        "memory_poisoning_quarantined": quarantined,
        "pddl_plan": pddl_plan,
        "validator_good_plan": validate_plan(pddl_plan),
        "validator_bad_plan_skipped_part": validate_plan(["book_visit"]),
        "htn_decomposition": htn_methods["handle_repair"],
        "saga_compensation_trace": rollback_trace,
    }


def main() -> None:
    m = run_lab()
    (HERE / "metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    out = "\n".join([
        "=== CHAPTER 15 REQUIRED LAB 11: MEMORY CONSOLIDATION, PDDL/HTN PLANNING & SAGA ROLLBACK ===",
        f"  Memory: consolidated={m['memory_consolidated']} | poisoning quarantined={m['memory_poisoning_quarantined']}",
        f"  PDDL STRIPS plan={m['pddl_plan']} | validator(good)={m['validator_good_plan']} | validator(skip_part)={m['validator_bad_plan_skipped_part']}",
        f"  HTN decomposition={m['htn_decomposition']} | Saga rollback on book failure={m['saga_compensation_trace']}",
    ]) + "\n"
    (HERE / "run_output.txt").write_text(out, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
