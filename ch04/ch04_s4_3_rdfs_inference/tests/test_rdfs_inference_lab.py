"""Automated pytest verification suite for the Section 4.3 RDFS Inference Laboratory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_rdfs_lab_invariants():
    mp = LAB_DIR / "metrics.json"
    if not mp.exists():
        subprocess.run([sys.executable, str(LAB_DIR / "rdfs_inference_lab.py")], cwd=LAB_DIR, check=True)
    m = json.loads(mp.read_text(encoding="utf-8"))

    # Part A: RDFS rules & conjunctive multiple domains
    assert set(m["part_a"]["fl340_types"]) == {"saf:Appliance", "saf:Product", "saf:Refrigerator"}
    assert m["part_a"]["w_types"] == ["saf:Warranty"]
    assert set(m["part_a"]["ticket_201_types"]) == {"saf:ServiceTicket", "saf:DispatchRecord"}
    assert m["part_a"]["subprop_entailed"] is True

    # Part B: Materialised vs query-time paths & retraction
    assert m["part_b"]["simple_app"] == []
    assert m["part_b"]["path_app"] == ["saf:AW7-0817", "saf:FL340-2291"]
    assert m["part_b"]["mat_app"] == ["saf:AW7-0817", "saf:FL340-2291"]
    assert m["part_b"]["path_war"] == []
    assert m["part_b"]["mat_war"] == ["saf:W-std-2291"]
    assert m["part_b"]["after_delete"] is False
    assert m["part_b"]["after_recompute"] is True

    # Part C: Misleading fixtures
    assert m["part_c"]["note_is_ticket"] is True
    assert m["part_c"]["ravi_is_appliance"] is True
    assert m["part_c"]["leaflet_is_elig"] is True
    assert m["part_c"]["retracted_leaked"] is True
    assert m["part_c"]["typo_present"] is True
    assert m["part_c"]["unapproved_preds"] == ["saf:ownss"]

    # Part D: SHACL interaction & mutation
    assert m["part_d"]["good_none_conforms"] is True
    assert m["part_d"]["bad_none_conforms"] is False
    assert m["part_d"]["bad_none_violations"] == 1
    assert m["part_d"]["bad_rdfs_conforms"] is True
    assert m["part_d"]["bad_rdfs_violations"] == 0
    assert m["part_d"]["sep_mutated_graph"] is False
    assert m["part_d"]["inp_mutated_graph"] is True

    # Part E: Lists vs repeated predicates vs n-ary
    assert m["part_e"]["list_triples"] == 8
    assert m["part_e"]["direct_is_bnode"] is True
    assert m["part_e"]["path_names"] == ["Meera Joshi", "Ravi Deshmukh"]
    assert m["part_e"]["rep_triples"] == 5
    assert m["part_e"]["rep_names"] == ["Meera Joshi", "Ravi Deshmukh"]
    assert len(m["part_e"]["nary_ordered"]) == 2

    # Part F: RDFS vs OWL 2 DL boundary
    assert m["part_f"]["rdfs_notices_clash"] is False
    assert m["part_f"]["hermit_comment_only_consistent"] is True
    assert m["part_f"]["hermit_with_disjoint_consistent"] is False
