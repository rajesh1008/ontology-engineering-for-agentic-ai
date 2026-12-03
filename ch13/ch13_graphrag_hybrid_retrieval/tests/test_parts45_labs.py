from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
def test_parts45_labs() -> None:
    root = Path(__file__).resolve().parents[2]
    for script, checks in [
        ("ch13_graphrag_hybrid_retrieval/graphrag_lab.py", lambda m: m["f1"] > 0.5 and m["policy_and_poison_filtered_chunks"] == ["c1"]),
        ("ch14_operational_ontology_mcp/operational_mcp_lab.py", lambda m: m["schema_bad_payload_rejected"] and m["pdp_refund"] == "DENY_LEAST_PRIVILEGE"),
        ("ch15_memory_pddl_htn/memory_pddl_htn_lab.py", lambda m: m["pddl_plan"] == ["reserve_part", "book_visit"] and not m["validator_bad_plan_skipped_part"]),
        ("ch16_uncertainty_neurosymbolic_agents/uncertainty_lab.py", lambda m: m["subjective_fused"]["u"] < 0.25 and m["drift_alert_triggered"]),
    ]:
        p = root / script
        subprocess.run([sys.executable, str(p)], check=True)
        m = json.loads((p.parent / "metrics.json").read_text())
        assert checks(m)
