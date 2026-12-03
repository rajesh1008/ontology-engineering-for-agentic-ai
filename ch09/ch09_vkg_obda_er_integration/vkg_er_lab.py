#!/usr/bin/env python3
"""Chapter 9 Required Mastery Lab 5 — Virtual Knowledge Graphs (R2RML/RML/YARRRML/OBDA),
GAV/LAV/GLAV Data Integration, Scale Entity Resolution (Blocking + Silk/LIMES-style rules),
Truth Discovery (EM Source Reliability) & Wikidata/Wikibase Statement Model."""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path
import rdflib

HERE = Path(__file__).resolve().parent


def jaro_winkler_approx(a: str, b: str) -> float:
    sa, sb = set(a.lower().split()), set(b.lower().split())
    if not sa or not sb:
        return 0.0
    return round(len(sa & sb) / len(sa | sb), 3)


def run_lab() -> dict:
    # 1. R2RML / RML Virtual Knowledge Graph over SQLite (PostgreSQL-compatible SQL) + CSV data lake
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE units(serial TEXT PRIMARY KEY, model TEXT, customer_id TEXT);
        CREATE TABLE warranties(wid TEXT PRIMARY KEY, unit_serial TEXT, valid_until TEXT);
        INSERT INTO units VALUES ('FL340-2291', 'FrostLine340', 'cust_anita_k');
        INSERT INTO units VALUES ('AW7-0817', 'AquaWave7', 'cust_vikram_s');
        INSERT INTO warranties VALUES ('W-std-2291', 'FL340-2291', '2027-05-21');
    """)
    # Virtual SPARQL-to-SQL pushdown query: active warranties for FrostLine340
    sql_pushed = """
        SELECT u.serial, w.wid, w.valid_until
        FROM units u JOIN warranties w ON u.serial = w.unit_serial
        WHERE u.model = 'FrostLine340' AND w.valid_until >= '2026-12-03'
    """
    vkg_rows = conn.execute(sql_pushed).fetchall()
    # Materialise RML/YARRRML triples from heterogeneous CSV + SQL
    csv_lake = "serial,warehouse_city\nFL340-2291,Pune\nAW7-0817,Mumbai\n"
    g = rdflib.Graph()
    SAF = rdflib.Namespace("https://example.org/saffron#")
    for serial, model, cid in conn.execute("SELECT serial, model, customer_id FROM units"):
        g.add((SAF[serial], rdflib.RDF.type, SAF.Appliance))
        g.add((SAF[serial], SAF.ofModel, SAF[model]))
        g.add((SAF[cid], SAF.owns, SAF[serial]))
    for row in csv.DictReader(io.StringIO(csv_lake)):
        g.add((SAF[row["serial"]], SAF.stockedIn, rdflib.Literal(row["warehouse_city"])))
    conn.close()

    # 2. Entity Resolution at scale: Blocking (by city + phone suffix) + Link Discovery (Silk/LIMES-style)
    records = [
        {"id": "crm_1", "name": "Anita Kulkarni", "city": "Pune", "phone4": "4821"},
        {"id": "svc_9", "name": "Anita K. Kulkarni", "city": "Pune", "phone4": "4821"},
        {"id": "crm_2", "name": "Anita Patel", "city": "Pune", "phone4": "9012"},
        {"id": "svc_4", "name": "Vikram Shah", "city": "Mumbai", "phone4": "3310"},
    ]
    all_pairs = len(records) * (len(records) - 1) // 2
    blocks: dict[tuple[str, str], list[dict]] = {}
    for r in records:
        blocks.setdefault((r["city"], r["phone4"]), []).append(r)
    candidate_pairs = []
    matches = []
    for grp in blocks.values():
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                a, b = grp[i], grp[j]
                candidate_pairs.append((a["id"], b["id"]))
                score = jaro_winkler_approx(a["name"], b["name"])
                if score >= 0.6:
                    matches.append({"pair": [a["id"], b["id"]], "score": score, "decision": "MATCH"})

    # 3. Truth Discovery & Source Reliability EM (Iterative Expectation-Maximisation)
    # 3 sources make claims over 3 appliances; s_erp & s_iot agree on truth while s_legacy is noisy
    claims = {
        "u1": {"s_erp": "Pune", "s_iot": "Pune", "s_legacy": "Delhi"},
        "u2": {"s_erp": "Mumbai", "s_iot": "Mumbai", "s_legacy": "Mumbai"},
        "u3": {"s_erp": "Bengaluru", "s_iot": "Bengaluru", "s_legacy": "Chennai"},
    }
    rel = {"s_erp": 0.7, "s_iot": 0.7, "s_legacy": 0.7}
    truth = {}
    for _ in range(5):
        for ent, sc in claims.items():
            votes: dict[str, float] = {}
            for src, val in sc.items():
                votes[val] = votes.get(val, 0.0) + rel[src]
            truth[ent] = max(votes.items(), key=lambda x: x[1])[0]
        for src in rel:
            agree = sum(1 for ent, sc in claims.items() if sc[src] == truth[ent])
            rel[src] = round((agree + 0.5) / (len(claims) + 1.0), 3)

    # 4. Wikidata / Wikibase statement model (Q-item, P-property, rank, qualifier, reference)
    wikibase_stmt = {
        "entity": "Q42001", "property": "P108", "value": "Q9001",
        "rank": "preferred", "qualifiers": {"P580": "2026-05-21"}, "references": ["S_warranty_ledger_2026"],
    }

    return {
        "vkg_pushed_rows": [list(r) for r in vkg_rows],
        "rml_materialised_triples": len(g),
        "er_all_pairs": all_pairs,
        "er_blocked_candidates": len(candidate_pairs),
        "er_matches": matches,
        "truth_discovery_reliability": rel,
        "truth_discovery_u1": truth["u1"],
        "wikibase_rank": wikibase_stmt["rank"],
    }


def main() -> None:
    m = run_lab()
    (HERE / "metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    out = "\n".join([
        "=== CHAPTER 9 REQUIRED LAB 5: VKG/OBDA, R2RML/RML, ENTITY RESOLUTION & TRUTH DISCOVERY ===",
        f"  VKG SQL pushdown rows={m['vkg_pushed_rows']} | RML/SQL+CSV materialised triples={m['rml_materialised_triples']}",
        f"  Entity resolution: all_pairs={m['er_all_pairs']} -> blocked_candidates={m['er_blocked_candidates']} | matches={m['er_matches']}",
        f"  Truth Discovery EM reliability={m['truth_discovery_reliability']} | resolved u1={m['truth_discovery_u1']}",
        f"  Wikibase statement model: Q42001/P108 rank={m['wikibase_rank']} (qualifiers + references preserved)",
    ]) + "\n"
    (HERE / "run_output.txt").write_text(out, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
