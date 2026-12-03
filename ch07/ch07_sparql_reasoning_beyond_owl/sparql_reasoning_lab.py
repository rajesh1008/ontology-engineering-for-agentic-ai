#!/usr/bin/env python3
"""Chapter 7 Powerhouse Mastery Lab — SPARQL 1.2, Federation Pushdown, OBDA/DL-Lite_R
FO-Rewriting, clingo ASP (Default/Defeasible/Datalog/Deontic), Abduction, DRed + Provenance
Semiring, RSP-QL Stream Windowing, Belnap Paraconsistent Logic & Multi-Engine Benchmark."""
from __future__ import annotations

import http.server
import json
import sqlite3
import subprocess
import tempfile
import threading
import urllib.parse
import urllib.request
from pathlib import Path

import clingo
import owlrl
import pyoxigraph as ox
import pyshacl
import rdflib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JAVA = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java"
ROBOT = str(ROOT / "tools" / "robot" / "robot.jar")


def run_part_a() -> dict:
    """Part A: W3C SPARQL 1.2 (pyoxigraph) + Live HTTP Federated Pushdown + SPARQL Update."""
    ttl12 = """
VERSION "1.2"
PREFIX saf:  <https://example.org/saffron#>
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

saf:FL340-2291 saf:label "ثلاجة فرست لاين"@ar--rtl .
saf:FL340-2291 saf:coveredBy saf:w_std_2291 ~ saf:ev_701 {| prov:wasDerivedFrom saf:ledger_2026 |} .
""".strip()
    st = ox.Store()
    st.load(ttl12.encode("utf-8"), ox.RdfFormat.TURTLE)
    # SPARQL 1.2 query using triple term + LANGDIR
    rows12 = list(st.query("""
        VERSION "1.2"
        PREFIX saf:  <https://example.org/saffron#>
        PREFIX prov: <http://www.w3.org/ns/prov#>
        PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        SELECT ?u ?w ?src (LANGDIR(?lbl) AS ?dir) WHERE {
            ?r rdf:reifies <<( ?u saf:coveredBy ?w )>> ;
               prov:wasDerivedFrom ?src .
            ?u saf:label ?lbl .
        }
    """))
    sp12_dir = rows12[0]["dir"].value
    sp12_src = rows12[0]["src"].value.split("#")[-1]

    # Transactional SPARQL 1.1/1.2 Update (DELETE/INSERT)
    st.update("""
        PREFIX saf: <https://example.org/saffron#>
        INSERT DATA { saf:ticket_701 saf:status "open" . } ;
        DELETE { saf:ticket_701 saf:status "open" }
        INSERT { saf:ticket_701 saf:status "scheduled" }
        WHERE  { saf:ticket_701 saf:status "open" }
    """)
    upd_status = list(st.query("PREFIX saf: <https://example.org/saffron#> SELECT ?s WHERE { saf:ticket_701 saf:status ?s }"))[0]["s"].value

    # Live ephemeral federated SPARQL endpoint demonstrating filter pushdown vs pull-all
    partner_rows = [{"unit": f"FL340-{1000+i}", "tier": "extended" if i == 291 else "standard"} for i in range(500)]
    partner_rows[291]["unit"] = "FL340-2291"
    partner_rows[10]["unit"] = "AW7-0817"

    class FedHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            q = qs.get("query", [""])[0]
            if "FL340-2291" in q or "AW7-0817" in q:
                out = [r for r in partner_rows if r["unit"] in q]
            else:
                out = partner_rows
            payload = json.dumps({"results": {"bindings": out}}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/sparql-results+json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FedHandler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        q_naive = urllib.parse.urlencode({"query": "SELECT ?u ?t WHERE { ?u :tier ?t }"})
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/sparql?{q_naive}", timeout=5) as r:
            naive_n = len(json.loads(r.read())["results"]["bindings"])
        q_push = urllib.parse.urlencode({"query": "SELECT ?u ?t WHERE { VALUES ?u { <FL340-2291> <AW7-0817> } ?u :tier ?t }"})
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/sparql?{q_push}", timeout=5) as r:
            push_n = len(json.loads(r.read())["results"]["bindings"])
    finally:
        srv.shutdown()
        srv.server_close()

    return {
        "sparql12_triple_term_source": sp12_src,
        "sparql12_langdir": sp12_dir,
        "sparql_update_status": upd_status,
        "fed_naive_rows": naive_n,
        "fed_pushdown_rows": push_n,
        "pushdown_reduction_pct": round(100.0 * (1 - push_n / naive_n), 1),
    }


def run_part_b() -> dict:
    """Part B: DL-Lite_R / OWL 2 QL OBDA First-Order Query Rewriting -> SQLite UNION."""
    # TBox: Refrigerator ⊑ Appliance, Washer ⊑ Appliance, ∃hasCompressor ⊑ Refrigerator
    tbox_rules = [
        ("Appliance", "Refrigerator"),
        ("Appliance", "Washer"),
        ("Refrigerator", "∃hasCompressor"),
    ]
    # PerfectRef backward expansion of CQ q(x) :- Appliance(x)
    ucq = {"Appliance"}
    changed = True
    while changed:
        changed = False
        for head, body in tbox_rules:
            if head in ucq and body not in ucq:
                ucq.add(body)
                changed = True

    # R2RML-like table mapping for leaf relational tables
    mapping = {
        "Refrigerator": "SELECT unit_id FROM refrigerators",
        "Washer": "SELECT unit_id FROM washers",
        "∃hasCompressor": "SELECT unit_id FROM compressor_parts",
    }
    sql_branches = [mapping[atom] for atom in sorted(ucq) if atom in mapping]
    rewritten_sql = " UNION ".join(sql_branches) + " ORDER BY 1"

    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE refrigerators(unit_id TEXT);
        CREATE TABLE washers(unit_id TEXT);
        CREATE TABLE compressor_parts(unit_id TEXT, part_code TEXT);
        INSERT INTO refrigerators VALUES ('FL340-2291');
        INSERT INTO washers VALUES ('AW7-0817');
        INSERT INTO compressor_parts VALUES ('FL500-9901', 'CMP-88');
    """)
    answers = [row[0] for row in conn.execute(rewritten_sql).fetchall()]
    conn.close()
    return {
        "expanded_ucq_atoms": sorted(ucq),
        "sql_branches": len(sql_branches),
        "certain_answers": answers,
        "zero_rdf_materialisation": True,
    }


def run_part_c() -> dict:
    """Part C: Potassco clingo 5.8.3 ASP — Default/Defeasible, Stratified Datalog & Deontic CTD."""
    program = """
    % 1. Non-monotonic default warranty coverage with revocation override
    has_warranty(fl340_2291).
    has_warranty(aw7_0817).
    revoked(aw7_0817).
    covered(U) :- has_warranty(U), not revoked(U), not -covered(U).
    -covered(U) :- revoked(U).

    % 2. Stratified recursive Datalog: bill-of-materials part_of transitive closure
    direct_part(valve_511, compressor_9).
    direct_part(compressor_9, fl340_2291).
    part_of(X, Y) :- direct_part(X, Y).
    part_of(X, Z) :- direct_part(X, Y), part_of(Y, Z).

    % 3. Contrary-to-Duty (CTD) Deontic obligations (Chisholm-safe)
    safety_ticket(t_901).
    violated(dispatch_24h, t_901).
    obligated(dispatch_24h, T) :- safety_ticket(T).
    obligated(escalate_supervisor, T) :- obligated(dispatch_24h, T), violated(dispatch_24h, T).
    """
    ctl = clingo.Control()
    ctl.add("base", [], program)
    ctl.ground([("base", [])])
    atoms: list[str] = []
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            atoms = sorted(str(a) for a in model.symbols(shown=True))
            break
    return {
        "clingo_version": clingo.__version__,
        "covered_fl340": "covered(fl340_2291)" in atoms,
        "covered_aw7_retracted": "covered(aw7_0817)" not in atoms and "-covered(aw7_0817)" in atoms,
        "recursive_valve_in_fl340": "part_of(valve_511,fl340_2291)" in atoms,
        "ctd_escalation_obligated": "obligated(escalate_supervisor,t_901)" in atoms,
    }


def run_part_d() -> dict:
    """Part D: Deductive vs Abductive vs Inductive + Autoepistemic K / Local Closed-World."""
    # Abductive diagnosis: explain observed symptom F12 (warm_fridge) by minimum-cost cause
    causal_kb = {
        "clogged_evap_coil": ({"warm_fridge", "frost_buildup"}, 1),
        "failed_compressor": ({"warm_fridge", "high_current"}, 2),
        "worn_door_seal": ({"warm_fridge"}, 1),
    }
    observed = {"warm_fridge", "frost_buildup"}
    abductive_ranked = sorted(
        [(cause, cost) for cause, (effs, cost) in causal_kb.items() if observed.issubset(effs)],
        key=lambda x: x[1],
    )
    # Autoepistemic K operator over closed certification predicate
    certified_db = {("tech_meera", "AquaWave7"), ("tech_ravi", "FrostLine340")}
    closed_predicates = {"certifiedFor"}

    def eval_epistemic(pred: str, pair: tuple[str, str]) -> str:
        if pair in certified_db:
            return "K_TRUE"
        return "LCW_FALSE" if pred in closed_predicates else "OWA_UNKNOWN"

    return {
        "abductive_best_explanation": abductive_ranked[0][0],
        "epistemic_meera_aw7": eval_epistemic("certifiedFor", ("tech_meera", "AquaWave7")),
        "epistemic_ravi_aw7_lcw": eval_epistemic("certifiedFor", ("tech_ravi", "AquaWave7")),
        "epistemic_open_pred": eval_epistemic("hasPrivateNote", ("tech_ravi", "note_1")),
    }


def run_part_e() -> dict:
    """Part E: Incremental Reasoning (DRed: Delete-and-Rederive) + Provenance Semiring."""
    base_facts = {"safety_alert", "active_warranty", "vip_contract"}
    # Rules deriving priority_case: (safety_alert AND active_warranty) OR (vip_contract)
    rules = [
        ("r1", {"safety_alert", "active_warranty"}, "priority_case"),
        ("r2", {"vip_contract"}, "priority_case"),
    ]

    def provenance_poly(facts: set[str], target: str) -> list[str]:
        terms = []
        for _, body, head in rules:
            if head == target and body.issubset(facts):
                terms.append("*".join(sorted(body)))
        return terms

    p0 = " + ".join(provenance_poly(base_facts, "priority_case"))
    # DRed Step 1: Delete 'safety_alert' -> over-delete priority_case -> rederive via r2 (vip_contract)
    facts1 = base_facts - {"safety_alert"}
    poly1 = provenance_poly(facts1, "priority_case")
    # DRed Step 2: Also delete 'vip_contract' -> no support remains -> cleanly retracted
    facts2 = facts1 - {"vip_contract"}
    poly2 = provenance_poly(facts2, "priority_case")
    return {
        "initial_semiring_poly": p0,
        "after_delete_safety_rederived": len(poly1) > 0,
        "after_delete_safety_poly": " + ".join(poly1),
        "after_delete_vip_retracted": len(poly2) == 0,
    }


def run_part_f() -> dict:
    """Part F: RSP-QL Sliding Window Stream Reasoning + Belnap 4-Valued Paraconsistent Logic."""
    # Stream of (minute_offset, temp_c) readings; 15-min window triggers alert if >= 3 readings > 8.0 C
    stream = [(0, 4.1), (3, 9.2), (7, 4.3), (20, 8.6), (25, 9.1), (30, 9.8)]
    window_min = 15
    alerts = []
    for t_now, _ in stream:
        win = [val for ts, val in stream if t_now - window_min <= ts <= t_now and val > 8.0]
        if len(win) >= 3:
            alerts.append({"minute": t_now, "hot_count": len(win)})

    # Belnap 4-valued truth lattice: {} = Unknown, {'T'} = True, {'F'} = False, {'T','F'} = Both
    evidence = {
        "evap_fault": {"T", "F"},   # sensor_a says True, sensor_b says False -> contradictory!
        "billing_valid": {"T"},     # unrelated fact must NOT explode!
        "spare_in_stock": set(),    # unknown
    }

    def belnap_label(s: set[str]) -> str:
        if s == {"T", "F"}:
            return "BOTH_CONTRADICTORY"
        if s == {"T"}:
            return "TRUE"
        if s == {"F"}:
            return "FALSE"
        return "UNKNOWN"

    return {
        "stream_alerts": alerts,
        "belnap_evap_fault": belnap_label(evidence["evap_fault"]),
        "belnap_billing_isolated": belnap_label(evidence["billing_valid"]),
        "belnap_spare_unknown": belnap_label(evidence["spare_in_stock"]),
    }


def run_part_g() -> dict:
    """Part G: Multi-Engine Comparison (ROBOT HermiT vs ROBOT ELK vs OWL-RL) on Saffron TBox."""
    ont = """
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix saf:  <https://example.org/saffron#> .
<https://example.org/saffron/bench7> a owl:Ontology .
saf:Appliance a owl:Class .
saf:Refrigerator a owl:Class ; rdfs:subClassOf saf:Appliance .
saf:owns a owl:ObjectProperty ; owl:inverseOf saf:ownedBy .
saf:ownedBy a owl:ObjectProperty .
saf:cust_anita_k saf:owns saf:FL340-2291 .
saf:FL340-2291 a saf:Refrigerator .
""".strip()

    def robot_check(reasoner: str) -> dict:
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "in.ttl"
            out = Path(td) / "out.ttl"
            inp.write_text(ont, encoding="utf-8")
            subprocess.run(
                [JAVA, "-jar", ROBOT, "reason", "--reasoner", reasoner,
                 "--axiom-generators", "SubClass ClassAssertion PropertyAssertion",
                 "--include-indirect", "true",
                 "--input", str(inp), "--output", str(out)],
                check=True, capture_output=True, text=True,
            )
            g = rdflib.Graph().parse(out, format="turtle")
            saf = rdflib.Namespace("https://example.org/saffron#")
            return {
                "is_appliance": (saf["FL340-2291"], rdflib.RDF.type, saf["Appliance"]) in g,
                "has_inverse_ownedBy": (saf["FL340-2291"], saf["ownedBy"], saf["cust_anita_k"]) in g,
            }

    g_rl = rdflib.Graph().parse(data=ont, format="turtle")
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g_rl)
    saf = rdflib.Namespace("https://example.org/saffron#")
    rl_res = {
        "is_appliance": (saf["FL340-2291"], rdflib.RDF.type, saf["Appliance"]) in g_rl,
        "has_inverse_ownedBy": (saf["FL340-2291"], saf["ownedBy"], saf["cust_anita_k"]) in g_rl,
    }
    return {
        "HermiT": robot_check("HermiT"),
        "ELK": robot_check("ELK"),
        "OWL_RL": rl_res,
    }


def main() -> None:
    a, b, c, d, e, f, g = run_part_a(), run_part_b(), run_part_c(), run_part_d(), run_part_e(), run_part_f(), run_part_g()
    metrics = {
        "part_a_sparql12_fed": a, "part_b_obda_dllite": b, "part_c_clingo_asp": c,
        "part_d_abduction_lcw": d, "part_e_dred_semiring": e, "part_f_stream_belnap": f,
        "part_g_multi_engine": g,
    }
    (HERE / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "=== PART A: W3C SPARQL 1.2 + FEDERATED SERVICE PUSHDOWN + UPDATE ===",
        f"  SPARQL 1.2 triple-term source={a['sparql12_triple_term_source']} | LANGDIR={a['sparql12_langdir']} | Update status={a['sparql_update_status']}",
        f"  Federated SERVICE: naive={a['fed_naive_rows']} rows vs pushdown={a['fed_pushdown_rows']} rows ({a['pushdown_reduction_pct']}% reduction)",
        "",
        "=== PART B: OBDA / DL-Lite_R FO-QUERY REWRITING -> SQLite UNION ===",
        f"  Expanded UCQ atoms={b['expanded_ucq_atoms']} ({b['sql_branches']} SQL branches) -> certain_answers={b['certain_answers']}",
        "",
        f"=== PART C: POTASSCO clingo {c['clingo_version']} ASP (DEFAULT, DATALOG, CTD DEONTIC) ===",
        f"  default covered(fl340)={c['covered_fl340']} | non-monotonic retract(aw7)={c['covered_aw7_retracted']} | Datalog part_of={c['recursive_valve_in_fl340']} | CTD escalate={c['ctd_escalation_obligated']}",
        "",
        "=== PART D: ABDUCTIVE DIAGNOSIS & AUTOEPISTEMIC / LOCAL CLOSED-WORLD ===",
        f"  abductive_best={d['abductive_best_explanation']} | K(meera,aw7)={d['epistemic_meera_aw7']} | LCW(ravi,aw7)={d['epistemic_ravi_aw7_lcw']} | OWA(open)={d['epistemic_open_pred']}",
        "",
        "=== PART E: INCREMENTAL DRed + PROVENANCE SEMIRING (K, +, *) ===",
        f"  initial poly='{e['initial_semiring_poly']}' -> del safety_alert: rederived={e['after_delete_safety_rederived']} ('{e['after_delete_safety_poly']}') -> del vip: retracted={e['after_delete_vip_retracted']}",
        "",
        "=== PART F: RSP-QL SLIDING WINDOW STREAM & BELNAP 4-VALUED PARACONSISTENCY ===",
        f"  15-min window alerts={f['stream_alerts']} | Belnap: evap_fault={f['belnap_evap_fault']}, billing_valid={f['belnap_billing_isolated']} (no explosion!)",
        "",
        "=== PART G: MULTI-ENGINE SHOWDOWN (HermiT vs ELK vs OWL-RL) ===",
        f"  HermiT: appliance={g['HermiT']['is_appliance']}, inverse={g['HermiT']['has_inverse_ownedBy']} | ELK: appliance={g['ELK']['is_appliance']}, inverse={g['ELK']['has_inverse_ownedBy']} | OWL-RL: appliance={g['OWL_RL']['is_appliance']}, inverse={g['OWL_RL']['has_inverse_ownedBy']}",
    ]
    out_txt = "\n".join(lines) + "\n"
    (HERE / "run_output.txt").write_text(out_txt, encoding="utf-8")
    print(out_txt, end="")


if __name__ == "__main__":
    main()
