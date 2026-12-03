"""Automated pytest verification suite for the Section 3.4 (G2) Foundational Alignment Lab."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_foundational_alignment_invariants():
    mp = LAB_DIR / "metrics.json"
    if not mp.exists():
        subprocess.run([sys.executable, str(LAB_DIR / "foundational_alignment_lab.py")], cwd=LAB_DIR, check=True)
    m = json.loads(mp.read_text(encoding="utf-8"))

    # Part A: BFO 2020
    assert m["part_a_bfo"]["has_process_profile_in_bfo2020"] is False
    assert m["part_a_bfo"]["has_history_in_bfo2020"] is True
    assert m["part_a_bfo"]["good_consistent"] is True
    assert m["part_a_bfo"]["bad_role_disp_consistent"] is False
    assert m["part_a_bfo"]["bad_qual_real_consistent"] is False

    # Part B: DOLCE/DUL
    assert m["part_b_dul"]["good_consistent"] is True
    assert m["part_b_dul"]["bad_qual_reg_consistent"] is False

    # Part C: UFO/gUFO
    assert m["part_c_gufo"]["good_consistent"] is True
    assert m["part_c_gufo"]["bad_rel_obj_consistent"] is False
    assert m["part_c_gufo"]["bad_qual_mode_consistent"] is False

    # Part D: Cross-foundation false-equivalence proofs
    assert m["part_d_cross"]["naive_eq_1_consistent"] is False
    assert m["part_d_cross"]["naive_eq_2_consistent"] is False
    assert m["part_d_cross"]["safe_bridge_consistent"] is True
