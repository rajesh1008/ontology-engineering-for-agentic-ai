from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
LAB = Path(__file__).resolve().parents[1]
def test_ch09_vkg_er_lab() -> None:
    subprocess.run([sys.executable, str(LAB / "vkg_er_lab.py")], check=True)
    m = json.loads((LAB / "metrics.json").read_text())
    assert len(m["vkg_pushed_rows"]) == 1
    assert m["rml_materialised_triples"] == 8
    assert m["er_blocked_candidates"] == 1 and len(m["er_matches"]) == 1
    assert m["truth_discovery_reliability"]["s_erp"] > m["truth_discovery_reliability"]["s_legacy"]
    assert m["truth_discovery_u1"] == "Pune"
