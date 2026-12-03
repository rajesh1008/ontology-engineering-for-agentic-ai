#!/usr/bin/env python3
"""Chapter 6 Required Mastery Lab 8: OWL 2 DL vs SHACL (Core, SPARQL, AF Rules) vs ShEx 2.1.
Executes live using ROBOT v1.9.11 (HermiT), pySHACL 0.40.2, rdflib 7.6.0, and pyrudof 0.3.43."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import pyrudof as pr
import pyshacl
import rdflib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JAVA = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java"
ROBOT = str(ROOT / "tools" / "robot" / "robot.jar")

PREFIXES = """
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .
@prefix saf:  <https://example.org/saffron#> .
"""


def hermit_consistent(ttl_text: str) -> bool:
    """Run ROBOT v1.9.11 with HermiT to check OWL 2 DL consistency."""
    with tempfile.TemporaryDirectory() as td:
        inp = Path(td) / "ont.ttl"
        out = Path(td) / "reasoned.ttl"
        inp.write_text(ttl_text, encoding="utf-8")
        res = subprocess.run(
            [JAVA, "-jar", ROBOT, "reason", "--reasoner", "HermiT", "--input", str(inp), "--output", str(out)],
            capture_output=True, text=True,
        )
        return res.returncode == 0


def run_shex(data_ttl: str, shex_text: str, shapemap: str) -> tuple[bool, int]:
    r = pr.Rudof(pr.RudofConfig())
    r.read_data(input=data_ttl, format=pr.RDFFormat.Turtle, base=None, reader_mode=pr.ReaderMode.Lax, merge=False)
    r.read_shex(input=shex_text, format=pr.ShExFormat.ShExC, base=None)
    r.read_shapemap(input=shapemap, format=pr.ShapeMapFormat.Compact)
    rep = r.validate_shex()
    return bool(rep.conforms), len(rep.violations)


def run_part_a() -> dict:
    """Part A: Three-way OWL 2 DL (HermiT) vs SHACL (pySHACL) vs ShEx 2.1 (pyrudof) showdown."""
    owl_tbox = PREFIXES + """
<https://example.org/saffron/lab6> a owl:Ontology .
saf:ServiceTicket a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty saf:concerns ; owl:someValuesFrom saf:Appliance ] .
saf:Appliance a owl:Class .
saf:concerns a owl:ObjectProperty .
saf:status a owl:DatatypeProperty .
saf:probablyEligible a owl:DatatypeProperty .
"""
    # Fixture 1: Missing saf:concerns (violates closed-world completeness, consistent in OWA OWL!)
    fix_missing = PREFIXES + """
saf:ticket_missing a saf:ServiceTicket ;
    saf:status "open" .
"""
    # Fixture 2: Valid fields + hallucinated extra predicate saf:probablyEligible
    fix_extra = PREFIXES + """
saf:FL340-2291 a saf:Appliance ; saf:serialNumber "FL340-2291" .
saf:ticket_extra a saf:ServiceTicket ;
    saf:concerns saf:FL340-2291 ;
    saf:status "open" ;
    saf:probablyEligible true .
"""
    # Fixture 3: Clean valid ticket
    fix_ok = PREFIXES + """
saf:FL340-2291 a saf:Appliance ; saf:serialNumber "FL340-2291" .
saf:ticket_ok a saf:ServiceTicket ;
    saf:concerns saf:FL340-2291 ;
    saf:status "open" .
"""
    shacl_open = PREFIXES + """
saf:TicketOpenShape a sh:NodeShape ;
    sh:targetClass saf:ServiceTicket ;
    sh:property [ sh:path saf:concerns ; sh:class saf:Appliance ; sh:minCount 1 ; sh:maxCount 1 ] ;
    sh:property [ sh:path saf:status ; sh:in ( "open" "scheduled" "resolved" "cancelled" ) ; sh:minCount 1 ; sh:maxCount 1 ] .
"""
    shacl_closed = PREFIXES + """
saf:TicketClosedShape a sh:NodeShape ;
    sh:targetClass saf:ServiceTicket ;
    sh:closed true ;
    sh:ignoredProperties ( rdf:type ) ;
    sh:property [ sh:path saf:concerns ; sh:class saf:Appliance ; sh:minCount 1 ; sh:maxCount 1 ] ;
    sh:property [ sh:path saf:status ; sh:in ( "open" "scheduled" "resolved" "cancelled" ) ; sh:minCount 1 ; sh:maxCount 1 ] .
"""
    shex_closed = """
PREFIX saf: <https://example.org/saffron#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
saf:TicketShape CLOSED {
    a [ saf:ServiceTicket ] ;
    saf:concerns @saf:ApplianceShape ;
    saf:status [ "open" "scheduled" "resolved" "cancelled" ]
}
saf:ApplianceShape CLOSED {
    a [ saf:Appliance ] ;
    saf:serialNumber /^[A-Z0-9]+-[0-9]{4}$/
}
"""

    def shacl_ok(data_ttl: str, shapes_ttl: str) -> bool:
        dg = rdflib.Graph().parse(data=data_ttl, format="turtle")
        sg = rdflib.Graph().parse(data=shapes_ttl, format="turtle")
        conforms, _, _ = pyshacl.validate(dg, shacl_graph=sg)
        return bool(conforms)

    out = {}
    for label, node_id, fix in [
        ("missing_appliance", "saf:ticket_missing", fix_missing),
        ("extra_hallucinated_prop", "saf:ticket_extra", fix_extra),
        ("valid_ticket", "saf:ticket_ok", fix_ok),
    ]:
        owl_c = hermit_consistent(owl_tbox + "\n" + fix.split("sh:   <http://www.w3.org/ns/shacl#> .\n@prefix saf:  <https://example.org/saffron#> .")[-1])
        sh_open = shacl_ok(fix, shacl_open)
        sh_closed = shacl_ok(fix, shacl_closed)
        sx_ok, sx_v = run_shex(fix, shex_closed, f"{node_id}@saf:TicketShape")
        out[label] = {
            "owl_hermit_consistent": owl_c,
            "shacl_open_conforms": sh_open,
            "shacl_closed_conforms": sh_closed,
            "shex_closed_conforms": sx_ok,
        }
    return out


def run_part_b() -> dict:
    """Part B: SHACL Core + SHACL-SPARQL: qualified counts, severity policy, certification join & uniqueness."""
    shapes_ttl = PREFIXES + """
saf:VisitShape a sh:NodeShape ;
    sh:targetClass saf:ServiceVisit ;
    sh:property [
        sh:path saf:assignedTo ;
        sh:nodeKind sh:IRI ;
        sh:qualifiedValueShape [ sh:class saf:CertifiedTech ] ;
        sh:qualifiedMinCount 1 ;
        sh:message "Every assignee must be a staff IRI and at least one must be a CertifiedTech."
    ] ;
    sh:property [
        sh:path saf:notes ;
        sh:maxLength 200 ;
        sh:severity sh:Warning ;
        sh:message "Advisory: visit notes exceed 200 characters."
    ] ;
    sh:sparql [
        sh:message "Assigned technician is not certified for the appliance model." ;
        sh:select '''
            PREFIX saf: <https://example.org/saffron#>
            SELECT $this ?tech ?model WHERE {
                $this saf:assignedTo ?tech ;
                      saf:attends/saf:concerns/saf:ofModel ?model .
                FILTER(isIRI(?tech))
                FILTER NOT EXISTS { ?tech saf:certifiedFor ?model }
            }
        '''
    ] .

saf:UniqueSerialShape a sh:NodeShape ;
    sh:targetClass saf:Appliance ;
    sh:sparql [
        sh:message "Duplicate serial number detected before identity merge." ;
        sh:select '''
            PREFIX saf: <https://example.org/saffron#>
            SELECT $this ?serial WHERE {
                $this saf:serialNumber ?serial .
                ?other a saf:Appliance ; saf:serialNumber ?serial .
                FILTER($this != ?other)
            }
        '''
    ] .
"""
    sg = rdflib.Graph().parse(data=shapes_ttl, format="turtle")

    # Case 1: Literal "Ravi" sneaked alongside certified tech IRI
    d_lit = PREFIXES + """
saf:tech_meera a saf:CertifiedTech ; saf:certifiedFor saf:AquaWave7 .
saf:AW7-0817 a saf:Appliance ; saf:ofModel saf:AquaWave7 ; saf:serialNumber "AW7-0817" .
saf:ticket_102 a saf:ServiceTicket ; saf:concerns saf:AW7-0817 .
saf:visit_lit a saf:ServiceVisit ; saf:attends saf:ticket_102 ; saf:assignedTo saf:tech_meera, "Ravi" .
"""
    c_lit, _, _ = pyshacl.validate(rdflib.Graph().parse(data=d_lit, format="turtle"), shacl_graph=sg)

    # Case 2: Uncertified tech_ravi (IRI) fails SHACL-SPARQL cross-graph join
    d_uncert = PREFIXES + """
saf:tech_ravi a saf:CertifiedTech ; saf:certifiedFor saf:FrostLine340 .
saf:AW7-0817 a saf:Appliance ; saf:ofModel saf:AquaWave7 ; saf:serialNumber "AW7-0817" .
saf:ticket_102 a saf:ServiceTicket ; saf:concerns saf:AW7-0817 .
saf:visit_uncert a saf:ServiceVisit ; saf:attends saf:ticket_102 ; saf:assignedTo saf:tech_ravi .
"""
    c_uncert, _, _ = pyshacl.validate(rdflib.Graph().parse(data=d_uncert, format="turtle"), shacl_graph=sg)

    # Case 3: Warning-only violation (notes > 200 chars): 2017 strict vs allow_warnings=True
    long_note = "x" * 210
    d_warn = PREFIXES + f"""
saf:tech_meera a saf:CertifiedTech ; saf:certifiedFor saf:AquaWave7 .
saf:AW7-0817 a saf:Appliance ; saf:ofModel saf:AquaWave7 ; saf:serialNumber "AW7-0817" .
saf:ticket_102 a saf:ServiceTicket ; saf:concerns saf:AW7-0817 .
saf:visit_warn a saf:ServiceVisit ; saf:attends saf:ticket_102 ; saf:assignedTo saf:tech_meera ; saf:notes "{long_note}" .
"""
    dg_warn = rdflib.Graph().parse(data=d_warn, format="turtle")
    c_warn_strict, _, _ = pyshacl.validate(dg_warn, shacl_graph=sg, allow_warnings=False)
    c_warn_tol, _, _ = pyshacl.validate(dg_warn, shacl_graph=sg, allow_warnings=True)

    # Case 4: Duplicate serial number caught at intake before owl:hasKey merge
    d_dup = PREFIXES + """
saf:unit_a a saf:Appliance ; saf:serialNumber "FL340-2291" .
saf:unit_b a saf:Appliance ; saf:serialNumber "FL340-2291" .
"""
    c_dup, _, _ = pyshacl.validate(rdflib.Graph().parse(data=d_dup, format="turtle"), shacl_graph=sg)

    return {
        "literal_assignee_conforms": bool(c_lit),
        "uncertified_sparql_join_conforms": bool(c_uncert),
        "warning_strict_2017_conforms": bool(c_warn_strict),
        "warning_tolerant_conforms": bool(c_warn_tol),
        "duplicate_serial_conforms": bool(c_dup),
    }


def run_part_c() -> dict:
    """Part C: SHACL-AF Derivation Rules (sh:SPARQLRule + sh:TripleRule) into disposable inferred graph."""
    data_ttl = PREFIXES + """
saf:FL340-2291 a saf:Appliance ; saf:coveredBy saf:w_std_2291 .
saf:w_std_2291 a saf:Warranty ; saf:validFrom "2026-05-21"^^xsd:date ; saf:validUntil "2027-05-21"^^xsd:date .
saf:ticket_104 a saf:ServiceTicket ; saf:concerns saf:FL340-2291 ; saf:visitDate "2026-12-03"^^xsd:date .
"""
    rules_ttl = PREFIXES + """
saf:DispatchRuleShape a sh:NodeShape ;
    sh:targetClass saf:ServiceTicket ;
    sh:rule [
        a sh:SPARQLRule ;
        sh:prefixes [
            sh:declare [ sh:prefix "saf" ; sh:namespace "https://example.org/saffron#"^^xsd:anyURI ]
        ] ;
        sh:construct '''
            PREFIX saf: <https://example.org/saffron#>
            CONSTRUCT { $this saf:eligibilityStatus saf:InWarranty . }
            WHERE {
                $this saf:concerns/saf:coveredBy ?w ;
                      saf:visitDate ?d .
                ?w saf:validFrom ?s ; saf:validUntil ?e .
                FILTER(?d >= ?s && ?d < ?e)
            }
        '''
    ] ;
    sh:rule [
        a sh:TripleRule ;
        sh:subject sh:this ;
        sh:predicate saf:derivedReviewTag ;
        sh:object "auto_checked_2026-12-03"
    ] .
"""
    orig = rdflib.Graph().parse(data=data_ttl, format="turtle")
    working = rdflib.Graph()
    for t in orig:
        working.add(t)
    sg = rdflib.Graph().parse(data=rules_ttl, format="turtle")
    conforms, _, _ = pyshacl.validate(working, shacl_graph=sg, advanced=True, inplace=True)
    # Compute delta = disposable inferred graph (keeping orig untouched!)
    inferred = working - orig
    has_in_warranty = (rdflib.URIRef("https://example.org/saffron#ticket_104"),
                       rdflib.URIRef("https://example.org/saffron#eligibilityStatus"),
                       rdflib.URIRef("https://example.org/saffron#InWarranty")) in inferred
    has_triple_rule = (rdflib.URIRef("https://example.org/saffron#ticket_104"),
                       rdflib.URIRef("https://example.org/saffron#derivedReviewTag"),
                       rdflib.Literal("auto_checked_2026-12-03")) in inferred
    return {
        "conforms": bool(conforms),
        "orig_triples_untouched": len(orig),
        "inferred_delta_triples": len(inferred),
        "sparql_rule_derived_in_warranty": has_in_warranty,
        "triple_rule_derived_tag": has_triple_rule,
    }


def run_part_d() -> dict:
    """Part D: Shared decision-time parity (SHACL-SPARQL vs SPARQL ASK across inside/outside/missing)."""
    as_of = "2026-12-03"
    shacl_win = PREFIXES + f"""
saf:WarrantyWindowShape a sh:NodeShape ;
    sh:targetClass saf:ServiceVisit ;
    sh:property [ sh:path ( saf:attends saf:concerns saf:coveredBy saf:validFrom ) ; sh:minCount 1 ] ;
    sh:property [ sh:path ( saf:attends saf:concerns saf:coveredBy saf:validUntil ) ; sh:minCount 1 ] ;
    sh:sparql [
        sh:message "Visit date falls outside half-open warranty interval [validFrom, validUntil)." ;
        sh:select '''
            PREFIX saf: <https://example.org/saffron#>
            PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
            SELECT $this WHERE {{
                $this saf:attends/saf:concerns/saf:coveredBy ?w .
                ?w saf:validFrom ?s ; saf:validUntil ?e .
                FILTER(!( "{as_of}"^^xsd:date >= ?s && "{as_of}"^^xsd:date < ?e ))
            }}
        '''
    ] .
"""
    ask_q = f"""
PREFIX saf: <https://example.org/saffron#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
ASK {{
    ?v a saf:ServiceVisit ; saf:attends/saf:concerns/saf:coveredBy ?w .
    ?w saf:validFrom ?s ; saf:validUntil ?e .
    FILTER("{as_of}"^^xsd:date >= ?s && "{as_of}"^^xsd:date < ?e)
}}
"""
    sg = rdflib.Graph().parse(data=shacl_win, format="turtle")
    fixtures = {
        "inside_window": PREFIXES + """
saf:w1 saf:validFrom "2026-05-21"^^xsd:date ; saf:validUntil "2027-05-21"^^xsd:date .
saf:a1 saf:coveredBy saf:w1 . saf:t1 saf:concerns saf:a1 . saf:v1 a saf:ServiceVisit ; saf:attends saf:t1 .
""",
        "outside_window": PREFIXES + """
saf:w2 saf:validFrom "2024-05-21"^^xsd:date ; saf:validUntil "2025-05-21"^^xsd:date .
saf:a2 saf:coveredBy saf:w2 . saf:t2 saf:concerns saf:a2 . saf:v2 a saf:ServiceVisit ; saf:attends saf:t2 .
""",
        "missing_end_date": PREFIXES + """
saf:w3 saf:validFrom "2026-05-21"^^xsd:date .
saf:a3 saf:coveredBy saf:w3 . saf:t3 saf:concerns saf:a3 . saf:v3 a saf:ServiceVisit ; saf:attends saf:t3 .
""",
    }
    res = {}
    for name, ttl in fixtures.items():
        dg = rdflib.Graph().parse(data=ttl, format="turtle")
        sh_ok, _, _ = pyshacl.validate(dg, shacl_graph=sg)
        ask_ok = bool(dg.query(ask_q).askAnswer)
        res[name] = {"shacl_conforms": bool(sh_ok), "sparql_ask": ask_ok, "parity_match": bool(sh_ok) == ask_ok}
    return res


def main() -> None:
    a = run_part_a()
    b = run_part_b()
    c = run_part_c()
    d = run_part_d()

    metrics = {"part_a_owl_shacl_shex": a, "part_b_shacl_core_sparql": b, "part_c_shacl_af_rules": c, "part_d_as_of_parity": d}
    (HERE / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "=== PART A: THREE-WAY SHOWDOWN — OWL 2 DL (HermiT) vs SHACL (pySHACL) vs ShEx 2.1 (pyrudof) ===",
        f"  missing_appliance       | OWL_HermiT={a['missing_appliance']['owl_hermit_consistent']} | SHACL_open={a['missing_appliance']['shacl_open_conforms']} | SHACL_closed={a['missing_appliance']['shacl_closed_conforms']} | ShEx_CLOSED={a['missing_appliance']['shex_closed_conforms']}",
        f"  extra_hallucinated_prop | OWL_HermiT={a['extra_hallucinated_prop']['owl_hermit_consistent']} | SHACL_open={a['extra_hallucinated_prop']['shacl_open_conforms']} | SHACL_closed={a['extra_hallucinated_prop']['shacl_closed_conforms']} | ShEx_CLOSED={a['extra_hallucinated_prop']['shex_closed_conforms']}",
        f"  valid_ticket            | OWL_HermiT={a['valid_ticket']['owl_hermit_consistent']} | SHACL_open={a['valid_ticket']['shacl_open_conforms']} | SHACL_closed={a['valid_ticket']['shacl_closed_conforms']} | ShEx_CLOSED={a['valid_ticket']['shex_closed_conforms']}",
        "",
        "=== PART B: SHACL CORE + SHACL-SPARQL GUARDRAILS (pySHACL 0.40.2) ===",
        f"  literal 'Ravi' alongside CertifiedTech IRI conforms = {b['literal_assignee_conforms']}",
        f"  uncertified tech_ravi SPARQL join conforms          = {b['uncertified_sparql_join_conforms']}",
        f"  sh:Warning strict (2017) conforms={b['warning_strict_2017_conforms']} | allow_warnings=True conforms={b['warning_tolerant_conforms']}",
        f"  duplicate serialNumber before owl:hasKey conforms   = {b['duplicate_serial_conforms']}",
        "",
        "=== PART C: SHACL-AF DERIVATION RULES -> DISPOSABLE INFERRED GRAPH ===",
        f"  conforms={c['conforms']} | orig_triples={c['orig_triples_untouched']} | inferred_delta={c['inferred_delta_triples']} | SPARQLRule(InWarranty)={c['sparql_rule_derived_in_warranty']} | TripleRule(tag)={c['triple_rule_derived_tag']}",
        "",
        "=== PART D: SHARED AS-OF DECISION TIME PARITY (2026-12-03: SHACL-SPARQL vs SPARQL ASK) ===",
        f"  inside_window    | SHACL={d['inside_window']['shacl_conforms']}  | ASK={d['inside_window']['sparql_ask']}  | parity={d['inside_window']['parity_match']}",
        f"  outside_window   | SHACL={d['outside_window']['shacl_conforms']} | ASK={d['outside_window']['sparql_ask']} | parity={d['outside_window']['parity_match']}",
        f"  missing_end_date | SHACL={d['missing_end_date']['shacl_conforms']} | ASK={d['missing_end_date']['sparql_ask']} | parity={d['missing_end_date']['parity_match']}",
    ]
    out_txt = "\n".join(lines) + "\n"
    (HERE / "run_output.txt").write_text(out_txt, encoding="utf-8")
    print(out_txt, end="")


if __name__ == "__main__":
    main()
