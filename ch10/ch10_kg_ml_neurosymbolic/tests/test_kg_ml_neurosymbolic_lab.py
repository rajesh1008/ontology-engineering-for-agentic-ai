from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
LAB = Path(__file__).resolve().parents[1]
def test_ch10_kg_ml_lab() -> None:
    subprocess.run([sys.executable, str(LAB / "kg_ml_neurosymbolic_lab.py")], check=True)
    m = json.loads((LAB / "metrics.json").read_text())
    assert m["transe_filtered_mrr"] >= 0.8
    assert m["box_fridge_in_appliance"] is True and m["box_appliance_disjoint_customer"] is True
    assert m["amie_pca_confidence"] == 1.0
    assert m["neurosymbolic_product_tnorm"] == 0.765
    assert m["nl2sparql_bad_rejected"] is True and m["nl2sparql_good_accepted"] is True
