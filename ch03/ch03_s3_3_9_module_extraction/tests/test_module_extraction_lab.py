"""Automated pytest verification suite for the Section 3.3.9 Module Extraction Laboratory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_lab_metrics_and_invariants():
    metrics_path = LAB_DIR / "metrics.json"
    if not metrics_path.exists():
        subprocess.run([sys.executable, str(LAB_DIR / "module_extraction_lab.py")], cwd=LAB_DIR, check=True)
    m = json.loads(metrics_path.read_text(encoding="utf-8"))

    # Part A: PROV-O
    prov = m["part_a_prov"]
    assert prov["MIREOT"]["clash_detected"] is False, "MIREOT must drop Activity disjointWith Entity"
    assert prov["BOT"]["clash_detected"] is True
    assert prov["TOP"]["clash_detected"] is True
    assert prov["STAR"]["clash_detected"] is True
    assert prov["FULL"]["clash_detected"] is True
    assert prov["STAR"]["logical_axioms"] <= prov["BOT"]["logical_axioms"] < prov["TOP"]["logical_axioms"] < prov["FULL"]["logical_axioms"]

    # Part B: BFO 2020
    bfo = m["part_b_bfo"]
    assert bfo["MIREOT"]["clash_detected"] is False, "MIREOT must miss BFO process/material-entity disjointness"
    assert bfo["BOT"]["clash_detected"] is True
    assert bfo["TOP"]["clash_detected"] is True
    assert bfo["STAR"]["clash_detected"] is True
    assert bfo["STAR"]["keeps_entity_root"] is False
    assert bfo["BOT"]["keeps_entity_root"] is True

    # Part C: Saffron Enterprise Agent Projection
    saf = m["part_c_saffron"]
    assert saf["MIREOT"]["q1_covered_claims"] == [], "MIREOT drops equivalentClass definition of CoveredClaim"
    assert saf["MIREOT"]["q2_bad_claim_clash"] is False, "MIREOT drops allValuesFrom + disjointness"
    for mod in ("BOT", "TOP", "STAR", "FULL"):
        assert saf[mod]["q1_covered_claims"] == ["claim_391"]
        assert saf[mod]["q2_bad_claim_clash"] is True
    # Query-preservation boundary: external subtypes of Appliance
    assert len(saf["TOP"]["q3_appliance_subtypes"]) == 3
    assert len(saf["FULL"]["q3_appliance_subtypes"]) == 3
    assert len(saf["STAR"]["q3_appliance_subtypes"]) == 0
    assert saf["STAR"]["tokens_cl100k"] < saf["BOT"]["tokens_cl100k"] < saf["TOP"]["tokens_cl100k"] < saf["FULL"]["tokens_cl100k"]

    # Part D: Syntactic locality from first principles
    loc = m["part_d_locality"]
    assert set(loc["star"]) == {"ax4", "ax5"}
    assert set(loc["bot"]) == {"ax2", "ax3", "ax4", "ax5"}

    # Part E: Import closure, cyclic imports & diamond version skew
    imp = m["part_e_imports"]
    assert "import_cycle_detected" in imp["cyclic"]["outcomes"]
    assert "import_version_conflict" in imp["skew"]["outcomes"]
    assert imp["clean"]["outcomes"] == ["ok"]

    # Part F: Conservative extension compatibility
    con = m["part_f_contract"]
    assert con["v2_safe_added"] == []
    assert ["Warranty", "ServiceRecord"] in con["v2_breaking_added"]
