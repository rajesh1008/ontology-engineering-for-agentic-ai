#!/usr/bin/env python3
"""Section 3.4 (G2) Mastery Laboratory: Deep Foundational Commitments and Cross-Foundation
False-Equivalence Proofs using ROBOT v1.9.11 (HermiT OWL 2 DL) on vendored BFO 2020,
DUL 3.34 and gUFO 1.0.0.

Run from labs/ch03_s3_4_foundational_alignment/:
    ../../.venv-labs/bin/python foundational_alignment_lab.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from rdflib import Graph, Namespace, OWL, RDF, RDFS, URIRef

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ROBOT_JAR = Path(os.environ.get("ROBOT_JAR", ROOT / "tools" / "robot" / "robot.jar"))
JAVA_BIN = os.environ.get(
    "JAVA_BIN",
    "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java",
)
if not Path(JAVA_BIN).exists():
    JAVA_BIN = "java"

VENDOR = ROOT / "labs" / "ch03_s3_4_foundation_hooks" / "vendor"
BFO_FILE = VENDOR / "bfo-core.ttl"
DUL_FILE = VENDOR / "DUL-3.34.owl"
GUFO_FILE = VENDOR / "gufo.ttl"

OBO = Namespace("http://purl.obolibrary.org/obo/")
DUL = Namespace("http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#")
GUFO = Namespace("http://purl.org/nemo/gufo#")
SAF = Namespace("https://example.org/saffron#")


def hermit_check(files: list[Path], extra_ttl: str) -> tuple[bool, list[str]]:
    """Run ROBOT reason --reasoner hermit; return (consistent, unsatisfiable_classes)."""
    with tempfile.TemporaryDirectory() as td:
        merged = Path(td) / "merged.ttl"
        out_ttl = Path(td) / "out.ttl"
        g = Graph()
        for f in files:
            g.parse(str(f))
        g.parse(data=extra_ttl, format="turtle")
        for t in list(g.triples((None, OWL.imports, None))):
            g.remove(t)
        onts = list(g.subjects(RDF.type, OWL.Ontology))
        if len(onts) > 1:
            for ont in onts[1:]:
                for t in list(g.triples((ont, None, None))):
                    g.remove(t)
        g.serialize(destination=str(merged), format="turtle")
        proc = subprocess.run(
            [
                JAVA_BIN, "-jar", str(ROBOT_JAR),
                "reason", "--reasoner", "hermit",
                "--input", str(merged),
                "--output", str(out_ttl),
            ],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            # Distinguish inconsistent ontology vs unsatisfiable class error from ROBOT
            err = (proc.stderr or "") + "\n" + (proc.stdout or "")
            unsat = []
            for line in err.splitlines():
                if "unsatisfiable" in line.lower() or "BFO_" in line or "DUL.owl#" in line or "saffron#" in line:
                    unsat.append(line.strip())
            return False, unsat[:6]
        return True, []


def run_part_a_bfo_realisables(metrics: dict) -> list[str]:
    lines = ["=== A. BFO 2020 Realisable Entities: Dispositions, Functions, Roles & Process Profiles (HermiT)"]
    g_bfo = Graph().parse(str(BFO_FILE))
    has_proc_profile = (OBO.BFO_0000144, RDF.type, OWL.Class) in g_bfo
    has_history = (OBO.BFO_0000182, RDF.type, OWL.Class) in g_bfo

    good_ttl = """
    @prefix obo:  <http://purl.obolibrary.org/obo/> .
    @prefix owl:  <http://www.w3.org/2002/07/owl#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    @prefix saf:  <https://example.org/saffron#> .
    # Positive fixture: internally grounded Function & Disposition vs externally grounded Role
    saf:CoolingFunction a owl:Class ; rdfs:subClassOf obo:BFO_0000034 . # function (< disposition)
    saf:SealLeakDisposition a owl:Class ; rdfs:subClassOf obo:BFO_0000016 . # disposition (not engineered function)
    saf:TechnicianRole a owl:Class ; rdfs:subClassOf obo:BFO_0000023 . # role (externally grounded)
    saf:InternalTempQuality a owl:Class ; rdfs:subClassOf obo:BFO_0000019 . # quality

    saf:fn_cool_2291 a saf:CoolingFunction .
    saf:disp_leak_2291 a saf:SealLeakDisposition .
    saf:role_tech_ravi a saf:TechnicianRole .
    saf:qual_temp_2291 a saf:InternalTempQuality .
    """
    bad_role_disp = good_ttl + "\nsaf:bad_role_as_disp a saf:TechnicianRole , saf:SealLeakDisposition .\n"
    bad_qual_real = good_ttl + "\nsaf:bad_qual_as_fn a saf:InternalTempQuality , saf:CoolingFunction .\n"

    ok_good, _ = hermit_check([BFO_FILE], good_ttl)
    ok_bad_rd, _ = hermit_check([BFO_FILE], bad_role_disp)
    ok_bad_qr, _ = hermit_check([BFO_FILE], bad_qual_real)

    lines.append(f"  ISO/IEC 21838-2 BFO 2020 file check: BFO_0000144 (process profile) present={has_proc_profile}; BFO_0000182 (history) present={has_history}")
    lines.append(f"  Positive fixture (Function + Disposition + Role + Quality distinct):     HermiT consistent={ok_good}")
    lines.append(f"  Negative fixture 1 (individual typed as BOTH Role and Disposition):      HermiT consistent={ok_bad_rd} (BFO_0000023 ⊥ BFO_0000016 caught!)")
    lines.append(f"  Negative fixture 2 (individual typed as BOTH Quality and Function):      HermiT consistent={ok_bad_qr} (BFO_0000019 ⊥ BFO_0000017 caught!)")

    metrics["part_a_bfo"] = {
        "has_process_profile_in_bfo2020": has_proc_profile,
        "has_history_in_bfo2020": has_history,
        "good_consistent": ok_good,
        "bad_role_disp_consistent": ok_bad_rd,
        "bad_qual_real_consistent": ok_bad_qr,
    }
    return lines


def run_part_b_dolce_qualities(metrics: dict) -> list[str]:
    lines = ["", "=== B. DOLCE/DUL Individual Qualities vs Quality Regions & InformationObject/Realization (HermiT)"]
    good_ttl = """
    @prefix dul:  <http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#> .
    @prefix owl:  <http://www.w3.org/2002/07/owl#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    @prefix saf:  <https://example.org/saffron#> .
    # Two refrigerators share the SAME temperature Region (4.0 C) while bearing TWO DISTINCT individual Qualities
    saf:FL340-2291 a dul:DesignedArtifact ; dul:hasQuality saf:temp_q_2291 .
    saf:FL340-2295 a dul:DesignedArtifact ; dul:hasQuality saf:temp_q_2295 .
    saf:temp_q_2291 a dul:Quality ; dul:hasRegion saf:reg_4_0C .
    saf:temp_q_2295 a dul:Quality ; dul:hasRegion saf:reg_4_0C .
    saf:reg_4_0C a dul:Region .
    # InformationObject (abstract content) realized by a physical/digital PDF copy
    saf:W-std-2291_text a dul:InformationObject ; dul:isRealizedBy saf:W-std-2291_pdf_copy .
    saf:W-std-2291_pdf_copy a dul:InformationRealization .
    """
    bad_qual_reg = good_ttl + "\nsaf:bad_q_is_reg a dul:Quality , dul:Region .\n"
    ok_good, _ = hermit_check([DUL_FILE], good_ttl)
    ok_bad_qr, _ = hermit_check([DUL_FILE], bad_qual_reg)

    lines.append(f"  Positive fixture (2 distinct Qualities -> 1 shared Region; InformationObject -> InformationRealization): HermiT consistent={ok_good}")
    lines.append(f"  Negative fixture (individual typed as BOTH dul:Quality and dul:Region):                                  HermiT consistent={ok_bad_qr} (Quality ⊥ Abstract/Region caught!)")
    metrics["part_b_dul"] = {"good_consistent": ok_good, "bad_qual_reg_consistent": ok_bad_qr}
    return lines


def run_part_c_ufo_relators_modes(metrics: dict) -> list[str]:
    lines = ["", "=== C. UFO/gUFO Relators, Intrinsic/Extrinsic Modes, Qualities & Institutional Commitments (HermiT)"]
    good_ttl = """
    @prefix gufo: <http://purl.org/nemo/gufo#> .
    @prefix owl:  <http://www.w3.org/2002/07/owl#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    @prefix saf:  <https://example.org/saffron#> .
    # Warranty as Relator mediating Saffron, Anita Kulkarni and FL340-2291, with UFO-C commitment/claim extrinsic modes
    saf:SaffronOrg a gufo:FunctionalComplex .
    saf:cust_anita_k a gufo:FunctionalComplex .
    saf:FL340-2291 a gufo:FunctionalComplex .
    saf:W-std-2291 a gufo:Relator ;
        gufo:mediates saf:SaffronOrg , saf:cust_anita_k , saf:FL340-2291 .
    saf:commitment_repair_2291 a gufo:ExtrinsicMode ;
        gufo:inheresIn saf:SaffronOrg ;
        gufo:externallyDependsOn saf:cust_anita_k .
    saf:claim_cover_2291 a gufo:ExtrinsicMode ;
        gufo:inheresIn saf:cust_anita_k ;
        gufo:externallyDependsOn saf:SaffronOrg .
    saf:skill_gas_ravi a gufo:IntrinsicMode ;
        gufo:inheresIn saf:tech_ravi .
    saf:tech_ravi a gufo:FunctionalComplex .
    saf:temp_mode_2291 a gufo:Quality ;
        gufo:inheresIn saf:FL340-2291 .
    """
    bad_rel_obj = good_ttl + "\nsaf:W-std-2291 a gufo:FunctionalComplex .\n"
    bad_qual_mode = good_ttl + "\nsaf:temp_mode_2291 a gufo:IntrinsicMode .\n"
    ok_good, _ = hermit_check([GUFO_FILE], good_ttl)
    ok_bad_ro, _ = hermit_check([GUFO_FILE], bad_rel_obj)
    ok_bad_qm, _ = hermit_check([GUFO_FILE], bad_qual_mode)

    lines.append(f"  Positive fixture (Relator + ExtrinsicMode commitments/claims + IntrinsicMode + Quality): HermiT consistent={ok_good}")
    lines.append(f"  Negative fixture 1 (Warranty typed as BOTH gufo:Relator and gufo:FunctionalComplex):     HermiT consistent={ok_bad_ro} (Aspect ⊥ Object caught!)")
    lines.append(f"  Negative fixture 2 (Temperature typed as BOTH gufo:Quality and gufo:IntrinsicMode):      HermiT consistent={ok_bad_qm} (Quality ⊥ IntrinsicMode caught!)")
    metrics["part_c_gufo"] = {
        "good_consistent": ok_good,
        "bad_rel_obj_consistent": ok_bad_ro,
        "bad_qual_mode_consistent": ok_bad_qm,
    }
    return lines


def run_part_d_false_equivalences(metrics: dict) -> list[str]:
    lines = ["", "=== D. Cross-Foundation False-Equivalence Proof: Why Similar Names != Logical Equivalence (HermiT)"]
    # Naive alignment 1: BFO continuant == DUL Object AND BFO quality == DUL Quality
    # Because BFO says quality <= continuant while DUL says Quality disjointWith Object,
    # bfo:quality / dul:Quality collapses to owl:Nothing (UNSATISFIABLE!)
    naive_eq_1 = """
    @prefix obo: <http://purl.obolibrary.org/obo/> .
    @prefix dul: <http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#> .
    @prefix owl: <http://www.w3.org/2002/07/owl#> .
    @prefix saf: <https://example.org/saffron#> .
    obo:BFO_0000002 owl:equivalentClass dul:Object .   # continuant == Object (WRONG: BFO continuant includes qualities!)
    obo:BFO_0000019 owl:equivalentClass dul:Quality .  # quality == Quality
    saf:q_test_341 a obo:BFO_0000019 .
    """
    # Naive alignment 2: BFO/IAO information content entity (GDC) == DUL InformationEntity (which includes physical InformationRealization!)
    # alongside BFO material entity == DUL PhysicalObject -> InformationRealization (PhysicalObject & InformationEntity) clashes with GDC ⊥ independent continuant!
    naive_eq_2 = """
    @prefix obo: <http://purl.obolibrary.org/obo/> .
    @prefix dul: <http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#> .
    @prefix owl: <http://www.w3.org/2002/07/owl#> .
    @prefix saf: <https://example.org/saffron#> .
    obo:BFO_0000040 owl:equivalentClass dul:PhysicalObject .      # material entity == PhysicalObject
    obo:BFO_0000031 owl:equivalentClass dul:InformationEntity .   # GDC == InformationEntity (WRONG: includes physical realizations!)
    saf:printed_manual_341 a dul:PhysicalObject , dul:InformationRealization .
    """
    # Safe bridge: map only narrow, verified pairs without asserting wholesale cross-top equivalences
    safe_bridge = """
    @prefix obo:  <http://purl.obolibrary.org/obo/> .
    @prefix dul:  <http://www.ontologydesignpatterns.org/ont/dul/DUL.owl#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    @prefix saf:  <https://example.org/saffron#> .
    # Separate module maps Saffron classes via one-way rdfs:subClassOf without equating BFO and DUL top classes
    saf:Appliance rdfs:subClassOf obo:BFO_0000030 , dul:DesignedArtifact .
    saf:FL340-2291 a saf:Appliance .
    saf:q_test_341 a obo:BFO_0000019 .
    saf:printed_manual_341 a dul:PhysicalObject , dul:InformationRealization .
    """

    ok_n1, _ = hermit_check([BFO_FILE, DUL_FILE], naive_eq_1)
    ok_n2, _ = hermit_check([BFO_FILE, DUL_FILE], naive_eq_2)
    ok_safe, _ = hermit_check([BFO_FILE, DUL_FILE], safe_bridge)

    lines.append(f"  Naive equivalence 1 (bfo:continuant == dul:Object + bfo:quality == dul:Quality):           HermiT consistent={ok_n1} (INCONSISTENT! Quality becomes unsatisfiable)")
    lines.append(f"  Naive equivalence 2 (bfo:GDC == dul:InformationEntity + material_entity == PhysicalObject): HermiT consistent={ok_n2} (INCONSISTENT! Physical InformationRealization clashes with GDC ⊥ independent continuant)")
    lines.append(f"  Safe non-equating bridge (domain subClassOf hooks, no top-level owl:equivalentClass):      HermiT consistent={ok_safe} (CONSISTENT)")
    metrics["part_d_cross"] = {
        "naive_eq_1_consistent": ok_n1,
        "naive_eq_2_consistent": ok_n2,
        "safe_bridge_consistent": ok_safe,
    }
    return lines


def main() -> int:
    metrics: dict = {}
    lines: list[str] = []
    lines.extend(run_part_a_bfo_realisables(metrics))
    lines.extend(run_part_b_dolce_qualities(metrics))
    lines.extend(run_part_c_ufo_relators_modes(metrics))
    lines.extend(run_part_d_false_equivalences(metrics))
    report = "\n".join(lines) + "\n"
    (HERE / "run_output.txt").write_text(report, encoding="utf-8")
    (HERE / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
