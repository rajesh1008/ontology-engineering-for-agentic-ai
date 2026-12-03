#!/usr/bin/env python3
"""Section 4.3 Mastery Laboratory: RDFS Formal Semantics, Entailment Regimes,
Materialised vs Query-Time Inference, SHACL Masking Hazards, RDF Lists and OWL Boundary.

Run from labs/ch04_s4_3_rdfs_inference/:
    ../../.venv-labs/bin/python rdfs_inference_lab.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import owlrl
from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef, XSD

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ROBOT_JAR = Path(os.environ.get("ROBOT_JAR", ROOT / "tools" / "robot" / "robot.jar"))
JAVA_BIN = os.environ.get(
    "JAVA_BIN",
    "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java",
)
if not Path(JAVA_BIN).exists():
    JAVA_BIN = "java"

SCHEMA = HERE / "saffron_rdfs_schema.ttl"
SAF = Namespace("https://example.org/saffron#")
SH = Namespace("http://www.w3.org/ns/shacl#")


def short(node) -> str:
    s = str(node)
    for pref, ns in [("saf:", str(SAF)), ("rdf:", str(RDF)), ("rdfs:", str(RDFS)), ("owl:", str(OWL))]:
        if s.startswith(ns):
            return pref + s[len(ns):]
    return s


def rdfs_closure(g: Graph) -> Graph:
    c = Graph()
    for t in g:
        c.add(t)
    owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(c)
    return c


def run_part_a_rules(metrics: dict) -> list[str]:
    lines = ["=== A. Formal RDFS Entailment Rules (rdfs2, rdfs3, rdfs7, rdfs9, rdfs11) & Multiple Domains"]
    g = Graph()
    g.parse(str(SCHEMA))
    data_ttl = """
    @prefix saf: <https://example.org/saffron#> .
    @prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
    saf:FL340-2291 a saf:Refrigerator .
    saf:AW7-0817   a saf:WashingMachine .
    saf:W-std-2291 saf:covers saf:FL340-2291 .
    saf:ticket_201 saf:assignedTo saf:tech_ravi .
    """
    g.parse(data=data_ttl, format="turtle")
    asserted_n = len(g)
    closed = rdfs_closure(g)
    inferred = closed - g

    # Separate domain-relevant saf: inferences from RDFS vocabulary axiomatic triples
    saf_inf = sorted(
        (short(s), short(p), short(o))
        for s, p, o in inferred
        if str(s).startswith(str(SAF)) and (str(o).startswith(str(SAF)) or str(p).startswith(str(SAF)))
    )
    vocab_inf_n = len(inferred) - len(saf_inf)

    t_2291 = sorted(short(o) for o in closed.objects(SAF["FL340-2291"], RDF.type) if str(o).startswith(str(SAF)))
    t_w = sorted(short(o) for o in closed.objects(SAF["W-std-2291"], RDF.type) if str(o).startswith(str(SAF)))
    t_tk = sorted(short(o) for o in closed.objects(SAF.ticket_201, RDF.type) if str(o).startswith(str(SAF)))
    t_ravi = sorted(short(o) for o in closed.objects(SAF.tech_ravi, RDF.type) if str(o).startswith(str(SAF)))
    rel_2291 = (SAF["W-std-2291"], SAF.relatesToAsset, SAF["FL340-2291"]) in closed

    lines.append(f"  asserted triples: {asserted_n} | RDFS closure total: {len(closed)} (+{len(inferred)} inferred: {len(saf_inf)} saf:-domain, {vocab_inf_n} RDF/RDFS vocabulary/axiomatic)")
    lines.append(f"  rdfs9 + rdfs11 (FL340-2291 types): {t_2291}")
    lines.append(f"  rdfs2 + rdfs3  (W-std-2291 via saf:covers domain): {t_w}")
    lines.append(f"  rdfs7          (W-std-2291 saf:relatesToAsset FL340-2291 entailed?): {rel_2291}")
    lines.append(f"  conjunctive multi-domain (ticket_201 via saf:assignedTo): {t_tk}  (BOTH ServiceTicket AND DispatchRecord!)")
    lines.append(f"  rdfs3 + rdfs9  (tech_ravi via saf:assignedTo range): {t_ravi}")

    metrics["part_a"] = {
        "asserted": asserted_n,
        "closure_total": len(closed),
        "inferred_total": len(inferred),
        "inferred_domain": len(saf_inf),
        "inferred_vocab": vocab_inf_n,
        "fl340_types": t_2291,
        "w_types": t_w,
        "ticket_201_types": t_tk,
        "ravi_types": t_ravi,
        "subprop_entailed": rel_2291,
    }
    return lines


def run_part_b_query_vs_mat(metrics: dict) -> list[str]:
    lines = ["", "=== B. Materialised Inference vs Query-Time Property Paths & Retraction Persistence"]
    g = Graph()
    g.parse(str(SCHEMA))
    g.parse(
        data="""
        @prefix saf: <https://example.org/saffron#> .
        saf:FL340-2291 a saf:Refrigerator .
        saf:AW7-0817   a saf:WashingMachine .
        saf:W-std-2291 saf:covers saf:FL340-2291 .
        """,
        format="turtle",
    )
    closed = rdfs_closure(g)

    q_plain_app = "PREFIX saf: <https://example.org/saffron#> SELECT ?x WHERE { ?x a saf:Appliance } ORDER BY ?x"
    q_path_app = "PREFIX saf: <https://example.org/saffron#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> SELECT ?x WHERE { ?x a/rdfs:subClassOf* saf:Appliance } ORDER BY ?x"
    q_plain_war = "PREFIX saf: <https://example.org/saffron#> SELECT ?w WHERE { ?w a saf:Warranty } ORDER BY ?w"
    q_path_war = "PREFIX saf: <https://example.org/saffron#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> SELECT ?w WHERE { ?w a/rdfs:subClassOf* saf:Warranty } ORDER BY ?w"

    r_simple_app = [short(r[0]) for r in g.query(q_plain_app)]
    r_path_app = [short(r[0]) for r in g.query(q_path_app)]
    r_mat_app = [short(r[0]) for r in closed.query(q_plain_app)]
    r_path_war = [short(r[0]) for r in g.query(q_path_war)]
    r_mat_war = [short(r[0]) for r in closed.query(q_plain_war)]

    # Retraction test: delete inferred triple from materialised graph, then recompute
    closed.remove((SAF["FL340-2291"], RDF.type, SAF.Appliance))
    after_del = (SAF["FL340-2291"], RDF.type, SAF.Appliance) in closed
    reclosed = rdfs_closure(closed)
    after_recompute = (SAF["FL340-2291"], RDF.type, SAF.Appliance) in reclosed

    lines.append(f"  Appliance query — simple entailment (asserted only):       {r_simple_app}")
    lines.append(f"  Appliance query — query-time path (a/rdfs:subClassOf*):    {r_path_app}")
    lines.append(f"  Appliance query — RDFS materialised closure:               {r_mat_app}")
    lines.append(f"  Warranty query (untyped W-std-2291, domain-only) — path:   {r_path_war}  (path misses rdfs:domain!)")
    lines.append(f"  Warranty query (untyped W-std-2291, domain-only) — mat.:   {r_mat_war}  (materialisation catches rdfs2)")
    lines.append(f"  Deleting inferred FL340-2291 a Appliance: present right after delete={after_del}; present after recompute={after_recompute} (supporting axioms restore it!)")

    metrics["part_b"] = {
        "simple_app": r_simple_app,
        "path_app": r_path_app,
        "mat_app": r_mat_app,
        "path_war": r_path_war,
        "mat_war": r_mat_war,
        "after_delete": after_del,
        "after_recompute": after_recompute,
    }
    return lines


def run_part_c_traps(metrics: dict) -> list[str]:
    lines = ["", "=== C. Four Misleading RDFS Fixtures (Domain/Range Promotion, Subproperty Leak, Typo Predicate)"]
    g = Graph()
    g.parse(str(SCHEMA))
    g.parse(
        data="""
        @prefix saf:  <https://example.org/saffron#> .
        @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
        # Trap 1: wrong subject on saf:concerns (domain ServiceTicket)
        saf:note_431 a saf:Note ; saf:concerns saf:FL340-2291 .
        # Trap 2: wrong object on saf:owns (range Appliance) and saf:hasEligibilitySituation (range EligibilitySituation)
        saf:cust_anita_k a saf:Customer ;
            saf:owns saf:tech_ravi ;
            saf:hasEligibilitySituation saf:leaflet_431 ;
            saf:ownss saf:FL340-2291 .
        saf:tech_ravi a saf:Technician .
        saf:leaflet_431 a saf:Leaflet ; rdfs:seeAlso saf:W-std-2291 .
        # Trap 3: bad subPropertyOf leaking historical note into current terms
        saf:hasHistoricalNote rdfs:subPropertyOf saf:hasCurrentTerms .
        saf:W-std-2291 saf:hasHistoricalNote "Retracted 2024 wording" .
        """,
        format="turtle",
    )
    closed = rdfs_closure(g)
    note_is_ticket = (SAF.note_431, RDF.type, SAF.ServiceTicket) in closed
    ravi_is_appliance = (SAF.tech_ravi, RDF.type, SAF.Appliance) in closed
    leaflet_is_elig = (SAF.leaflet_431, RDF.type, SAF.EligibilitySituation) in closed
    retracted_leaked = (SAF["W-std-2291"], SAF.hasCurrentTerms, Literal("Retracted 2024 wording")) in closed
    typo_present = (SAF.cust_anita_k, SAF.ownss, SAF["FL340-2291"]) in closed

    approved_preds = {RDF.type, RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range, RDFS.label, RDFS.comment, RDFS.seeAlso,
                      SAF.relatesToAsset, SAF.covers, SAF.concerns, SAF.owns, SAF.hasEligibilitySituation, SAF.assignedTo,
                      SAF.hasCurrentTerms, SAF.hasHistoricalNote}
    unapproved = sorted({short(p) for _, p, _ in g if p not in approved_preds})

    lines.append(f"  Trap 1 (wrong subject): note_431 promoted to saf:ServiceTicket?           {note_is_ticket}")
    lines.append(f"  Trap 2a (wrong object): tech_ravi promoted to saf:Appliance?              {ravi_is_appliance}")
    lines.append(f"  Trap 2b (wrong object): leaflet_431 promoted to saf:EligibilitySituation? {leaflet_is_elig}")
    lines.append(f"  Trap 3 (subPropertyOf): retracted note leaked into saf:hasCurrentTerms?   {retracted_leaked}")
    lines.append(f"  Trap 4 (typo predicate): saf:ownss silently loaded by RDFS?               {typo_present} | registry audit flags: {unapproved} -> typo_property_loaded")

    metrics["part_c"] = {
        "note_is_ticket": note_is_ticket,
        "ravi_is_appliance": ravi_is_appliance,
        "leaflet_is_elig": leaflet_is_elig,
        "retracted_leaked": retracted_leaked,
        "typo_present": typo_present,
        "unapproved_preds": unapproved,
    }
    return lines


def run_part_d_shacl_interaction(metrics: dict) -> list[str]:
    lines = ["", "=== D. RDFS + SHACL Interaction: Range-Masking Hazard & In-Place Mutation (pySHACL 0.40.2)"]
    shapes_ttl = """
    @prefix sh:  <http://www.w3.org/ns/shacl#> .
    @prefix saf: <https://example.org/saffron#> .
    saf:OwnershipShape a sh:NodeShape ;
        sh:targetClass saf:Customer ;
        sh:property [
            sh:path saf:owns ;
            sh:class saf:Appliance ;
            sh:message "range_used_as_guard: saf:owns object must be an established saf:Appliance." ;
        ] .
    """
    bad_data_ttl = """
    @prefix saf: <https://example.org/saffron#> .
    saf:cust_anita_k a saf:Customer ;
        saf:owns saf:FL340-2291 , saf:tech_ravi .
    saf:FL340-2291 a saf:Refrigerator .
    saf:tech_ravi  a saf:Technician .
    """
    good_data_ttl = """
    @prefix saf: <https://example.org/saffron#> .
    saf:cust_anita_k a saf:Customer ;
        saf:owns saf:FL340-2291 .
    saf:FL340-2291 a saf:Refrigerator .
    """
    shapes = Graph().parse(data=shapes_ttl, format="turtle")
    ont = Graph().parse(str(SCHEMA))

    # 1) Pre-expansion validation (inference='none') with class hierarchy available via ont_graph vs data graph:
    # Include only subClassOf hierarchy (no domain/range) OR pass ont_graph without inference -> pySHACL checks sh:class via rdfs:subClassOf*!
    g_good = Graph().parse(data=good_data_ttl, format="turtle") + Graph().parse(data="""
        @prefix saf: <https://example.org/saffron#> .
        @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
        saf:Refrigerator rdfs:subClassOf saf:Appliance .
    """, format="turtle")
    c_good_none, _, _ = validate(g_good, shacl_graph=shapes, inference="none")

    g_bad_none = Graph().parse(data=bad_data_ttl, format="turtle") + Graph().parse(data="""
        @prefix saf: <https://example.org/saffron#> .
        @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
        saf:Refrigerator rdfs:subClassOf saf:Appliance .
    """, format="turtle")
    n_before_none = len(g_bad_none)
    c_bad_none, rep_none, _ = validate(g_bad_none, shacl_graph=shapes, inference="none")
    n_after_none = len(g_bad_none)
    v_none = len(list(rep_none.subjects(RDF.type, SH.ValidationResult)))

    # 2a) Post-RDFS validation with default inplace=False (clones internally; still masks defect!):
    g_bad_rdfs_sep = Graph().parse(data=bad_data_ttl, format="turtle")
    n_before_sep = len(g_bad_rdfs_sep)
    c_bad_rdfs, rep_rdfs, _ = validate(g_bad_rdfs_sep, shacl_graph=shapes, ont_graph=ont, inference="rdfs", inplace=False)
    n_after_sep = len(g_bad_rdfs_sep)
    v_rdfs = len(list(rep_rdfs.subjects(RDF.type, SH.ValidationResult)))

    # 2b) Post-RDFS validation with inplace=True (mutates caller's data_graph in place!):
    g_bad_rdfs_inp = Graph().parse(data=bad_data_ttl, format="turtle")
    n_before_inp = len(g_bad_rdfs_inp)
    c_bad_inp, _, _ = validate(g_bad_rdfs_inp, shacl_graph=shapes, ont_graph=ont, inference="rdfs", inplace=True)
    n_after_inp = len(g_bad_rdfs_inp)
    mutated_sep = n_after_sep > n_before_sep
    mutated_inp = n_after_inp > n_before_inp

    lines.append(f"  Good fixture (FL340-2291 a Refrigerator) with inference='none' + subClassOf: conforms={c_good_none} (SHACL Core traverses rdfs:subClassOf*!)")
    lines.append(f"  Bad fixture (cust_anita_k owns tech_ravi) with inference='none':             conforms={c_bad_none}, violations={v_none} (CAUGHT: range_used_as_guard; graph {n_before_none}->{n_after_none})")
    lines.append(f"  Bad fixture with inference='rdfs', inplace=False:                            conforms={c_bad_rdfs}, violations={v_rdfs} (MASKED FALSE GREEN TICK! data_graph {n_before_sep}->{n_after_sep}, mutated={mutated_sep})")
    lines.append(f"  Bad fixture with inference='rdfs', inplace=True:                             conforms={c_bad_inp} (MASKED FALSE GREEN TICK! data_graph mutated IN PLACE {n_before_inp}->{n_after_inp}, mutated={mutated_inp})")

    metrics["part_d"] = {
        "good_none_conforms": bool(c_good_none),
        "bad_none_conforms": bool(c_bad_none),
        "bad_none_violations": v_none,
        "bad_rdfs_conforms": bool(c_bad_rdfs),
        "bad_rdfs_violations": v_rdfs,
        "sep_mutated_graph": mutated_sep,
        "inp_mutated_graph": mutated_inp,
        "inp_triples_before": n_before_inp,
        "inp_triples_after": n_after_inp,
    }
    return lines


def run_part_e_lists(metrics: dict) -> list[str]:
    lines = ["", "=== E. RDF Lists vs Repeated Predicates vs Explicit N-ary Memberships (Saffron Crew)"]
    list_ttl = """
    @prefix saf: <https://example.org/saffron#> .
    saf:visit_431 a saf:ServiceVisit ;
        saf:crew ( saf:tech_ravi saf:tech_meera ) .
    saf:tech_ravi  saf:name "Ravi Deshmukh" .
    saf:tech_meera saf:name "Meera Joshi" .
    """
    rep_ttl = """
    @prefix saf: <https://example.org/saffron#> .
    saf:visit_431 a saf:ServiceVisit ;
        saf:crewMember saf:tech_ravi , saf:tech_meera .
    saf:tech_ravi  saf:name "Ravi Deshmukh" .
    saf:tech_meera saf:name "Meera Joshi" .
    """
    nary_ttl = """
    @prefix saf: <https://example.org/saffron#> .
    @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
    saf:visit_431 a saf:ServiceVisit ;
        saf:hasCrewSlot saf:slot_431_1 , saf:slot_431_2 .
    saf:slot_431_1 saf:slotPosition "1"^^xsd:integer ; saf:slotRole "lead" ; saf:slotTechnician saf:tech_ravi .
    saf:slot_431_2 saf:slotPosition "2"^^xsd:integer ; saf:slotRole "assistant" ; saf:slotTechnician saf:tech_meera .
    saf:tech_ravi  saf:name "Ravi Deshmukh" .
    saf:tech_meera saf:name "Meera Joshi" .
    """
    g_list = Graph().parse(data=list_ttl, format="turtle")
    g_rep = Graph().parse(data=rep_ttl, format="turtle")
    g_nary = Graph().parse(data=nary_ttl, format="turtle")

    direct_rows = list(g_list.query("PREFIX saf: <https://example.org/saffron#> SELECT ?t WHERE { saf:visit_431 saf:crew ?t }"))
    direct_is_bnode = len(direct_rows) == 1 and isinstance(direct_rows[0][0], BNode)
    path_names = sorted(str(r[0]) for r in g_list.query(
        "PREFIX saf: <https://example.org/saffron#> PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
        "SELECT ?name WHERE { saf:visit_431 saf:crew/rdf:rest*/rdf:first/saf:name ?name }"
    ))
    rep_names = sorted(str(r[0]) for r in g_rep.query(
        "PREFIX saf: <https://example.org/saffron#> SELECT ?name WHERE { saf:visit_431 saf:crewMember/saf:name ?name }"
    ))
    nary_ordered = [(int(r[0]), str(r[1]), str(r[2])) for r in g_nary.query(
        "PREFIX saf: <https://example.org/saffron#> "
        "SELECT ?pos ?role ?name WHERE { saf:visit_431 saf:hasCrewSlot [ saf:slotPosition ?pos ; saf:slotRole ?role ; saf:slotTechnician/saf:name ?name ] } ORDER BY ?pos"
    )]

    lines.append(f"  rdf:List graph:     {len(g_list)} triples | direct saf:crew query returns blank-node head={direct_is_bnode} | rdf:rest*/rdf:first names={path_names}")
    lines.append(f"  repeated predicate: {len(g_rep)} triples | direct saf:crewMember/saf:name names={rep_names}")
    lines.append(f"  n-ary CrewSlot:     {len(g_nary)} triples | ordered durable slots={nary_ordered}")

    metrics["part_e"] = {
        "list_triples": len(g_list),
        "direct_is_bnode": direct_is_bnode,
        "path_names": path_names,
        "rep_triples": len(g_rep),
        "rep_names": rep_names,
        "nary_triples": len(g_nary),
        "nary_ordered": nary_ordered,
    }
    return lines


def run_part_f_rdfs_to_owl(metrics: dict) -> list[str]:
    lines = ["", "=== F. Where RDFS Stops and OWL Begins: Comment vs owl:disjointWith (RDFS vs HermiT)"]
    base_ttl = """
    @prefix owl:  <http://www.w3.org/2002/07/owl#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    @prefix saf:  <https://example.org/saffron#> .
    <https://example.org/saffron-4-3-boundary> a owl:Ontology .
    saf:StandardWarranty a owl:Class ;
        rdfs:comment "A standard warranty is never also an extended warranty."@en .
    saf:ExtendedWarranty a owl:Class .
    saf:W-std-2291 a saf:StandardWarranty , saf:ExtendedWarranty .
    """
    disj_ttl = base_ttl + "\nsaf:StandardWarranty owl:disjointWith saf:ExtendedWarranty .\n"

    # Under RDFS semantics, neither comment nor owl:disjointWith triggers inconsistency
    g_rdfs_disj = Graph().parse(data=disj_ttl, format="turtle")
    c_rdfs = rdfs_closure(g_rdfs_disj)
    rdfs_notices_clash = (OWL.Nothing in set(c_rdfs.objects(None, RDF.type)))

    def hermit_consistent(ttl_text: str) -> bool:
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "in.ttl"
            out = Path(td) / "out.ttl"
            inp.write_text(ttl_text, encoding="utf-8")
            proc = subprocess.run(
                [JAVA_BIN, "-jar", str(ROBOT_JAR), "reason", "--reasoner", "hermit", "--input", str(inp), "--output", str(out)],
                capture_output=True, text=True, check=False,
            )
            return proc.returncode == 0

    hermit_comment_only = hermit_consistent(base_ttl)
    hermit_with_disjoint = hermit_consistent(disj_ttl)

    lines.append(f"  W-std-2291 typed as BOTH StandardWarranty and ExtendedWarranty:")
    lines.append(f"    1) RDFS with owl:disjointWith triple present:         clash detected={rdfs_notices_clash} (RDFS ignores owl:disjointWith!)")
    lines.append(f"    2) OWL 2 DL (HermiT) with rdfs:comment only:          consistent={hermit_comment_only} (comments are annotations, not axioms!)")
    lines.append(f"    3) OWL 2 DL (HermiT) with owl:disjointWith axiom:     consistent={hermit_with_disjoint} (INCONSISTENT — clash caught!)")

    metrics["part_f"] = {
        "rdfs_notices_clash": rdfs_notices_clash,
        "hermit_comment_only_consistent": hermit_comment_only,
        "hermit_with_disjoint_consistent": hermit_with_disjoint,
    }
    return lines


def main() -> int:
    metrics: dict = {}
    lines: list[str] = []
    lines.extend(run_part_a_rules(metrics))
    lines.extend(run_part_b_query_vs_mat(metrics))
    lines.extend(run_part_c_traps(metrics))
    lines.extend(run_part_d_shacl_interaction(metrics))
    lines.extend(run_part_e_lists(metrics))
    lines.extend(run_part_f_rdfs_to_owl(metrics))

    report = "\n".join(lines) + "\n"
    (HERE / "run_output.txt").write_text(report, encoding="utf-8")
    (HERE / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
