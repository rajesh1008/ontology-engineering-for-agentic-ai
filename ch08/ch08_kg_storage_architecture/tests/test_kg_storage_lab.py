from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
LAB = Path(__file__).resolve().parents[1]
def test_ch08_storage_lab() -> None:
    subprocess.run([sys.executable, str(LAB / "kg_storage_lab.py")], check=True)
    m = json.loads((LAB / "metrics.json").read_text())
    assert m["join_plan_selective_rows"] < m["join_plan_naive_rows"]
    assert m["locality_shard_edge_cuts"] < m["hash_shard_edge_cuts"]
    assert m["bitemporal_dec01_as_known_dec01"] == "in_force"
    assert m["bitemporal_dec01_as_known_dec04"] == "revoked"
    assert m["pg_schema_valid_nodes"] == ["n1"]
