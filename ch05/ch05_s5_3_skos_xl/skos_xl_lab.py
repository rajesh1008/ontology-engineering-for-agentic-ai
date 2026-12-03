#!/usr/bin/env python3
"""Section 5.3 Laboratory — SKOS, SKOS-XL Reified Labels, W3C Integrity Rules & Mapping Closure.

Executes four deterministic parts:
  Part A: Multilingual SKOS lookup (prefLabel, altLabel, hiddenLabel, notation) + intake guard
          rejecting model paraphrases (`notation_not_in_scheme` / `label_sent_as_notation`).
  Part B: W3C SKOS-XL (skosxl:Label, skosxl:literalForm, skosxl:labelRelation, label provenance)
          + normative S55–S57 dumb-down via SPARQL CONSTRUCT (explaining why datatype literalForm
          cannot use OWL 2 DL object property chains!).
  Part C: W3C SKOS integrity rules S13 (disjoint label properties), S14 (unique prefLabel per
          language via sh:uniqueLang) and S27 (related disjoint from broaderTransitive) enforced
          by pySHACL.
  Part D: ROBOT/HermiT mapping closure proof: transitive skos:exactMatch creates unreviewed 2-hop
          alignments whereas symmetric non-transitive skos:closeMatch does not.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

from pyshacl import validate as shacl_validate
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, SKOS, URIRef

LAB_DIR = Path(__file__).resolve().parent
ROOT = LAB_DIR.parent.parent
ROBOT_JAR = ROOT / "tools" / "robot" / "robot.jar"
JAVA_BIN = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java"
if not Path(JAVA_BIN).exists():
    JAVA_BIN = "java"

SAF = Namespace("https://example.org/saffron#")
SKOSXL = Namespace("http://www.w3.org/2008/05/skos-xl#")
SUPA = Namespace("https://supplier-a.example/codes#")
SUPB = Namespace("https://supplier-b.example/codes#")


def run_robot(args: List[str]) -> subprocess.CompletedProcess:
    return subprocess.run([JAVA_BIN, "-jar", str(ROBOT_JAR)] + args, capture_output=True, text=True, check=False)


SKOS_XL_TTL = """@prefix saf:    <https://example.org/saffron#> .
@prefix skos:   <http://www.w3.org/2004/02/skos/core#> .
@prefix skosxl: <http://www.w3.org/2008/05/skos-xl#> .
@prefix dct:    <http://purl.org/dc/terms/> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .

saf:FaultScheme a skos:ConceptScheme ;
    skos:prefLabel "Saffron Fault Codes"@en ;
    skos:hasTopConcept saf:CoolingFaults .

saf:CoolingFaults a skos:Concept ;
    skos:inScheme saf:FaultScheme ;
    skos:topConceptOf saf:FaultScheme ;
    skos:notation "C00" ;
    skos:prefLabel "Cooling faults"@en .

saf:F12 a skos:Concept ;
    skos:inScheme saf:FaultScheme ;
    skos:broader saf:CoolingFaults ;
    skos:notation "F12" ;
    skos:definition "Compartment temperature above set point for over 4 hours."@en ;
    skosxl:prefLabel saf:lbl_f12_en , saf:lbl_f12_hi ;
    skosxl:altLabel saf:lbl_f12_alt1 , saf:lbl_f12_abbr ;
    skosxl:hiddenLabel saf:lbl_f12_typo .

saf:lbl_f12_en a skosxl:Label ;
    skosxl:literalForm "Not cooling"@en ;
    dct:created "2026-01-15"^^xsd:date ;
    saf:approvedBy "ServiceSteward" .

saf:lbl_f12_hi a skosxl:Label ;
    skosxl:literalForm "कोई ठंडक नहीं"@hi ;
    dct:created "2026-02-01"^^xsd:date ;
    saf:approvedBy "LocalizationLead" .

saf:lbl_f12_alt1 a skosxl:Label ;
    skosxl:literalForm "fridge warm"@en .

saf:lbl_f12_abbr a skosxl:Label ;
    skosxl:literalForm "NC-F12"@en ;
    skosxl:labelRelation saf:lbl_f12_en ;
    saf:abbreviationOf saf:lbl_f12_en .

saf:lbl_f12_typo a skosxl:Label ;
    skosxl:literalForm "not coolng"@en .

saf:E04 a skos:Concept ;
    skos:inScheme saf:FaultScheme ;
    skos:notation "E04" ;
    skos:prefLabel "Drain blocked"@en ;
    skos:altLabel "water not draining"@en .
"""

DUMBDOWN_CONSTRUCT = """
PREFIX skos:   <http://www.w3.org/2004/02/skos/core#>
PREFIX skosxl: <http://www.w3.org/2008/05/skos-xl#>
CONSTRUCT {
    ?c skos:prefLabel ?lf1 .
    ?c skos:altLabel ?lf2 .
    ?c skos:hiddenLabel ?lf3 .
}
WHERE {
    { ?c skosxl:prefLabel/skosxl:literalForm ?lf1 . }
    UNION
    { ?c skosxl:altLabel/skosxl:literalForm ?lf2 . }
    UNION
    { ?c skosxl:hiddenLabel/skosxl:literalForm ?lf3 . }
}
"""

SKOS_INTEGRITY_SHACL = """@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix saf:  <https://example.org/saffron#> .

saf:SkosIntegrityShape a sh:NodeShape ;
    sh:targetClass skos:Concept ;
    # S14: at most one prefLabel per language tag
    sh:property [
        sh:path skos:prefLabel ;
        sh:datatype rdf:langString ;
        sh:uniqueLang true ;
        sh:message "SKOS S14 violation: duplicate skos:prefLabel for the same language tag." ;
    ] ;
    # S13: prefLabel, altLabel, hiddenLabel must be pairwise disjoint per concept
    sh:sparql [
        sh:message "SKOS S13 violation: identical literal used across prefLabel/altLabel/hiddenLabel." ;
        sh:prefixes [ sh:declare [ sh:prefix "skos" ; sh:namespace "http://www.w3.org/2004/02/skos/core#" ] ] ;
        sh:select '''
            SELECT $this ?lit
            WHERE {
                { $this skos:prefLabel ?lit ; skos:altLabel ?lit . }
                UNION
                { $this skos:prefLabel ?lit ; skos:hiddenLabel ?lit . }
                UNION
                { $this skos:altLabel ?lit ; skos:hiddenLabel ?lit . }
            }
        ''' ;
    ] ;
    # S27: skos:related is disjoint from skos:broader+ (broaderTransitive)
    sh:sparql [
        sh:message "SKOS S27 violation: concept linked by both skos:related and skos:broader+." ;
        sh:prefixes [ sh:declare [ sh:prefix "skos" ; sh:namespace "http://www.w3.org/2004/02/skos/core#" ] ] ;
        sh:select '''
            SELECT $this ?other
            WHERE {
                $this skos:related ?other .
                { $this skos:broader+ ?other . } UNION { ?other skos:broader+ ?this . }
            }
        ''' ;
    ] .
"""

MAPPING_CLOSURE_TTL = """@prefix saf:  <https://example.org/saffron#> .
@prefix supA: <https://supplier-a.example/codes#> .
@prefix supB: <https://supplier-b.example/codes#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .

<https://example.org/saffron-skos-mappings> a owl:Ontology ; owl:versionInfo "0.5.3" .

# Normative W3C SKOS Reference §10.6 axioms
skos:exactMatch a owl:ObjectProperty , owl:SymmetricProperty , owl:TransitiveProperty .
skos:closeMatch a owl:ObjectProperty , owl:SymmetricProperty .

saf:F12 a owl:NamedIndividual ;
    skos:exactMatch supA:C12 ;
    skos:closeMatch supA:PC17 .

supA:C12 a owl:NamedIndividual ; skos:exactMatch supB:X99 .
supA:PC17 a owl:NamedIndividual ; skos:closeMatch supB:Y88 .
supB:X99 a owl:NamedIndividual .
supB:Y88 a owl:NamedIndividual .
"""


def main() -> None:
    # Part B first so Part A & C run on the dumbed-down SKOS graph too
    g = Graph().parse(data=SKOS_XL_TTL, format="turtle")
    raw_pref_count = len(list(g.triples((SAF.F12, SKOS.prefLabel, None))))
    dd = g.query(DUMBDOWN_CONSTRUCT).graph
    for t in dd:
        g.add(t)
    after_pref_count = len(list(g.triples((SAF.F12, SKOS.prefLabel, None))))

    # Part A: Multilingual resolution & notation guard
    approved_notations = {str(o) for o in g.objects(None, SKOS.notation)}

    def resolve_phrase(phrase: str) -> List[str]:
        q = phrase.strip().lower()
        hits = set()
        for c in g.subjects(RDF.type, SKOS.Concept):
            for prop in (SKOS.prefLabel, SKOS.altLabel, SKOS.hiddenLabel):
                for lbl in g.objects(c, prop):
                    if str(lbl).strip().lower() == q:
                        for n in g.objects(c, SKOS.notation):
                            hits.add(str(n))
        return sorted(hits)

    def validate_tool_notation(val: str) -> str:
        if val in approved_notations:
            return "ok"
        if resolve_phrase(val):
            return "label_sent_as_notation"
        return "notation_not_in_scheme"

    res_alt = resolve_phrase("fridge warm")
    res_typo = resolve_phrase("not coolng")
    res_hi = resolve_phrase("कोई ठंडक नहीं")
    gate_code = validate_tool_notation("F12")
    gate_label = validate_tool_notation("Not cooling")
    gate_para = validate_tool_notation("maybe cooling thing")

    # Label-level provenance & abbreviation query on SKOS-XL
    abbr_target = sorted(
        str(o)
        for o in g.objects(SAF.lbl_f12_abbr, SKOSXL.labelRelation)
    )
    en_approver = sorted(str(o) for o in g.objects(SAF.lbl_f12_en, SAF.approvedBy))

    # Part C: SKOS Integrity Rules S13, S14, S27
    g_shacl = Graph().parse(data=SKOS_INTEGRITY_SHACL, format="turtle")
    c_clean, _, _ = shacl_validate(g, shacl_graph=g_shacl, inference="none")

    g_bad = Graph()
    for t in g:
        g_bad.add(t)
    # Inject S14 (second @en prefLabel), S13 (prefLabel duplicated as altLabel), S27 (related + broader)
    g_bad.add((SAF.E04, SKOS.prefLabel, Literal("Blocked drain", lang="en")))
    g_bad.add((SAF.E04, SKOS.altLabel, Literal("Drain blocked", lang="en")))
    g_bad.add((SAF.F12, SKOS.related, SAF.CoolingFaults))
    c_bad, _, r_bad = shacl_validate(g_bad, shacl_graph=g_shacl, inference="none")
    has_s14 = "S14 violation" in r_bad
    has_s13 = "S13 violation" in r_bad
    has_s27 = "S27 violation" in r_bad

    # Part D: Mapping closure in HermiT
    with tempfile.TemporaryDirectory(prefix="saffron_skos_") as td:
        tdir = Path(td)
        mf = tdir / "map.ttl"
        mf.write_text(MAPPING_CLOSURE_TTL, encoding="utf-8")
        mo = tdir / "map_out.ttl"
        p = run_robot([
            "reason", "--reasoner", "HermiT", "--input", str(mf),
            "--axiom-generators", "PropertyAssertion", "--include-indirect", "true",
            "--output", str(mo),
        ])
        assert p.returncode == 0, p.stderr
        gm = Graph().parse(mo, format="turtle")
        exact_2hop = (SAF.F12, SKOS.exactMatch, SUPB.X99) in gm
        close_2hop = (SAF.F12, SKOS.closeMatch, SUPB.Y88) in gm

    lines = [
        "=== PART A: MULTILINGUAL SKOS RESOLUTION & TOOL NOTATION GATE ===",
        f"  Resolve altLabel 'fridge warm'   -> {res_alt}",
        f"  Resolve hiddenLabel 'not coolng' -> {res_typo}",
        f"  Resolve Hindi 'कोई ठंडक नहीं'    -> {res_hi}",
        f"  Tool gate('F12')={gate_code} | gate('Not cooling')={gate_label} | gate('maybe cooling thing')={gate_para}",
        "",
        "=== PART B: SKOS-XL REIFIED LABELS & NORMATIVE S55-S57 DUMB-DOWN ===",
        f"  F12 plain skos:prefLabel count before S55-S57 dumb-down: {raw_pref_count} -> after: {after_pref_count}",
        f"  Reified label metadata: lbl_f12_en approvedBy={en_approver} | lbl_f12_abbr labelRelation={[u.split('#')[-1] for u in abbr_target]}",
        "",
        "=== PART C: W3C SKOS INTEGRITY RULES (S13, S14, S27) VIA PYSHACL ===",
        f"  Clean Saffron SKOS/SKOS-XL graph conforms: {c_clean}",
        f"  Violated graph conforms: {c_bad} | caught S14={has_s14}, S13={has_s13}, S27={has_s27}",
        "",
        "=== PART D: MAPPING CLOSURE (EXACTMATCH TRANSITIVE vs CLOSEMATCH NON-TRANSITIVE, HERMIT) ===",
        f"  2-hop unreviewed skos:exactMatch (F12 -> supA:C12 -> supB:X99) entailed: {exact_2hop} (TRANSITIVE!)",
        f"  2-hop skos:closeMatch (F12 -> supA:PC17 -> supB:Y88) entailed:           {close_2hop} (non-transitive)",
    ]
    out_text = "\n".join(lines) + "\n"
    metrics = {
        "part_a": {"res_alt": res_alt, "res_typo": res_typo, "res_hi": res_hi, "gate_code": gate_code, "gate_label": gate_label, "gate_para": gate_para},
        "part_b": {"raw_pref": raw_pref_count, "after_pref": after_pref_count, "approver": en_approver},
        "part_c": {"clean_conforms": bool(c_clean), "bad_conforms": bool(c_bad), "s14": has_s14, "s13": has_s13, "s27": has_s27},
        "part_d": {"exact_2hop": exact_2hop, "close_2hop": close_2hop},
    }
    (LAB_DIR / "run_output.txt").write_text(out_text, encoding="utf-8")
    (LAB_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out_text, end="")
    print(f"run_output.txt SHA-256: {hashlib.sha256(out_text.encode('utf-8')).hexdigest()}")


if __name__ == "__main__":
    main()
