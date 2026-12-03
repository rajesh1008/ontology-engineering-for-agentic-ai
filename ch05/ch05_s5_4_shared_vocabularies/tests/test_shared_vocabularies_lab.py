"""Automated regression tests for Section 5.4 Shared Vocabularies Laboratory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_shared_vocabularies_lab_deterministic_and_verified() -> None:
    script = LAB_DIR / "shared_vocabularies_lab.py"
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out1 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out2 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    assert out1 == out2

    m = json.loads((LAB_DIR / "metrics.json").read_text(encoding="utf-8"))
    assert m["prov"]["version"] == "0.5.4" and m["prov"]["human"] == "tech_meera"
    assert m["time"]["meets_contig"] is True and m["time"]["cov_contig"] is True
    assert m["time"]["meets_gapped"] is False and m["time"]["cov_gapped"] is False
    assert m["sosa_qudt"][0]["celsius"] == 4.0 and m["sosa_qudt"][0]["fault_f12"] is False
    assert m["sosa_qudt"][1]["celsius"] == 9.5 and m["sosa_qudt"][1]["fault_f12"] is True
    assert m["dcat_dqv"]["score"] == 0.985 and m["dcat_dqv"]["pass"] is True
    assert m["odrl"]["read_booking"].startswith("PERMITTED")
    assert m["odrl"]["read_marketing"] == "DENIED_DEFAULT"
    assert m["odrl"]["distribute"] == "PROHIBITED"
    assert any("bulletinTitle->dcterms:title" in x for x in m["linter"])
