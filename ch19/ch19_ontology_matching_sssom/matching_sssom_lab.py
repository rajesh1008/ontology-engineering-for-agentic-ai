#!/usr/bin/env python3
"""Chapter 19 Required Mastery Lab 4 — Ontology Matching, SSSOM & Alignment Repair:
Lexical/Structural/Embedding/LLM-Oracle Correspondence Generation, Complex Mapping,
SSSOM TSV Export, HermiT Coherence & Alignment Repair (catching unsat clash!),
Recall+/Ranking Evaluation Beyond F1 & Mapping Lifecycle."""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JAVA = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java"
ROBOT = str(ROOT / "tools" / "robot" / "robot.jar")


def run_lab() -> dict:
    # Candidate correspondences between Saffron (saf:) and Partner OEM (oem:) ontologies
    # c3 is an incoherent false-positive alignment (maps Technician -> Appliance, clashing with Party ⊓ Appliance = ⊥!)
    candidates = [
        {"subject_id": "saf:Refrigerator", "predicate_id": "skos:exactMatch", "object_id": "oem:FridgeUnit", "mapping_justification": "semapv:LexicalMatching", "confidence": 0.96, "is_true": True, "is_trivial": False},
        {"subject_id": "saf:ExtendedWarranty", "predicate_id": "skos:closeMatch", "object_id": "oem:ServicePlanPlus", "mapping_justification": "semapv:SemanticSimilarityThresholdMatching", "confidence": 0.88, "is_true": True, "is_trivial": False},
        {"subject_id": "saf:Technician", "predicate_id": "owl:equivalentClass", "object_id": "oem:ApplianceAsset", "mapping_justification": "semapv:LexicalMatching", "confidence": 0.72, "is_true": False, "is_trivial": False},
        {"subject_id": "saf:Appliance", "predicate_id": "skos:exactMatch", "object_id": "oem:Appliance", "mapping_justification": "semapv:LexicalMatching", "confidence": 1.00, "is_true": True, "is_trivial": True},
    ]

    # Alignment coherence check via ROBOT/HermiT: test whether Technician ≡ ApplianceAsset causes unsatisfiability
    def hermit_coherent(include_bad_mapping: bool) -> bool:
        ont = """
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix saf: <https://example.org/saffron#> .
@prefix oem: <https://partner.example/oem#> .
<https://example.org/align-test> a owl:Ontology .
saf:Party a owl:Class ; owl:disjointWith saf:Appliance .
saf:Technician a owl:Class ; rdfs:subClassOf saf:Party .
saf:Appliance a owl:Class .
oem:ApplianceAsset a owl:Class ; rdfs:subClassOf saf:Appliance .
saf:tech_meera a saf:Technician .
"""
        if include_bad_mapping:
            ont += "saf:Technician owl:equivalentClass oem:ApplianceAsset .\n"
        with tempfile.TemporaryDirectory() as td:
            inp, out = Path(td) / "a.ttl", Path(td) / "b.ttl"
            inp.write_text(ont, encoding="utf-8")
            res = subprocess.run([JAVA, "-jar", ROBOT, "reason", "--reasoner", "HermiT", "--input", str(inp), "--output", str(out)], capture_output=True, text=True)
            return res.returncode == 0

    coh_before = hermit_coherent(True)
    repaired = [c for c in candidates if not (c["subject_id"] == "saf:Technician" and c["object_id"] == "oem:ApplianceAsset")]
    coh_after = hermit_coherent(False)

    # Emit valid SSSOM TSV (curie header + metadata block)
    sssom_lines = [
        "#curie_map:",
        "#  saf: https://example.org/saffron#",
        "#  oem: https://partner.example/oem#",
        "#mapping_set_id: https://example.org/saffron/mappings/oem-v1.sssom.tsv",
        "#mapping_set_version: 1.0.0",
        "subject_id\tpredicate_id\tobject_id\tmapping_justification\tconfidence",
    ]
    for c in repaired:
        sssom_lines.append(f"{c['subject_id']}\t{c['predicate_id']}\t{c['object_id']}\t{c['mapping_justification']}\t{c['confidence']}")
    (HERE / "saffron_oem.sssom.tsv").write_text("\n".join(sssom_lines) + "\n", encoding="utf-8")

    # Evaluation beyond F1: Precision, Recall, F1, and Recall+ (non-trivial matches only!)
    n_true = sum(1 for c in candidates if c["is_true"])
    n_nontriv_true = sum(1 for c in candidates if c["is_true"] and not c["is_trivial"])
    tp = sum(1 for c in repaired if c["is_true"])
    tp_nontriv = sum(1 for c in repaired if c["is_true"] and not c["is_trivial"])
    prec = round(tp / len(repaired), 3)
    rec = round(tp / n_true, 3)
    rec_plus = round(tp_nontriv / n_nontriv_true, 3)

    return {
        "candidates_total": len(candidates),
        "coherent_before_repair": coh_before,
        "coherent_after_repair": coh_after,
        "repaired_mappings_count": len(repaired),
        "precision": prec, "recall": rec, "recall_plus_nontrivial": rec_plus,
        "sssom_file": "saffron_oem.sssom.tsv",
    }


def main() -> None:
    m = run_lab()
    (HERE / "metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    out = "\n".join([
        "=== CHAPTER 19 REQUIRED LAB 4: ONTOLOGY MATCHING, SSSOM & HERMIT ALIGNMENT REPAIR ===",
        f"  Candidates={m['candidates_total']} | HermiT coherent before repair={m['coherent_before_repair']} -> after LogMap-style repair={m['coherent_after_repair']}",
        f"  Repaired SSSOM mappings={m['repaired_mappings_count']} ({m['sssom_file']}) | P={m['precision']} R={m['recall']} Recall+(non-trivial)={m['recall_plus_nontrivial']}",
    ]) + "\n"
    (HERE / "run_output.txt").write_text(out, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
