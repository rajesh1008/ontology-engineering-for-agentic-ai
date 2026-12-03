from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]


def test_rdf12_rdfc_jsonld_sd_lab() -> None:
    res = subprocess.run(
        [sys.executable, str(LAB / "rdf12_rdfc_jsonld_sd_lab.py")],
        check=True, capture_output=True, text=True,
    )
    assert "PART A: W3C RDFC-1.0 CANONICALISATION" in res.stdout
    m = json.loads((LAB / "metrics.json").read_text(encoding="utf-8"))
    assert m["part_a_rdfc10"]["rdfc10_equal_isomorphic"] is True
    assert m["part_a_rdfc10"]["rdfc10_differs_on_tamper"] is True
    assert m["part_a_rdfc10"]["urdna2015_equal_isomorphic"] is True
    assert m["part_b_jsonld11"]["ticket_status_iri"].endswith("#ticketStatus")
    assert m["part_b_jsonld11"]["warranty_status_iri"].endswith("#warrantyStatus")
    assert m["part_b_jsonld11"]["protected_override_blocked"] is True
    assert m["part_b_jsonld11"]["framed_roundtrip_isomorphic"] is True
    assert m["part_c_rdf12"]["asserted_anita_k"] is True
    assert m["part_c_rdf12"]["asserted_anita_p"] is False
    assert len(m["part_c_rdf12"]["reifiers"]) == 3
    assert m["part_c_rdf12"]["rtl_dir_lang_preserved"] is True
    assert m["part_c_rdf12"]["rdflib_version_directive_rejected"] is True
    assert m["part_d_served_sd_void_dcat"]["http_status"] == 200
    assert m["part_d_served_sd_void_dcat"]["dual_parser_count_match"] is True
    assert m["part_d_served_sd_void_dcat"]["sum_matches_dataset_total"] is True
