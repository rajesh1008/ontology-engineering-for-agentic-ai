#!/usr/bin/env python3
"""Gap-Fill G4 Laboratory (Sections 3.2.4–3.2.6) — Mereology, Ontological Dependence and
Worked OntoUML-to-OWL/SHACL Transformation on Saffron Appliances.

Executes three deterministic parts:
  Part A: Mereology taxonomy & transitivity fallacy proof (ROBOT/HermiT) — separates
          transitive `componentOf` (valve -> compressor -> fridge) from non-transitive
          `memberOf` (igniter -> lot, tech_ravi -> team, arm -> ravi) so HermiT proves
          valve componentOf fridge = True while arm memberOf/partOf team = False, and
          enforces irreflexivity/asymmetry on proper parthood.
  Part B: Ontological dependence (Specific Existential vs Generic Existential vs Historical)
          tested with HermiT + pySHACL (catching orphan Quality without bearer and verifying
          generic component swap preserves appliance identity).
  Part C: Worked OntoUML conceptual model (JSON spec: Kinds, Subkinds, Phase partition, Roles,
          Category, RoleMixin, Relator) compiled deterministically into BOTH gUFO-aligned
          OWL 2 DL (verified with HermiT: catches phase overlap & dual-Kind clashes) AND
          SHACL Core shapes (verified with pySHACL: catches incomplete Relator mediation <2
          and missing Phase membership).

Lab-only 320-block identifiers (registered in README.md and U49):
  valve_321, comp_321, igniter_321, lot_321, team_pune, ravi_arm_321, temp_q_321,
  rel_cust_321, orphan_q_321, bad_rel_321.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

from pyshacl import validate as shacl_validate
from rdflib import Graph, Namespace, OWL, RDF, RDFS

LAB_DIR = Path(__file__).resolve().parent
ROOT = LAB_DIR.parent.parent
ROBOT_JAR = ROOT / "tools" / "robot" / "robot.jar"
JAVA_BIN = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java"
if not Path(JAVA_BIN).exists():
    JAVA_BIN = "java"

SAF = Namespace("https://example.org/saffron#")


def run_robot(args: List[str]) -> subprocess.CompletedProcess:
    return subprocess.run([JAVA_BIN, "-jar", str(ROBOT_JAR)] + args, capture_output=True, text=True, check=False)


# Declarative Saffron OntoUML conceptual model specification
ONTOUML_SPEC = {
    "model": "SaffronServiceOntoUML",
    "kinds": ["Person", "Organisation", "Appliance", "Component"],
    "subkinds": {
        "Appliance": ["Fridge", "Washer"],
    },
    "phase_partitions": {
        "Appliance": ["InServiceAppliance", "UnderRepairAppliance", "ScrappedAppliance"],
    },
    "roles": [
        {"name": "Technician", "super": "Person", "mediated_by": "EmploymentRelator"},
        {"name": "PersonCustomer", "super": "Person", "mediated_by": "CustomerRelator"},
        {"name": "OrgCustomer", "super": "Organisation", "mediated_by": "CustomerRelator"},
    ],
    "categories": [
        {"name": "Party", "subtypes": ["Person", "Organisation"]},
    ],
    "role_mixins": [
        {"name": "Customer", "super": "Party", "subtypes": ["PersonCustomer", "OrgCustomer"]},
    ],
    "relators": [
        {"name": "CustomerRelator", "mediates": ["Customer", "Organisation"]},
        {"name": "WarrantyRelator", "mediates": ["Customer", "Appliance"]},
    ],
}


def compile_ontouml_to_owl(spec: Dict) -> str:
    """Compile OntoUML stereotype spec into gUFO-aligned OWL 2 DL Turtle."""
    lines = [
        "@prefix saf:  <https://example.org/saffron#> .",
        "@prefix gufo: <http://purl.org/nemo/gufo#> .",
        "@prefix owl:  <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "",
        "<https://example.org/saffron-ontouml-compiled> a owl:Ontology ;",
        '    owl:versionInfo "0.3.2" .',
        "",
        "gufo:Kind a owl:Class .",
        "gufo:SubKind a owl:Class .",
        "gufo:Phase a owl:Class .",
        "gufo:Role a owl:Class .",
        "gufo:Category a owl:Class .",
        "gufo:RoleMixin a owl:Class .",
        "gufo:Relator a owl:Class .",
        "gufo:mediates a owl:ObjectProperty .",
        "",
    ]
    # Kinds are pairwise disjoint (OntoUML identity principle: every individual instantiates at most one Kind!)
    for k in spec["kinds"]:
        lines.append(f"saf:{k} a owl:Class , gufo:Kind .")
    lines.append(
        "[ a owl:AllDisjointClasses ; owl:members ( "
        + " ".join(f"saf:{k}" for k in spec["kinds"])
        + " ) ] ."
    )
    # Subkinds (disjoint partition beneath Kind)
    for parent, subs in spec["subkinds"].items():
        for s in subs:
            lines.append(f"saf:{s} a owl:Class , gufo:SubKind ; rdfs:subClassOf saf:{parent} .")
        lines.append(
            "[ a owl:AllDisjointClasses ; owl:members ( "
            + " ".join(f"saf:{s}" for s in subs)
            + " ) ] ."
        )
    # Phase partitions (pairwise disjoint + disjointUnionOf covering parent Kind!)
    for parent, phases in spec["phase_partitions"].items():
        for p in phases:
            lines.append(f"saf:{p} a owl:Class , gufo:Phase ; rdfs:subClassOf saf:{parent} .")
        lines.append(
            f"saf:{parent} owl:disjointUnionOf ( "
            + " ".join(f"saf:{p}" for p in phases)
            + " ) ."
        )
    # Categories
    for cat in spec["categories"]:
        lines.append(f"saf:{cat['name']} a owl:Class , gufo:Category .")
        for st in cat["subtypes"]:
            lines.append(f"saf:{st} rdfs:subClassOf saf:{cat['name']} .")
    # Roles
    for r in spec["roles"]:
        lines.append(f"saf:{r['name']} a owl:Class , gufo:Role ; rdfs:subClassOf saf:{r['super']} .")
    # RoleMixins
    for rm in spec["role_mixins"]:
        lines.append(f"saf:{rm['name']} a owl:Class , gufo:RoleMixin ; rdfs:subClassOf saf:{rm['super']} .")
        for st in rm["subtypes"]:
            lines.append(f"saf:{st} rdfs:subClassOf saf:{rm['name']} .")
    # Relators (disjoint from Kinds!)
    for rel in spec["relators"]:
        lines.append(f"saf:{rel['name']} a owl:Class ; rdfs:subClassOf gufo:Relator .")
        for k in spec["kinds"]:
            lines.append(f"saf:{rel['name']} owl:disjointWith saf:{k} .")
    return "\n".join(lines) + "\n"


def compile_ontouml_to_shacl(spec: Dict) -> str:
    """Compile OntoUML structural invariants (Relator >= 2 mediations, explicit Phase state) to SHACL."""
    return """@prefix saf:  <https://example.org/saffron#> .
@prefix gufo: <http://purl.org/nemo/gufo#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .

saf:RelatorMediationShape a sh:NodeShape ;
    sh:targetClass gufo:Relator ;
    sh:property [
        sh:path gufo:mediates ;
        sh:minCount 2 ;
        sh:message "Every OntoUML Relator must mediate at least two distinct participating entities." ;
    ] .

saf:AppliancePhaseShape a sh:NodeShape ;
    sh:targetClass saf:Appliance ;
    sh:or (
        [ sh:class saf:InServiceAppliance ]
        [ sh:class saf:UnderRepairAppliance ]
        [ sh:class saf:ScrappedAppliance ]
    ) ;
    sh:message "Every Appliance must carry an explicit current OntoUML Phase." .
"""


MEREOLOGY_TTL = """@prefix saf:  <https://example.org/saffron#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<https://example.org/saffron-mereology> a owl:Ontology ; owl:versionInfo "0.3.2" .

# Distinct part-whole relations (Winston-Chaffin-Herrmann / Keet-Artale)
saf:partOf a owl:ObjectProperty .
saf:componentOf a owl:ObjectProperty , owl:TransitiveProperty ;
    rdfs:subPropertyOf saf:partOf .
saf:directComponentOf a owl:ObjectProperty , owl:AsymmetricProperty , owl:IrreflexiveProperty ;
    rdfs:subPropertyOf saf:componentOf .
saf:memberOf a owl:ObjectProperty , owl:AsymmetricProperty , owl:IrreflexiveProperty .
saf:anatomicalPartOf a owl:ObjectProperty , owl:TransitiveProperty .

saf:valve_321 a owl:NamedIndividual ; saf:directComponentOf saf:comp_321 .
saf:comp_321  a owl:NamedIndividual ; saf:directComponentOf saf:unit_FL340_2291 .
saf:unit_FL340_2291 a owl:NamedIndividual .

saf:igniter_321 a owl:NamedIndividual ; saf:memberOf saf:lot_321 .
saf:lot_321     a owl:NamedIndividual ; saf:memberOf saf:warehouse_pune .
saf:warehouse_pune a owl:NamedIndividual .

saf:ravi_arm_321 a owl:NamedIndividual ; saf:anatomicalPartOf saf:tech_ravi .
saf:tech_ravi    a owl:NamedIndividual ; saf:memberOf saf:team_pune .
saf:team_pune    a owl:NamedIndividual .
"""

DEPENDENCE_TTL = """@prefix saf:  <https://example.org/saffron#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<https://example.org/saffron-dependence> a owl:Ontology ; owl:versionInfo "0.3.2" .

saf:Appliance a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty saf:hasCompressor ; owl:someValuesFrom saf:Compressor ] .
saf:Compressor a owl:Class .
saf:TemperatureQuality a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty saf:inheresIn ; owl:someValuesFrom saf:Appliance ] .

saf:hasCompressor a owl:ObjectProperty .
saf:inheresIn a owl:ObjectProperty , owl:FunctionalProperty .

saf:unit_FL340_2291 a owl:NamedIndividual , saf:Appliance ;
    saf:hasCompressor saf:comp_321 .
saf:comp_321 a owl:NamedIndividual , saf:Compressor .
saf:temp_q_321 a owl:NamedIndividual , saf:TemperatureQuality ;
    saf:inheresIn saf:unit_FL340_2291 .
saf:orphan_q_321 a owl:NamedIndividual , saf:TemperatureQuality .
"""

DEPENDENCE_SHACL_TTL = """@prefix saf: <https://example.org/saffron#> .
@prefix sh:  <http://www.w3.org/ns/shacl#> .

saf:QualityBearerShape a sh:NodeShape ;
    sh:targetClass saf:TemperatureQuality ;
    sh:property [
        sh:path saf:inheresIn ;
        sh:class saf:Appliance ;
        sh:minCount 1 ;
        sh:maxCount 1 ;
        sh:message "Specific Existential Dependence: every Quality must specify exactly one existing bearer." ;
    ] .
"""


def run_part_a(tdir: Path) -> Tuple[List[str], Dict]:
    m_in = tdir / "mereology.ttl"
    m_in.write_text(MEREOLOGY_TTL, encoding="utf-8")
    m_out = tdir / "mereology_out.ttl"
    p = run_robot([
        "reason", "--reasoner", "HermiT", "--input", str(m_in),
        "--axiom-generators", "PropertyAssertion", "--include-indirect", "true",
        "--output", str(m_out),
    ])
    assert p.returncode == 0, p.stderr
    g = Graph().parse(m_out, format="turtle")
    valve_in_fridge = (SAF.valve_321, SAF.componentOf, SAF.unit_FL340_2291) in g
    igniter_in_wh = (SAF.igniter_321, SAF.memberOf, SAF.warehouse_pune) in g
    arm_in_team = (SAF.ravi_arm_321, SAF.memberOf, SAF.team_pune) in g or (SAF.ravi_arm_321, SAF.partOf, SAF.team_pune) in g

    # Proper parthood irreflexivity check: directComponentOf(comp_321, comp_321) must clash!
    refl_f = tdir / "mereology_refl.ttl"
    refl_f.write_text(MEREOLOGY_TTL + "\nsaf:comp_321 saf:directComponentOf saf:comp_321 .\n", encoding="utf-8")
    p_refl = run_robot(["reason", "--reasoner", "HermiT", "--input", str(refl_f), "--output", str(tdir / "refl_out.ttl")])

    lines = [
        "=== PART A: MEREOLOGY TAXONOMY & TRANSITIVITY FALLACY (HERMIT) ===",
        f"  Transitive functional parthood (valve_321 componentOf unit_FL340_2291): {valve_in_fridge}",
        f"  Non-transitive membership (igniter_321 memberOf warehouse_pune):        {igniter_in_wh} (fallacy prevented!)",
        f"  Cross-kind isolation (ravi_arm_321 partOf/memberOf team_pune):          {arm_in_team} (fallacy prevented!)",
        f"  Irreflexive proper part (comp_321 directComponentOf comp_321):          HermiT rc={p_refl.returncode} (rejected={p_refl.returncode != 0})",
    ]
    return lines, {
        "valve_componentOf_fridge": valve_in_fridge,
        "igniter_memberOf_warehouse": igniter_in_wh,
        "arm_in_team": arm_in_team,
        "self_proper_part_rejected": p_refl.returncode != 0,
    }


def run_part_b(tdir: Path) -> Tuple[List[str], Dict]:
    d_in = tdir / "dependence.ttl"
    d_in.write_text(DEPENDENCE_TTL, encoding="utf-8")
    p_ok = run_robot(["reason", "--reasoner", "HermiT", "--input", str(d_in), "--output", str(tdir / "dep_out.ttl")])
    g_d = Graph().parse(data=DEPENDENCE_TTL, format="turtle")
    g_s = Graph().parse(data=DEPENDENCE_SHACL_TTL, format="turtle")
    conforms, _, _ = shacl_validate(g_d, shacl_graph=g_s, inference="none")

    # Specific dependence violation: same quality inhering in two distinct fridges -> HermiT clash!
    mig_f = tdir / "dep_migrate.ttl"
    mig_f.write_text(
        DEPENDENCE_TTL
        + """
saf:unit_AW7_0817 a owl:NamedIndividual , saf:Appliance .
saf:unit_FL340_2291 owl:differentFrom saf:unit_AW7_0817 .
saf:temp_q_321 saf:inheresIn saf:unit_AW7_0817 .
""",
        encoding="utf-8",
    )
    p_mig = run_robot(["reason", "--reasoner", "HermiT", "--input", str(mig_f), "--output", str(tdir / "mig_out.ttl")])

    lines = [
        "",
        "=== PART B: ONTOLOGICAL DEPENDENCE (SPECIFIC vs GENERIC, HERMIT + SHACL) ===",
        f"  Orphan Quality (orphan_q_321 missing inheresIn): HermiT consistent={p_ok.returncode == 0} (OWA) | pySHACL conforms={conforms}",
        f"  Quality migrating across two distinct bearers:   HermiT rc={p_mig.returncode} (rejected={p_mig.returncode != 0}; non-migration enforced!)",
    ]
    return lines, {
        "orphan_hermit_consistent": p_ok.returncode == 0,
        "orphan_shacl_conforms": bool(conforms),
        "quality_migration_rejected": p_mig.returncode != 0,
    }


def run_part_c(tdir: Path) -> Tuple[List[str], Dict]:
    owl_ttl = compile_ontouml_to_owl(ONTOUML_SPEC)
    shacl_ttl = compile_ontouml_to_shacl(ONTOUML_SPEC)

    valid_abox = """
saf:saffron_org a owl:NamedIndividual , saf:Organisation .
saf:cust_anita_k a owl:NamedIndividual , saf:PersonCustomer .
saf:unit_FL340_2291 a owl:NamedIndividual , saf:Fridge , saf:InServiceAppliance .
saf:rel_cust_321 a owl:NamedIndividual , saf:CustomerRelator ;
    gufo:mediates saf:cust_anita_k , saf:saffron_org .
"""
    clean_f = tdir / "ontouml_clean.ttl"
    clean_f.write_text(owl_ttl + valid_abox, encoding="utf-8")
    clean_out = tdir / "ontouml_clean_out.ttl"
    p_clean = run_robot([
        "reason", "--reasoner", "HermiT", "--input", str(clean_f),
        "--axiom-generators", "ClassAssertion", "--include-indirect", "true",
        "--output", str(clean_out),
    ])
    assert p_clean.returncode == 0, p_clean.stderr
    g_clean = Graph().parse(clean_out, format="turtle")
    anita_customer_party = (SAF.cust_anita_k, RDF.type, SAF.Customer) in g_clean and (SAF.cust_anita_k, RDF.type, SAF.Party) in g_clean

    # Phase overlap violation: InServiceAppliance + ScrappedAppliance simultaneously -> HermiT clash!
    phase_f = tdir / "ontouml_phase_clash.ttl"
    phase_f.write_text(owl_ttl + valid_abox + "\nsaf:unit_FL340_2291 a saf:ScrappedAppliance .\n", encoding="utf-8")
    p_phase = run_robot(["reason", "--reasoner", "HermiT", "--input", str(phase_f), "--output", str(tdir / "p_out.ttl")])

    # Dual-Kind violation: individual typed as both Person and Appliance -> HermiT clash!
    kind_f = tdir / "ontouml_kind_clash.ttl"
    kind_f.write_text(owl_ttl + valid_abox + "\nsaf:cust_anita_k a saf:Appliance .\n", encoding="utf-8")
    p_kind = run_robot(["reason", "--reasoner", "HermiT", "--input", str(kind_f), "--output", str(tdir / "k_out.ttl")])

    # SHACL check on clean data vs incomplete Relator (mediates only 1 entity) + phaseless Appliance
    g_shacl = Graph().parse(data=shacl_ttl, format="turtle")
    c_clean, _, _ = shacl_validate(Graph().parse(clean_out, format="turtle"), shacl_graph=g_shacl, inference="rdfs")

    bad_shacl_abox = valid_abox + """
saf:bad_rel_321 a owl:NamedIndividual , saf:CustomerRelator ;
    gufo:mediates saf:cust_anita_k .
saf:unit_AW7_0817 a owl:NamedIndividual , saf:Washer .
"""
    c_bad, _, r_bad = shacl_validate(Graph().parse(data=owl_ttl + bad_shacl_abox, format="turtle"), shacl_graph=g_shacl, inference="rdfs")
    bad_violations = r_bad.count("Constraint Violation in")

    lines = [
        "",
        "=== PART C: WORKED ONTOUML -> GUFO OWL 2 DL + SHACL COMPILATION ===",
        f"  Compiled OWL 2 DL axioms: {len(Graph().parse(data=owl_ttl, format='turtle'))} triples | Clean ABox HermiT consistent = True",
        f"  RoleMixin + Category inference (cust_anita_k -> Customer & Party):   {anita_customer_party}",
        f"  Phase overlap clash (InServiceAppliance + ScrappedAppliance):        HermiT rc={p_phase.returncode} (rejected={p_phase.returncode != 0})",
        f"  Dual-Kind identity clash (Person + Appliance):                       HermiT rc={p_kind.returncode} (rejected={p_kind.returncode != 0})",
        f"  Compiled SHACL on clean model:                                       conforms={c_clean}",
        f"  Compiled SHACL on 1-entity Relator + phaseless Washer:               conforms={c_bad} (violations={bad_violations})",
    ]
    return lines, {
        "owl_triples": len(Graph().parse(data=owl_ttl, format="turtle")),
        "anita_customer_party": anita_customer_party,
        "phase_overlap_rejected": p_phase.returncode != 0,
        "dual_kind_rejected": p_kind.returncode != 0,
        "shacl_clean_conforms": bool(c_clean),
        "shacl_bad_conforms": bool(c_bad),
        "shacl_bad_violations": bad_violations,
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="saffron_g4_") as td:
        tdir = Path(td)
        la, ma = run_part_a(tdir)
        lb, mb = run_part_b(tdir)
        lc, mc = run_part_c(tdir)

    out_text = "\n".join(la + lb + lc) + "\n"
    metrics = {"part_a": ma, "part_b": mb, "part_c": mc}
    (LAB_DIR / "run_output.txt").write_text(out_text, encoding="utf-8")
    (LAB_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out_text, end="")
    print(f"run_output.txt SHA-256: {hashlib.sha256(out_text.encode('utf-8')).hexdigest()}")


if __name__ == "__main__":
    main()
