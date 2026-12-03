"""Automated regression tests for Gap-Fill G4 (§§3.2.4–3.2.6) Mereology, Dependence & OntoUML Lab."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_ontouml_mereology_lab_deterministic_and_verified() -> None:
    script = LAB_DIR / "ontouml_mereology_lab.py"
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out1 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out2 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    assert out1 == out2, "Output must be byte-identical across runs"

    m = json.loads((LAB_DIR / "metrics.json").read_text(encoding="utf-8"))

    # Part A: Mereology
    assert m["part_a"]["valve_componentOf_fridge"] is True
    assert m["part_a"]["igniter_memberOf_warehouse"] is False
    assert m["part_a"]["arm_in_team"] is False
    assert m["part_a"]["self_proper_part_rejected"] is True

    # Part B: Dependence
    assert m["part_b"]["orphan_hermit_consistent"] is True
    assert m["part_b"]["orphan_shacl_conforms"] is False
    assert m["part_b"]["quality_migration_rejected"] is True

    # Part C: OntoUML -> OWL 2 DL + SHACL
    assert m["part_c"]["anita_customer_party"] is True
    assert m["part_c"]["phase_overlap_rejected"] is True
    assert m["part_c"]["dual_kind_rejected"] is True
    assert m["part_c"]["shacl_clean_conforms"] is True
    assert m["part_c"]["shacl_bad_conforms"] is False
    assert m["part_c"]["shacl_bad_violations"] == 2
