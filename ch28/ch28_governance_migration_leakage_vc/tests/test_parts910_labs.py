"""Pytest suite for Chapters 25-28 Mastery Labs (Labs 12, 13, 15 + Cross-Industry + Conformal + VC 2.0)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_commercial_banking_capstone_and_cross_industry_deterministic():
    script = ROOT / "labs" / "ch26_commercial_banking_capstone" / "commercial_banking_capstone_lab.py"
    r1 = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    r2 = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    d1, d2 = json.loads(r1.stdout), json.loads(r2.stdout)
    assert d1["sha256"] == d2["sha256"]
    assert d1["capstone_rubric"]["total_score"] == 100
    assert d1["capstone_rubric"]["passed"] is True
    assert d1["part_a_commercial_banking"]["hermit_consistent"] is True
    assert len(d1["part_a_commercial_banking"]["shacl_violations"]) == 2
    ubos = d1["part_a_commercial_banking"]["ubo_analysis_vanguard"]["ubos_ge_25pct"]
    assert len(ubos) == 1 and ubos[0]["person"] == "elena_vance" and ubos[0]["effective_pct"] == 50.0


def test_governance_migration_leakage_vc_conformal_deterministic():
    script = ROOT / "labs" / "ch28_governance_migration_leakage_vc" / "governance_migration_leakage_lab.py"
    r1 = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    r2 = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    d1, d2 = json.loads(r1.stdout), json.loads(r2.stdout)
    assert d1["sha256"] == d2["sha256"]
    assert d1["part1_migration_lab12"]["rollback_exact_match"] is True
    assert d1["part2_inference_leakage_lab13"]["shared_graph_inference_leakage_detected"] is True
    assert d1["part2_inference_leakage_lab13"]["isolated_tenant_b_leakage_detected"] is False
    assert d1["part3_w3c_vc2_ed25519"]["valid_signature_verified"] is True
    assert d1["part3_w3c_vc2_ed25519"]["tampered_claim_verified"] is False
    assert d1["part4_conformal_sampling_telemetry"]["human_expert_cohens_kappa"] > 0.60
