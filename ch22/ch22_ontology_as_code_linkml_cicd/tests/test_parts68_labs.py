from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
def test_parts68_labs() -> None:
    root = Path(__file__).resolve().parents[2]
    p19 = root / "ch19_ontology_matching_sssom/matching_sssom_lab.py"
    subprocess.run([sys.executable, str(p19)], check=True)
    m19 = json.loads((p19.parent / "metrics.json").read_text())
    assert m19["coherent_before_repair"] is False and m19["coherent_after_repair"] is True
    assert m19["recall_plus_nontrivial"] == 1.0
    p22 = root / "ch22_ontology_as_code_linkml_cicd/ontology_as_code_lab.py"
    subprocess.run([sys.executable, str(p22)], check=True)
    m22 = json.loads((p22.parent / "metrics.json").read_text())
    assert m22["linkml_shacl_ok_conforms"] is True and m22["linkml_shacl_bad_conforms"] is False
    assert m22["semantic_diff_lost_entailments"] == ["Appliance"]
    assert m22["mutation_kill_rate"] == 1.0
