#!/usr/bin/env python3
"""Section 5.4 Laboratory — Integrated Shared Vocabularies:
PROV-O, OWL-Time, SOSA/SSN, QUDT, DCAT 3, DQV, ODRL 2.2 and IRI Allow-List Linting.

Executes six deterministic checks over one unified Saffron Appliances graph:
  Part A: PROV-O provenance trace (Entity, Activity, Agent, Delegation, Ontology Version).
  Part B: OWL-Time half-open warranty intervals (contiguous time:intervalMeets vs 1-day gap).
  Part C: SOSA/SSN sensor observation + QUDT unit-aware conversion (°F -> °C fault detection).
  Part D: DCAT 3 dataset versioning + DQV quality measurement threshold gate (>= 0.95).
  Part E: ODRL 2.2 policy evaluation (Permission + Duty vs Prohibition on agent dataset access).
  Part F: Expanded-IRI vocabulary allow-list linter catching local twins (`saf:bulletinTitle`).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from rdflib import Graph, Namespace

LAB_DIR = Path(__file__).resolve().parent

SHARED_VOCAB_TTL = """@prefix saf:      <https://example.org/saffron#> .
@prefix dcterms:  <http://purl.org/dc/terms/> .
@prefix prov:     <http://www.w3.org/ns/prov#> .
@prefix time:     <http://www.w3.org/2006/time#> .
@prefix sosa:     <http://www.w3.org/ns/sosa/> .
@prefix ssn:      <http://www.w3.org/ns/ssn/> .
@prefix qudt:     <http://qudt.org/schema/qudt/> .
@prefix unit:     <http://qudt.org/vocab/unit/> .
@prefix qk:       <http://qudt.org/vocab/quantitykind/> .
@prefix dcat:     <http://www.w3.org/ns/dcat#> .
@prefix dqv:      <http://www.w3.org/ns/dqv#> .
@prefix odrl:     <http://www.w3.org/ns/odrl/2/> .
@prefix owl:      <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:     <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:      <http://www.w3.org/2001/XMLSchema#> .

# --- 1. PROV-O: Agent Booking Decision Trace ---
saf:ont_saffron_0_5_4 a owl:Ontology , prov:Entity ;
    dcterms:title "Saffron field-service ontology"@en ;
    owl:versionInfo "0.5.4" .

saf:tech_meera a prov:Person , prov:Agent .
saf:agent_booking_bot a prov:SoftwareAgent , prov:Agent ;
    prov:actedOnBehalfOf saf:tech_meera .

saf:ticket_541 a prov:Entity .
saf:w_std_2291 a prov:Entity .

saf:act_eligibility_541 a prov:Activity ;
    prov:used saf:ticket_541 , saf:w_std_2291 , saf:ont_saffron_0_5_4 ;
    prov:wasAssociatedWith saf:agent_booking_bot ;
    prov:startedAtTime "2026-12-03T10:15:00Z"^^xsd:dateTime ;
    prov:endedAtTime "2026-12-03T10:15:02Z"^^xsd:dateTime .

saf:decision_541 a prov:Entity ;
    prov:wasGeneratedBy saf:act_eligibility_541 ;
    prov:wasDerivedFrom saf:ticket_541 , saf:w_std_2291 ;
    prov:wasAttributedTo saf:agent_booking_bot .

# --- 2. OWL-Time: Half-open Warranty Intervals (Contiguous vs 1-day Gap) ---
saf:iv_std_5530 a time:ProperInterval ;
    time:hasBeginning [ a time:Instant ; time:inXSDDateTimeStamp "2026-05-21T00:00:00Z"^^xsd:dateTimeStamp ] ;
    time:hasEnd       [ a time:Instant ; time:inXSDDateTimeStamp "2027-05-21T00:00:00Z"^^xsd:dateTimeStamp ] .

saf:iv_ext_contiguous a time:ProperInterval ;
    time:hasBeginning [ a time:Instant ; time:inXSDDateTimeStamp "2027-05-21T00:00:00Z"^^xsd:dateTimeStamp ] ;
    time:hasEnd       [ a time:Instant ; time:inXSDDateTimeStamp "2030-05-21T00:00:00Z"^^xsd:dateTimeStamp ] .

saf:iv_ext_gapped a time:ProperInterval ;
    time:hasBeginning [ a time:Instant ; time:inXSDDateTimeStamp "2027-05-22T00:00:00Z"^^xsd:dateTimeStamp ] ;
    time:hasEnd       [ a time:Instant ; time:inXSDDateTimeStamp "2030-05-22T00:00:00Z"^^xsd:dateTimeStamp ] .

# --- 3. SOSA/SSN + QUDT: IoT Fridge Sensor Telemetry ---
saf:unit_FL340_2291 a sosa:FeatureOfInterest , sosa:Platform ;
    sosa:hosts saf:thermistor_2291 .

saf:thermistor_2291 a sosa:Sensor ;
    sosa:observes saf:InternalTemperature .

saf:InternalTemperature a sosa:ObservableProperty .

# Unit conversion metadata (pinned QUDT factors: K = (v * mult) + offset -> °C = K - 273.15)
unit:DEG_C a qudt:Unit ; qudt:conversionMultiplier "1.0"^^xsd:double ; qudt:conversionOffset "273.15"^^xsd:double .
unit:DEG_F a qudt:Unit ; qudt:conversionMultiplier "0.5555555556"^^xsd:double ; qudt:conversionOffset "255.3722222222"^^xsd:double .

saf:obs_541_ok a sosa:Observation ;
    sosa:madeBySensor saf:thermistor_2291 ;
    sosa:hasFeatureOfInterest saf:unit_FL340_2291 ;
    sosa:observedProperty saf:InternalTemperature ;
    sosa:resultTime "2026-12-03T08:00:00Z"^^xsd:dateTime ;
    sosa:hasResult [
        a sosa:Result , qudt:QuantityValue ;
        qudt:numericValue "4.0"^^xsd:double ;
        qudt:unit unit:DEG_C ;
        qudt:hasQuantityKind qk:Temperature
    ] .

saf:obs_542_fault_f a sosa:Observation ;
    sosa:madeBySensor saf:thermistor_2291 ;
    sosa:hasFeatureOfInterest saf:unit_FL340_2291 ;
    sosa:observedProperty saf:InternalTemperature ;
    sosa:resultTime "2026-12-03T10:00:00Z"^^xsd:dateTime ;
    sosa:hasResult [
        a sosa:Result , qudt:QuantityValue ;
        qudt:numericValue "49.1"^^xsd:double ;
        qudt:unit unit:DEG_F ;
        qudt:hasQuantityKind qk:Temperature
    ] .

# --- 4. DCAT 3 + DQV: Cataloged Dataset & Quality Measurement ---
saf:cat_saffron a dcat:Catalog ;
    dcterms:title "Saffron Enterprise Knowledge Graph Catalog"@en ;
    dcat:dataset saf:ds_saffron_abox_0_5_4 .

saf:ds_saffron_abox_0_5_4 a dcat:Dataset ;
    dcterms:title "Saffron Field-Service ABox Snapshot"@en ;
    dcat:version "0.5.4" ;
    dcat:previousVersion saf:ds_saffron_abox_0_5_3 ;
    dcat:distribution [ a dcat:Distribution ; dcat:mediaType "text/turtle" ] ;
    dqv:hasQualityMeasurement saf:qm_shacl_541 .

saf:metric_shacl_pass_rate a dqv:Metric ;
    dqv:inDimension saf:dim_conformance .

saf:qm_shacl_541 a dqv:QualityMeasurement ;
    dqv:isMeasurementOf saf:metric_shacl_pass_rate ;
    dqv:value "0.985"^^xsd:decimal .

# --- 5. ODRL 2.2: Machine-Readable Agent Access Policy ---
saf:policy_abox_access a odrl:Set ;
    odrl:permission [
        a odrl:Permission ;
        odrl:target saf:ds_saffron_abox_0_5_4 ;
        odrl:assignee saf:agent_booking_bot ;
        odrl:action odrl:read ;
        odrl:constraint [
            a odrl:Constraint ;
            odrl:leftOperand odrl:purpose ;
            odrl:operator odrl:eq ;
            odrl:rightOperand "service_booking"
        ] ;
        odrl:duty [ a odrl:Duty ; odrl:action odrl:attribute ]
    ] ;
    odrl:prohibition [
        a odrl:Prohibition ;
        odrl:target saf:ds_saffron_abox_0_5_4 ;
        odrl:assignee saf:agent_booking_bot ;
        odrl:action odrl:distribute
    ] .
"""


def parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def main() -> None:
    g = Graph().parse(data=SHARED_VOCAB_TTL, format="turtle")

    # Part A: PROV-O audit query
    q_prov = """
    PREFIX prov: <http://www.w3.org/ns/prov#>
    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
    SELECT ?act ?bot ?human ?ver WHERE {
        <https://example.org/saffron#decision_541> prov:wasGeneratedBy ?act ;
            prov:wasAttributedTo ?bot .
        ?bot prov:actedOnBehalfOf ?human .
        ?act prov:used ?ont .
        ?ont a owl:Ontology ; owl:versionInfo ?ver .
    }
    """
    prov_rows = list(g.query(q_prov))
    assert len(prov_rows) == 1
    p_act, p_bot, p_human, p_ver = [str(x).split("#")[-1] for x in prov_rows[0]]

    # Part B: OWL-Time intervalMeets check & visit coverage check on 2027-05-21T12:00:00Z
    q_iv = """
    PREFIX time: <http://www.w3.org/2006/time#>
    SELECT ?iv ?b ?e WHERE {
        ?iv a time:ProperInterval ;
            time:hasBeginning/time:inXSDDateTimeStamp ?b ;
            time:hasEnd/time:inXSDDateTimeStamp ?e .
    }
    """
    ivs = {str(iv).split("#")[-1]: (parse_iso(str(b)), parse_iso(str(e))) for iv, b, e in g.query(q_iv)}
    meets_contig = ivs["iv_std_5530"][1] == ivs["iv_ext_contiguous"][0]
    meets_gapped = ivs["iv_std_5530"][1] == ivs["iv_ext_gapped"][0]
    probe = parse_iso("2027-05-21T12:00:00Z")

    def covered(t: datetime, iv_names: List[str]) -> bool:
        return any(ivs[n][0] <= t < ivs[n][1] for n in iv_names)

    cov_contig = covered(probe, ["iv_std_5530", "iv_ext_contiguous"])
    cov_gapped = covered(probe, ["iv_std_5530", "iv_ext_gapped"])

    # Part C: SOSA/SSN + QUDT unit conversion to °C & threshold (> 8.0 °C = fault F12)
    q_sosa = """
    PREFIX sosa: <http://www.w3.org/ns/sosa/>
    PREFIX qudt: <http://qudt.org/schema/qudt/>
    SELECT ?obs ?val ?u ?mult ?off WHERE {
        ?obs a sosa:Observation ;
             sosa:hasResult ?res .
        ?res qudt:numericValue ?val ;
             qudt:unit ?u .
        ?u qudt:conversionMultiplier ?mult ;
           qudt:conversionOffset ?off .
    } ORDER BY ?obs
    """
    obs_results = []
    for obs, val, u, mult, off in g.query(q_sosa):
        v = float(val)
        kelvin = v * float(mult) + float(off)
        celsius = round(kelvin - 273.15, 2)
        obs_results.append({
            "obs": str(obs).split("#")[-1],
            "raw": v,
            "unit": str(u).split("/")[-1],
            "celsius": celsius,
            "fault_f12": celsius > 8.0,
        })

    # Part D: DCAT 3 + DQV trust gate (>= 0.95)
    q_dqv = """
    PREFIX dcat: <http://www.w3.org/ns/dcat#>
    PREFIX dqv:  <http://www.w3.org/ns/dqv#>
    SELECT ?ds ?ver ?prev ?val WHERE {
        ?ds a dcat:Dataset ;
            dcat:version ?ver ;
            dcat:previousVersion ?prev ;
            dqv:hasQualityMeasurement/dqv:value ?val .
    }
    """
    d_ds, d_ver, d_prev, d_val = list(g.query(q_dqv))[0]
    dqv_score = float(d_val)
    dqv_pass = dqv_score >= 0.95

    # Part E: ODRL 2.2 policy evaluator
    def eval_odrl(agent_iri: str, target_iri: str, action_iri: str, purpose: str) -> str:
        # Check prohibition first (prohibitions override permissions!)
        q_proh = f"""
        PREFIX odrl: <http://www.w3.org/ns/odrl/2/>
        ASK {{
            ?p odrl:prohibition ?r .
            ?r odrl:assignee <{agent_iri}> ;
               odrl:target <{target_iri}> ;
               odrl:action <{action_iri}> .
        }}
        """
        if bool(g.query(q_proh)):
            return "PROHIBITED"
        q_perm = f"""
        PREFIX odrl: <http://www.w3.org/ns/odrl/2/>
        SELECT ?dutyAct WHERE {{
            ?p odrl:permission ?r .
            ?r odrl:assignee <{agent_iri}> ;
               odrl:target <{target_iri}> ;
               odrl:action <{action_iri}> ;
               odrl:constraint [ odrl:leftOperand odrl:purpose ; odrl:operator odrl:eq ; odrl:rightOperand "{purpose}" ] .
            OPTIONAL {{ ?r odrl:duty/odrl:action ?dutyAct . }}
        }}
        """
        rows = list(g.query(q_perm))
        if rows:
            duties = [str(r[0]).split("/")[-1] for r in rows if r[0]]
            return f"PERMITTED (duties={duties})"
        return "DENIED_DEFAULT"

    odrl_read = eval_odrl(
        "https://example.org/saffron#agent_booking_bot",
        "https://example.org/saffron#ds_saffron_abox_0_5_4",
        "http://www.w3.org/ns/odrl/2/read",
        "service_booking",
    )
    odrl_dist = eval_odrl(
        "https://example.org/saffron#agent_booking_bot",
        "https://example.org/saffron#ds_saffron_abox_0_5_4",
        "http://www.w3.org/ns/odrl/2/distribute",
        "external_training",
    )
    odrl_wrong_purpose = eval_odrl(
        "https://example.org/saffron#agent_booking_bot",
        "https://example.org/saffron#ds_saffron_abox_0_5_4",
        "http://www.w3.org/ns/odrl/2/read",
        "marketing_analytics",
    )

    # Part F: Vocabulary allow-list & local-twin linter
    LOCAL_TWINS = {"https://example.org/saffron#bulletinTitle": "dcterms:title", "https://example.org/saffron#derivedFrom": "prov:wasDerivedFrom"}
    sample_bad = Graph().parse(data='@prefix saf: <https://example.org/saffron#> . saf:b1 saf:bulletinTitle "SB-12" .', format="turtle")
    twin_hits = [f"local_twin_of_standard:{str(p).split('#')[-1]}->{LOCAL_TWINS[str(p)]}" for _, p, _ in sample_bad if str(p) in LOCAL_TWINS]

    lines = [
        "=== PART A: PROV-O PROVENANCE & DELEGATION TRACE ===",
        f"  decision_541 <- activity={p_act} | agent={p_bot} (onBehalfOf={p_human}) | ontology_version={p_ver}",
        "",
        "=== PART B: OWL-TIME HALF-OPEN WARRANTY INTERVALS ===",
        f"  Contiguous pair time:intervalMeets={meets_contig} | 2027-05-21 covered={cov_contig}",
        f"  Gapped pair     time:intervalMeets={meets_gapped} | 2027-05-21 covered={cov_gapped} (1-day gap caught!)",
        "",
        "=== PART C: SOSA/SSN OBSERVATIONS + QUDT UNIT NORMALISATION ===",
    ]
    for o in obs_results:
        lines.append(f"  {o['obs']}: raw={o['raw']} {o['unit']} -> {o['celsius']} °C | fault_f12={o['fault_f12']}")
    lines += [
        "",
        "=== PART D: DCAT 3 VERSIONING + DQV QUALITY GATE ===",
        f"  dataset={str(d_ds).split('#')[-1]} v{d_ver} (prev={str(d_prev).split('#')[-1]}) | DQV pass_rate={dqv_score} | gate(>=0.95)={dqv_pass}",
        "",
        "=== PART E: ODRL 2.2 AGENT ACCESS POLICY EVALUATION ===",
        f"  bot read (purpose=service_booking):     {odrl_read}",
        f"  bot read (purpose=marketing_analytics): {odrl_wrong_purpose}",
        f"  bot distribute (external_training):     {odrl_dist}",
        "",
        "=== PART F: EXPANDED-IRI LOCAL-TWIN LINTER ===",
        f"  Detected unapproved local twin: {twin_hits}",
    ]
    out_text = "\n".join(lines) + "\n"
    metrics = {
        "prov": {"activity": p_act, "bot": p_bot, "human": p_human, "version": p_ver},
        "time": {"meets_contig": meets_contig, "meets_gapped": meets_gapped, "cov_contig": cov_contig, "cov_gapped": cov_gapped},
        "sosa_qudt": obs_results,
        "dcat_dqv": {"version": str(d_ver), "score": dqv_score, "pass": dqv_pass},
        "odrl": {"read_booking": odrl_read, "read_marketing": odrl_wrong_purpose, "distribute": odrl_dist},
        "linter": twin_hits,
    }
    (LAB_DIR / "run_output.txt").write_text(out_text, encoding="utf-8")
    (LAB_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out_text, end="")
    print(f"run_output.txt SHA-256: {hashlib.sha256(out_text.encode('utf-8')).hexdigest()}")


if __name__ == "__main__":
    main()
