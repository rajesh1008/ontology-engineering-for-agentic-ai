from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]


def test_sparql_reasoning_lab() -> None:
    res = subprocess.run([sys.executable, str(LAB / "sparql_reasoning_lab.py")], check=True, capture_output=True, text=True)
    assert "POTASSCO clingo" in res.stdout
    m = json.loads((LAB / "metrics.json").read_text(encoding="utf-8"))
    assert m["part_a_sparql12_fed"]["sparql12_langdir"] == "rtl"
    assert m["part_a_sparql12_fed"]["fed_pushdown_rows"] == 2
    assert m["part_b_obda_dllite"]["certain_answers"] == ["AW7-0817", "FL340-2291", "FL500-9901"]
    assert m["part_c_clingo_asp"]["covered_fl340"] is True
    assert m["part_c_clingo_asp"]["covered_aw7_retracted"] is True
    assert m["part_c_clingo_asp"]["recursive_valve_in_fl340"] is True
    assert m["part_c_clingo_asp"]["ctd_escalation_obligated"] is True
    assert m["part_d_abduction_lcw"]["abductive_best_explanation"] == "clogged_evap_coil"
    assert m["part_d_abduction_lcw"]["epistemic_ravi_aw7_lcw"] == "LCW_FALSE"
    assert m["part_e_dred_semiring"]["after_delete_safety_rederived"] is True
    assert m["part_e_dred_semiring"]["after_delete_vip_retracted"] is True
    assert len(m["part_f_stream_belnap"]["stream_alerts"]) == 1
    assert m["part_f_stream_belnap"]["belnap_evap_fault"] == "BOTH_CONTRADICTORY"
    assert m["part_f_stream_belnap"]["belnap_billing_isolated"] == "TRUE"
    assert m["part_g_multi_engine"]["HermiT"]["has_inverse_ownedBy"] is True
    assert m["part_g_multi_engine"]["ELK"]["has_inverse_ownedBy"] is False
    assert m["part_g_multi_engine"]["OWL_RL"]["has_inverse_ownedBy"] is True
