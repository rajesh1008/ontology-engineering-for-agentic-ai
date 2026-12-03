"""Automated regression tests for Section 5.3 SKOS & SKOS-XL Laboratory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_skos_xl_lab_deterministic_and_verified() -> None:
    script = LAB_DIR / "skos_xl_lab.py"
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out1 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out2 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    assert out1 == out2

    m = json.loads((LAB_DIR / "metrics.json").read_text(encoding="utf-8"))
    assert m["part_a"]["res_alt"] == ["F12"]
    assert m["part_a"]["res_typo"] == ["F12"]
    assert m["part_a"]["res_hi"] == ["F12"]
    assert m["part_a"]["gate_code"] == "ok"
    assert m["part_a"]["gate_label"] == "label_sent_as_notation"
    assert m["part_a"]["gate_para"] == "notation_not_in_scheme"
    assert m["part_b"]["raw_pref"] == 0 and m["part_b"]["after_pref"] == 2
    assert m["part_c"]["clean_conforms"] is True
    assert m["part_c"]["bad_conforms"] is False
    assert m["part_c"]["s14"] and m["part_c"]["s13"] and m["part_c"]["s27"]
    assert m["part_d"]["exact_2hop"] is True
    assert m["part_d"]["close_2hop"] is False
