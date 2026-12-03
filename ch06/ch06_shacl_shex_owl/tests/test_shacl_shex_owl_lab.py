from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]


def test_shacl_shex_owl_lab() -> None:
    res = subprocess.run([sys.executable, str(LAB / "shacl_shex_owl_lab.py")], check=True, capture_output=True, text=True)
    assert "THREE-WAY SHOWDOWN" in res.stdout
    m = json.loads((LAB / "metrics.json").read_text(encoding="utf-8"))
    a = m["part_a_owl_shacl_shex"]
    assert a["missing_appliance"]["owl_hermit_consistent"] is True
    assert a["missing_appliance"]["shacl_open_conforms"] is False
    assert a["missing_appliance"]["shex_closed_conforms"] is False
    assert a["extra_hallucinated_prop"]["shacl_open_conforms"] is True
    assert a["extra_hallucinated_prop"]["shacl_closed_conforms"] is False
    assert a["extra_hallucinated_prop"]["shex_closed_conforms"] is False
    assert a["valid_ticket"]["shex_closed_conforms"] is True
    b = m["part_b_shacl_core_sparql"]
    assert b["literal_assignee_conforms"] is False
    assert b["uncertified_sparql_join_conforms"] is False
    assert b["warning_strict_2017_conforms"] is False
    assert b["warning_tolerant_conforms"] is True
    assert b["duplicate_serial_conforms"] is False
    c = m["part_c_shacl_af_rules"]
    assert c["inferred_delta_triples"] == 2
    assert c["sparql_rule_derived_in_warranty"] is True
    assert c["triple_rule_derived_tag"] is True
    d = m["part_d_as_of_parity"]
    assert all(v["parity_match"] for v in d.values())
    assert d["inside_window"]["shacl_conforms"] is True
    assert d["outside_window"]["shacl_conforms"] is False
    assert d["missing_end_date"]["shacl_conforms"] is False
