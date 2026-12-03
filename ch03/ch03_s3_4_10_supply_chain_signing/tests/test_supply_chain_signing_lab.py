"""Automated regression tests for Gap-Fill G3 (§3.4.10) Supply-Chain Signing Laboratory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_supply_chain_signing_lab() -> None:
    script = LAB_DIR / "supply_chain_signing_lab.py"
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out1 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
    out2 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    assert out1 == out2, "Output must be byte-identical across runs"

    m = json.loads((LAB_DIR / "metrics.json").read_text(encoding="utf-8"))

    # Part A: Ed25519 + in-toto/SLSA attestation
    pa = m["part_a"]
    assert pa["verify_intact"] is True
    assert pa["tampered_digest_matches"] is False
    assert pa["verify_tampered_att"] is False
    assert pa["verify_wrong_key"] is False

    # Part B: Catalog & diamond conflict
    pb = m["part_b"]
    assert pb["pinned_status"] == "ok"
    assert pb["unpinned_status"] == "import_not_pinned"
    assert "https://example.org/saffron-kernel" in pb["diamond_conflicts"]

    # Part C: Semantic compatibility gate
    pc = m["part_c"]
    assert pc["v100_consistent"] is True
    assert pc["v110_status"].startswith("COMPATIBLE")
    assert "entailment dropped" in pc["v200_status"]
    assert "HermiT inconsistency" in pc["v201_status"]

    # Part D: 4-vector threat mitigation
    pd = m["part_d"]
    assert pd["attack_priv"]["hermit_consistent"] is True
    assert any("privilege_escalation" in f for f in pd["attack_priv"]["findings"])
    assert any("dor_cardinality_bomb" in f for f in pd["attack_dor"]["findings"])
    assert pd["attack_prompt"]["hermit_consistent"] is True
    assert any("annotation_prompt_injection" in f for f in pd["attack_prompt"]["findings"])
