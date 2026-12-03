"""Automated regression tests for Section 5.2 OWL Workshop & Justifications Lab (Lab 2)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_owl_workshop_lab_deterministic_and_verified() -> None:
    script = LAB_DIR / "owl_workshop_lab.py"
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out1 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out2 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    assert out1 == out2, "Output must be byte-identical across consecutive runs"

    m = json.loads((LAB_DIR / "metrics.json").read_text(encoding="utf-8"))

    # Part A
    assert m["part_a"]["chain_derived"] is True
    assert m["part_a"]["open_derived"] is True
    assert m["part_a"]["nonsimple_rejected"] is True

    # Part B
    assert m["part_b"]["key_merged_to_fridge"] is True
    assert m["part_b"]["key_with_diff_inconsistent"] is True
    assert m["part_b"]["shacl_unique_conforms"] is False

    # Part C
    assert m["part_c"]["empty_satisfies_only"] is True
    assert m["part_c"]["empty_satisfies_closed"] is False
    assert m["part_c"]["enum_4th_no_diff_consistent"] is True
    assert m["part_c"]["enum_4th_with_diff_inconsistent"] is True

    # Part D
    assert len(m["part_d"]["unsat_justification_axioms"]) >= 3
    assert len(m["part_d"]["incons_justification_axioms"]) >= 3
    assert m["part_d"]["post_repair_consistent"] is True
