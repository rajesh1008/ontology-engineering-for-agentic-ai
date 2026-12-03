#!/usr/bin/env python3
"""Section 5.2 Laboratory (Required Mastery Lab 2) — OWL 2 Modelling Workshop,
Keys vs SHACL Uniqueness, Restrictions, Simple-Role Safety and ROBOT Explain Justifications.

Executes four deterministic parts:
  Part A: Property characteristics, property chains (concerns ∘ ofModel ⊑ concernsModel) and
          OWL 2 DL global non-simple-role restriction violation caught by HermiT.
  Part B: owl:hasKey identity merging vs SHACL-SPARQL cross-node uniqueness validation.
  Part C: someValuesFrom vs vacuous allValuesFrom trap, closure pattern (some + only),
          hasValue, and owl:oneOf enumeration with vs without owl:AllDifferent.
  Part D: Live ROBOT v1.9.11 `explain` (HermiT) for entailment, unsatisfiability (MUPS) and
          inconsistency justifications, followed by minimal surgical repair verification.

Lab-only 520-block identifiers (registered in README.md and U49):
  ticket_521, unit_521_dup, visit_521_empty, visit_522_gas, status_521_unknown,
  model_FL340, bad_assign_521.
"""
from __future__ import annotations

import hashlib
import json
import re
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


WORKSHOP_BASE_TTL = """@prefix saf:  <https://example.org/saffron#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .

<https://example.org/saffron-ch05-workshop> a owl:Ontology ;
    owl:versionIRI <https://example.org/saffron-ch05-workshop/0.5.2> ;
    owl:versionInfo "0.5.2" .

saf:Party a owl:Class .
saf:Technician a owl:Class ; rdfs:subClassOf saf:Party .
saf:GasCertifiedTech a owl:Class ; rdfs:subClassOf saf:Technician .
saf:Appliance a owl:Class ; owl:hasKey ( saf:serialNumber ) .
saf:Fridge a owl:Class ; rdfs:subClassOf saf:Appliance .
saf:ProductModel a owl:Class .
saf:ServiceTicket a owl:Class .
saf:ServiceVisit a owl:Class .
saf:TicketStatus a owl:Class ;
    owl:equivalentClass [ a owl:Class ; owl:oneOf ( saf:StatusOpen saf:StatusWaiting saf:StatusClosed ) ] .

saf:Party owl:disjointWith saf:Appliance .

# Object & datatype properties
saf:concerns a owl:ObjectProperty ; rdfs:domain saf:ServiceTicket ; rdfs:range saf:Appliance .
saf:ofModel a owl:ObjectProperty ; rdfs:domain saf:Appliance ; rdfs:range saf:ProductModel .
saf:concernsModel a owl:ObjectProperty ;
    owl:propertyChainAxiom ( saf:concerns saf:ofModel ) .
saf:assignedTo a owl:ObjectProperty ; rdfs:domain saf:ServiceVisit ; rdfs:range saf:Technician .
saf:hasStatus a owl:ObjectProperty ; rdfs:domain saf:ServiceTicket ; rdfs:range saf:TicketStatus .
saf:supervises a owl:ObjectProperty , owl:AsymmetricProperty , owl:IrreflexiveProperty .
saf:serialNumber a owl:DatatypeProperty ; rdfs:domain saf:Appliance ; rdfs:range xsd:string .

# Closure pattern vs vacuous universal
saf:OnlyGasTechVisit a owl:Class ;
    owl:equivalentClass [
        a owl:Class ;
        owl:intersectionOf (
            saf:ServiceVisit
            [ a owl:Restriction ; owl:onProperty saf:assignedTo ; owl:allValuesFrom saf:GasCertifiedTech ]
        )
    ] .

saf:ClosedGasTechVisit a owl:Class ;
    owl:equivalentClass [
        a owl:Class ;
        owl:intersectionOf (
            saf:ServiceVisit
            [ a owl:Restriction ; owl:onProperty saf:assignedTo ; owl:someValuesFrom saf:GasCertifiedTech ]
            [ a owl:Restriction ; owl:onProperty saf:assignedTo ; owl:allValuesFrom saf:GasCertifiedTech ]
        )
    ] .

saf:OpenTicket a owl:Class ;
    owl:equivalentClass [
        a owl:Class ;
        owl:intersectionOf (
            saf:ServiceTicket
            [ a owl:Restriction ; owl:onProperty saf:hasStatus ; owl:hasValue saf:StatusOpen ]
        )
    ] .

# Distinct status individuals
[ a owl:AllDifferent ; owl:distinctMembers ( saf:StatusOpen saf:StatusWaiting saf:StatusClosed ) ] .
saf:StatusOpen a owl:NamedIndividual .
saf:StatusWaiting a owl:NamedIndividual .
saf:StatusClosed a owl:NamedIndividual .

# Canonical Saffron ABox
saf:model_FL340 a owl:NamedIndividual , saf:ProductModel .
saf:unit_FL340_2291 a owl:NamedIndividual , saf:Fridge ;
    saf:serialNumber "FL340-2291" ;
    saf:ofModel saf:model_FL340 .

saf:ticket_521 a owl:NamedIndividual , saf:ServiceTicket ;
    saf:concerns saf:unit_FL340_2291 ;
    saf:hasStatus saf:StatusOpen .

saf:tech_ravi a owl:NamedIndividual , saf:GasCertifiedTech .
saf:visit_522_gas a owl:NamedIndividual , saf:ServiceVisit ;
    saf:assignedTo saf:tech_ravi .
"""

SHACL_UNIQUE_SERIAL_TTL = """@prefix saf: <https://example.org/saffron#> .
@prefix sh:  <http://www.w3.org/ns/shacl#> .

saf:UniqueSerialShape a sh:NodeShape ;
    sh:targetClass saf:Appliance ;
    sh:sparql [
        sh:message "Duplicate appliance serialNumber detected across two distinct IRIs." ;
        sh:prefixes [ sh:declare [ sh:prefix "saf" ; sh:namespace "https://example.org/saffron#" ] ] ;
        sh:select '''
            SELECT $this ?other ?sn
            WHERE {
                $this saf:serialNumber ?sn .
                ?other a saf:Appliance ; saf:serialNumber ?sn .
                FILTER (?other != $this)
            }
        ''' ;
    ] .
"""


def run_part_a(tdir: Path) -> Tuple[List[str], Dict]:
    base = tdir / "base.ttl"
    base.write_text(WORKSHOP_BASE_TTL, encoding="utf-8")
    base_out = tdir / "base_out.ttl"
    p = run_robot([
        "reason", "--reasoner", "HermiT", "--input", str(base),
        "--axiom-generators", "SubClass ClassAssertion PropertyAssertion",
        "--include-indirect", "true", "--output", str(base_out),
    ])
    assert p.returncode == 0, f"{p.stdout}\n{p.stderr}"
    g = Graph().parse(base_out, format="turtle")
    chain_derived = (SAF.ticket_521, SAF.concernsModel, SAF.model_FL340) in g
    open_derived = (SAF.ticket_521, RDF.type, SAF.OpenTicket) in g

    # Violate OWL 2 DL global non-simple-role restriction: make chained concernsModel Functional!
    nonsimple = tdir / "nonsimple.ttl"
    nonsimple.write_text(
        WORKSHOP_BASE_TTL + "\nsaf:concernsModel a owl:FunctionalProperty .\n",
        encoding="utf-8",
    )
    p_ns = run_robot(["reason", "--reasoner", "HermiT", "--input", str(nonsimple), "--output", str(tdir / "ns_out.ttl")])
    ns_rejected = p_ns.returncode != 0
    ns_msg = next((ln.strip() for ln in (p_ns.stdout + "\n" + p_ns.stderr).splitlines() if "non-simple" in ln.lower() or "simple" in ln.lower() or "error" in ln.lower() or "exception" in ln.lower()), "rejected")

    lines = [
        "=== PART A: PROPERTY CHAINS, HASVALUE & NON-SIMPLE-ROLE SAFETY (HERMIT) ===",
        f"  Property chain (concerns ∘ ofModel ⊑ concernsModel) entails ticket_521 -> model_FL340: {chain_derived}",
        f"  hasValue (hasStatus value StatusOpen) entails ticket_521 a OpenTicket:                 {open_derived}",
        f"  Making chained property concernsModel Functional (non-simple violation):               HermiT rc={p_ns.returncode} (rejected={ns_rejected})",
    ]
    return lines, {
        "chain_derived": chain_derived,
        "open_derived": open_derived,
        "nonsimple_rejected": ns_rejected,
        "nonsimple_msg": ns_msg,
    }


def run_part_b(tdir: Path) -> Tuple[List[str], Dict]:
    dup_ttl = WORKSHOP_BASE_TTL + """
saf:unit_521_dup a owl:NamedIndividual , saf:Appliance ;
    saf:serialNumber "FL340-2291" .
"""
    dup_f = tdir / "key_dup.ttl"
    dup_f.write_text(dup_ttl, encoding="utf-8")
    dup_out = tdir / "key_dup_out.ttl"
    p_key = run_robot([
        "reason", "--reasoner", "HermiT", "--input", str(dup_f),
        "--axiom-generators", "ClassAssertion", "--include-indirect", "true",
        "--output", str(dup_out),
    ])
    assert p_key.returncode == 0, p_key.stderr
    g_key = Graph().parse(dup_out, format="turtle")
    merged_to_fridge = (SAF.unit_521_dup, RDF.type, SAF.Fridge) in g_key

    # Adding owl:differentFrom turns key identity merge into inconsistency!
    dup_diff = tdir / "key_dup_diff.ttl"
    dup_diff.write_text(dup_ttl + "\nsaf:unit_FL340_2291 owl:differentFrom saf:unit_521_dup .\n", encoding="utf-8")
    p_diff = run_robot(["reason", "--reasoner", "HermiT", "--input", str(dup_diff), "--output", str(tdir / "key_diff_out.ttl")])

    # SHACL-SPARQL cross-node uniqueness check BEFORE identity expansion
    g_data = Graph().parse(data=dup_ttl, format="turtle")
    g_shacl = Graph().parse(data=SHACL_UNIQUE_SERIAL_TTL, format="turtle")
    conforms, _, _ = shacl_validate(g_data, shacl_graph=g_shacl, inference="rdfs")

    lines = [
        "",
        "=== PART B: OWL:HASKEY IDENTITY MERGING vs SHACL-SPARQL UNIQUENESS ===",
        f"  Duplicate serial FL340-2291 (no differentFrom): HermiT merges unit_521_dup -> Fridge = {merged_to_fridge}",
        f"  Duplicate serial + owl:differentFrom:           HermiT rc={p_diff.returncode} (inconsistent={p_diff.returncode != 0})",
        f"  SHACL-SPARQL cross-node uniqueness shape:       conforms={conforms} (catches duplicate before merge!)",
    ]
    return lines, {
        "key_merged_to_fridge": merged_to_fridge,
        "key_with_diff_inconsistent": p_diff.returncode != 0,
        "shacl_unique_conforms": bool(conforms),
    }


def run_part_c(tdir: Path) -> Tuple[List[str], Dict]:
    # Prove vacuous universal trap: visit_521_empty has ZERO assignedTo links (closed via max 0)
    vac_ttl = WORKSHOP_BASE_TTL + """
saf:EmptyVisit a owl:Class ;
    rdfs:subClassOf saf:ServiceVisit ,
        [ a owl:Restriction ; owl:onProperty saf:assignedTo ; owl:maxCardinality "0"^^xsd:nonNegativeInteger ] .
saf:visit_521_empty a owl:NamedIndividual , saf:EmptyVisit .
"""
    vac_f = tdir / "vacuous.ttl"
    vac_f.write_text(vac_ttl, encoding="utf-8")
    vac_out = tdir / "vacuous_out.ttl"
    p_vac = run_robot([
        "reason", "--reasoner", "HermiT", "--input", str(vac_f),
        "--axiom-generators", "SubClass ClassAssertion", "--include-indirect", "true",
        "--output", str(vac_out),
    ])
    assert p_vac.returncode == 0, p_vac.stderr
    g_vac = Graph().parse(vac_out, format="turtle")
    empty_is_only = (SAF.visit_521_empty, RDF.type, SAF.OnlyGasTechVisit) in g_vac
    empty_is_closed = (SAF.visit_521_empty, RDF.type, SAF.ClosedGasTechVisit) in g_vac

    # Enumeration owl:oneOf: 4th status without vs with owl:differentFrom
    enum_ok = tdir / "enum_ok.ttl"
    enum_ok.write_text(
        WORKSHOP_BASE_TTL + "\nsaf:status_521_unknown a owl:NamedIndividual , saf:TicketStatus .\n",
        encoding="utf-8",
    )
    p_eok = run_robot(["reason", "--reasoner", "HermiT", "--input", str(enum_ok), "--output", str(tdir / "eok.ttl")])
    enum_bad = tdir / "enum_bad.ttl"
    enum_bad.write_text(
        WORKSHOP_BASE_TTL
        + """
saf:status_521_unknown a owl:NamedIndividual , saf:TicketStatus .
[ a owl:AllDifferent ; owl:distinctMembers ( saf:StatusOpen saf:StatusWaiting saf:StatusClosed saf:status_521_unknown ) ] .
""",
        encoding="utf-8",
    )
    p_ebad = run_robot(["reason", "--reasoner", "HermiT", "--input", str(enum_bad), "--output", str(tdir / "ebad.ttl")])

    lines = [
        "",
        "=== PART C: VACUOUS UNIVERSAL TRAP, CLOSURE PATTERN & OWL:ONEOF ===",
        f"  EmptyVisit (0 assignees) satisfies ∀assignedTo.GasCertifiedTech (OnlyGasTechVisit): {empty_is_only} (VACUOUS TRAP!)",
        f"  EmptyVisit satisfies Closure (∃ ⊓ ∀, ClosedGasTechVisit):                           {empty_is_closed} (fixed!)",
        f"  4th TicketStatus (no AllDifferent): HermiT rc={p_eok.returncode} (consistent={p_eok.returncode == 0}; merges into one of 3)",
        f"  4th TicketStatus (+ AllDifferent):  HermiT rc={p_ebad.returncode} (inconsistent={p_ebad.returncode != 0})",
    ]
    return lines, {
        "empty_satisfies_only": empty_is_only,
        "empty_satisfies_closed": empty_is_closed,
        "enum_4th_no_diff_consistent": p_eok.returncode == 0,
        "enum_4th_with_diff_inconsistent": p_ebad.returncode != 0,
    }


def extract_justification_axioms(md_text: str) -> List[str]:
    """Extract clean deterministic Manchester axiom lines from ROBOT explain Markdown output."""
    axioms = []
    for ln in md_text.splitlines():
        s = ln.strip()
        if not s.startswith("- "):
            continue
        item = s[2:].strip()
        if item.startswith("saffron-ch05-workshop"):
            continue
        # Strip trailing [ontology-name] tag and convert [Term](iri) -> saf:Term
        item = re.sub(r"\s*\[[^\]]+\]$", "", item)
        item = re.sub(r"\[([^\]]+)\]\(https://example\.org/saffron#[^\)]+\)", r"saf:\1", item)
        axioms.append(item)
    return sorted(set(axioms))


def run_part_d(tdir: Path) -> Tuple[List[str], Dict]:
    # 1. Explain Unsatisfiability (MUPS) for an incoherent class
    incoh_ttl = WORKSHOP_BASE_TTL + """
saf:BadCombinedEntity a owl:Class ;
    owl:equivalentClass [ a owl:Class ; owl:intersectionOf ( saf:Technician saf:Appliance ) ] .
"""
    incoh_f = tdir / "incoh.ttl"
    incoh_f.write_text(incoh_ttl, encoding="utf-8")
    exp_unsat_md = tdir / "exp_unsat.md"
    p_eu = run_robot([
        "explain", "--reasoner", "HermiT", "--input", str(incoh_f),
        "--mode", "unsatisfiability", "--unsatisfiable", "all",
        "--max", "1", "--explanation", str(exp_unsat_md),
    ])
    assert p_eu.returncode == 0, f"{p_eu.stdout}\n{p_eu.stderr}"
    unsat_axioms = extract_justification_axioms(exp_unsat_md.read_text(encoding="utf-8"))

    # 2. Explain Inconsistency for ETL misclassification (tech_ravi typed as Fridge!)
    incons_ttl = WORKSHOP_BASE_TTL + "\nsaf:tech_ravi a saf:Fridge .\n"
    incons_f = tdir / "incons.ttl"
    incons_f.write_text(incons_ttl, encoding="utf-8")
    exp_inc_md = tdir / "exp_incons.md"
    p_ei = run_robot([
        "explain", "--reasoner", "HermiT", "--input", str(incons_f),
        "--mode", "inconsistency", "--max", "1", "--explanation", str(exp_inc_md),
    ])
    assert p_ei.returncode == 0, f"{p_ei.stdout}\n{p_ei.stderr}"
    incons_axioms = extract_justification_axioms(exp_inc_md.read_text(encoding="utf-8"))

    # 3. Surgical ABox repair (remove erroneous `saf:tech_ravi a saf:Fridge .`) and re-verify
    repaired_f = tdir / "repaired.ttl"
    repaired_f.write_text(WORKSHOP_BASE_TTL, encoding="utf-8")
    p_rep = run_robot(["reason", "--reasoner", "HermiT", "--input", str(repaired_f), "--output", str(tdir / "rep_out.ttl")])

    lines = [
        "",
        "=== PART D: ROBOT EXPLAIN MINIMAL JUSTIFICATIONS (MUPS) & SURGICAL REPAIR ===",
        f"  Unsatisfiability justification (BadCombinedEntity) — {len(unsat_axioms)} minimal axioms:",
    ]
    for ax in unsat_axioms:
        lines.append(f"    * {ax}")
    lines.append(f"  Inconsistency justification (ETL bug: tech_ravi a Fridge) — {len(incons_axioms)} minimal axioms:")
    for ax in incons_axioms:
        lines.append(f"    * {ax}")
    lines.append(f"  Post-repair HermiT verification (ABox typo retracted): consistent={p_rep.returncode == 0}")

    return lines, {
        "unsat_justification_axioms": unsat_axioms,
        "incons_justification_axioms": incons_axioms,
        "post_repair_consistent": p_rep.returncode == 0,
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="saffron_ch05_s2_") as td:
        tdir = Path(td)
        la, ma = run_part_a(tdir)
        lb, mb = run_part_b(tdir)
        lc, mc = run_part_c(tdir)
        ld, md = run_part_d(tdir)

    out_text = "\n".join(la + lb + lc + ld) + "\n"
    metrics = {"part_a": ma, "part_b": mb, "part_c": mc, "part_d": md}
    (LAB_DIR / "run_output.txt").write_text(out_text, encoding="utf-8")
    (LAB_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out_text, end="")
    print(f"run_output.txt SHA-256: {hashlib.sha256(out_text.encode('utf-8')).hexdigest()}")


if __name__ == "__main__":
    main()
