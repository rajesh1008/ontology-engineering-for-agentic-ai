"""Automated regression suite for Section 5.1 DL & OWL 2 Primer Laboratory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def test_dl_owl_primer_lab_deterministic_and_verified() -> None:
    script = LAB_DIR / "dl_owl_primer_lab.py"
    r1 = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    out1 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    r2 = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    out2 = (LAB_DIR / "run_output.txt").read_text(encoding="utf-8")
    assert out1 == out2, "Output must be byte-identical across consecutive runs"

    m = json.loads((LAB_DIR / "metrics.json").read_text(encoding="utf-8"))

    # Part A: Miniature ALC Tableau
    pa = m["part_a_tableau"]
    assert pa["CoveredFridge ⊑ CoveredAppliance"]["entailed"] is True
    assert pa["Technician ⊑ ∃certifiedFor.FridgeModel ⊔ ∃supervisedBy.SeniorTech"]["entailed"] is True
    assert pa["Appliance ⊑ CoveredAppliance (OWA test)"]["entailed"] is False
    assert pa["Satisfiability of GhostApplianceCustomer"]["satisfiable"] is False

    # Part B: Miniature EL Consequence-Based Classifier
    pb = m["part_b_el_consequence"]
    assert "FridgeComponent" in pb["RefrigerantValve_supers"]
    assert "CoveredAppliance" in pb["CoveredFridge_supers"]
    assert ["RefrigerantValve", "Fridge"] in pb["partOf_links"]

    # Part C: Engine Showdown
    pc = m["part_c"]
    eh = pc["entailments"]["hermit"]
    ee = pc["entailments"]["elk"]
    erl = pc["entailments"]["owlrl"]

    # HermiT (OWL 2 DL) derives all 8 entailments
    assert all(eh.values()), f"HermiT missed entailments: {eh}"
    # ELK (OWL 2 EL) derives existential CoveredAppliance, chained RHS existential FridgeComponent,
    # and LHS-union PriorityCase, but drops inverseOf (ownedBy) and universal allValuesFrom (CertifiedTechnician)
    assert ee["fridge_is_CoveredAppliance"] is True
    assert ee["valve_is_FridgeComponent"] is True
    assert ee["ticket_is_PriorityCase"] is True
    assert ee["fridge_ownedBy_anita"] is False
    assert ee["ravi_is_CertifiedTech"] is False
    # OWL-RL derives domain, subclass, inverse, existential LHS, union, universal,
    # but drops chained RHS existential witness (valve_is_FridgeComponent)
    assert erl["anita_is_Customer"] is True
    assert erl["fridge_ownedBy_anita"] is True
    assert erl["ravi_is_CertifiedTech"] is True
    assert erl["valve_is_FridgeComponent"] is False

    # Incoherence vs Inconsistency, OWA vs SHACL, Non-UNA
    assert pc["incoherent_detected"] is True
    assert pc["inconsistent_detected"] is True
    assert pc["ticket_511_shacl_conforms"] is False
    assert pc["non_una_hermit_merged_types"] is True
    assert pc["non_una_sameAs_inferred"] is True
    assert pc["non_una_with_differentFrom_inconsistent"] is True

    # Part D: 5-Syntax Round-Trip
    pd = m["part_d"]
    assert pd["roundtrip_identical"] is True
    assert "CoveredAppliance" in pd["excerpts"]["ofn"]
    assert "CoveredAppliance" in pd["excerpts"]["omn"]

    # Part E: Direct Semantics Punning Isolation
    pe = m["part_e"]
    assert pe["consistent"] is True
    assert pe["unit_inherits_class_manual"] is False
    assert pe["sameAs_equates_classes_under_direct_semantics"] is False
    assert pe["sameAs_propagates_individual_property"] is True
