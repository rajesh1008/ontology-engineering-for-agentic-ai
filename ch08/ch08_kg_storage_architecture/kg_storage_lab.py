#!/usr/bin/env python3
"""Chapter 8 Lab — Graph Storage Internals: Hexastore SPO/POS/OSP Indexing,
Characteristic-Set Join Ordering, Min-Cut vs Hash Sharding, Bitemporal CDC & PG-Schema."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
import networkx as nx

HERE = Path(__file__).resolve().parent


def run_lab() -> dict:
    # 1. Hexastore / triple-store index lookup (SPO, POS, OSP) + cardinality estimation
    triples = [
        ("cust_anita_k", "owns", "FL340-2291"),
        ("cust_anita_k", "city", "Pune"),
        ("cust_vikram_s", "owns", "BM5530-01"),
        ("cust_vikram_s", "city", "Pune"),
        ("FL340-2291", "type", "Refrigerator"),
        ("FL340-2291", "coveredBy", "W-std-2291"),
        ("BM5530-01", "type", "Washer"),
        ("W-std-2291", "status", "in_force"),
    ]
    spo, pos, osp = defaultdict(set), defaultdict(set), defaultdict(set)
    for s, p, o in triples:
        spo[(s, p)].add(o)
        pos[(p, o)].add(s)
        osp[(o, s)].add(p)

    # Query: ?c city "Pune" . ?c owns ?u . ?u coveredBy ?w
    # Cardinality-based join ordering chooses selective pattern (?u coveredBy ?w: 1) before (?c city "Pune": 2)
    card_city_pune = len(pos[("city", "Pune")])
    card_covered = sum(1 for _, p, _ in triples if p == "coveredBy")
    naive_intermediate = card_city_pune * sum(1 for _, p, _ in triples if p == "owns")
    selective_first_intermediate = card_covered

    # 2. Graph partitioning: Hash sharding vs Min-Cut community sharding (cross-shard edge cuts)
    G = nx.Graph()
    pune_nodes = ["cust_anita", "FL340", "W_std", "tech_meera", "ticket_104"]
    mumbai_nodes = ["cust_rohan", "AW7", "W_ext", "tech_ravi", "ticket_205"]
    for i in range(len(pune_nodes) - 1):
        G.add_edge(pune_nodes[i], pune_nodes[i + 1])
    for i in range(len(mumbai_nodes) - 1):
        G.add_edge(mumbai_nodes[i], mumbai_nodes[i + 1])
    G.add_edge("tech_meera", "AW7")  # 1 cross-region bridge edge

    def cut_edges(part_fn) -> int:
        return sum(1 for u, v in G.edges() if part_fn(u) != part_fn(v))

    hash_part = lambda n: int(hashlib.md5(n.encode()).hexdigest(), 16) % 2
    locality_part = lambda n: 0 if n in pune_nodes else 1
    hash_cuts = cut_edges(hash_part)
    locality_cuts = cut_edges(locality_part)

    # 3. Bitemporal CDC event log (valid_time vs recorded_time)
    cdc_log = [
        {"op": "INSERT", "unit": "FL340-2291", "status": "in_force", "valid_from": "2026-05-21", "valid_to": "2027-05-21", "recorded_at": "2026-05-21T09:00Z"},
        {"op": "SUPERSEDE", "unit": "FL340-2291", "status": "revoked", "valid_from": "2026-11-30", "valid_to": "2027-05-21", "recorded_at": "2026-12-03T10:15Z"},
    ]

    def bitemporal_status(as_of_valid: str, as_of_recorded: str) -> str:
        known = [e for e in cdc_log if e["recorded_at"] <= as_of_recorded and e["valid_from"] <= as_of_valid < e["valid_to"]]
        return known[-1]["status"] if known else "unknown"

    st_dec01_known_dec01 = bitemporal_status("2026-12-01", "2026-12-01T12:00Z")
    st_dec01_known_dec04 = bitemporal_status("2026-12-01", "2026-12-04T12:00Z")

    # 4. PG-Schema (ISO GQL / SQL:PGQ property-graph schema validation)
    pg_nodes = [
        {"id": "n1", "labels": {"Appliance"}, "props": {"serial": "FL340-2291", "year": 2026}},
        {"id": "n2", "labels": {"Appliance"}, "props": {"serial": "BAD", "year": "twenty-six"}},
    ]
    pg_valid = [
        n["id"] for n in pg_nodes
        if "Appliance" in n["labels"] and isinstance(n["props"].get("serial"), str)
        and "-" in n["props"]["serial"] and isinstance(n["props"].get("year"), int)
    ]

    return {
        "hexastore_triples": len(triples),
        "join_plan_naive_rows": naive_intermediate,
        "join_plan_selective_rows": selective_first_intermediate,
        "hash_shard_edge_cuts": hash_cuts,
        "locality_shard_edge_cuts": locality_cuts,
        "bitemporal_dec01_as_known_dec01": st_dec01_known_dec01,
        "bitemporal_dec01_as_known_dec04": st_dec01_known_dec04,
        "pg_schema_valid_nodes": pg_valid,
    }


def main() -> None:
    m = run_lab()
    (HERE / "metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    out = "\n".join([
        "=== CHAPTER 8 LAB: GRAPH STORAGE, INDEXING, SHARDING, BITEMPORAL CDC & PG-SCHEMA ===",
        f"  Hexastore (SPO/POS/OSP): triples={m['hexastore_triples']} | join cost naive={m['join_plan_naive_rows']} vs selective-first={m['join_plan_selective_rows']}",
        f"  Sharding edge cuts: hash_sharding={m['hash_shard_edge_cuts']} cuts vs locality_min_cut={m['locality_shard_edge_cuts']} cut",
        f"  Bitemporal CDC on 2026-12-01: as_known_Dec01={m['bitemporal_dec01_as_known_dec01']} | as_known_Dec04={m['bitemporal_dec01_as_known_dec04']}",
        f"  PG-Schema / GQL node validation: valid={m['pg_schema_valid_nodes']} (rejected malformed year/serial)",
    ]) + "\n"
    (HERE / "run_output.txt").write_text(out, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
