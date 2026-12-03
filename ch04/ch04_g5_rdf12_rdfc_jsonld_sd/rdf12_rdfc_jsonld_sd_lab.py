#!/usr/bin/env python3
"""Chapter 4 Gap-Fill G5 Lab:
  Part A: W3C RDFC-1.0 Canonicalisation (pyoxigraph 0.5.13 RDFC_1_0 + pyld 3.3.0 URDNA2015)
  Part B: W3C JSON-LD 1.1 Scoped Contexts, @protected Terms & Framing (pyld 3.3.0)
  Part C: W3C RDF 1.2 Triple Terms, rdf:reifies, Directional Language Tags & SPARQL 1.2
          (pyoxigraph 0.5.13 vs rdflib 7.6.0 version-announcement fail-early check)
  Part D: Live HTTP-Served VoID + SPARQL Service Description + DCAT 3 (dual-parser check)
"""
from __future__ import annotations

import hashlib
import http.server
import json
import threading
import urllib.request
from pathlib import Path

import pyoxigraph as ox
import rdflib
from pyld import jsonld

HERE = Path(__file__).resolve().parent
SAF = "https://example.org/saffron#"


def run_part_a() -> dict:
    """Part A: W3C RDFC-1.0 deterministic canonicalisation across relabelled blank nodes."""
    nq_a = """
_:b1 <https://example.org/saffron#duration> _:b2 .
_:b2 <http://qudt.org/schema/qudt/numericValue> "90"^^<http://www.w3.org/2001/XMLSchema#integer> .
_:b2 <http://qudt.org/schema/qudt/unit> <http://qudt.org/vocab/unit/MIN> .
<https://example.org/saffron#visit_301> <https://example.org/saffron#record> _:b1 .
""".strip()

    nq_b = """
<https://example.org/saffron#visit_301> <https://example.org/saffron#record> _:x99 .
_:y42 <http://qudt.org/schema/qudt/unit> <http://qudt.org/vocab/unit/MIN> .
_:x99 <https://example.org/saffron#duration> _:y42 .
_:y42 <http://qudt.org/schema/qudt/numericValue> "90"^^<http://www.w3.org/2001/XMLSchema#integer> .
""".strip()

    nq_tampered = nq_b.replace('"90"', '"95"')

    def rdfc10_hash(nquads: str) -> tuple[str, list[str]]:
        ds = ox.Dataset()
        for q in ox.parse(nquads.encode("utf-8"), format=ox.RdfFormat.N_QUADS):
            ds.add(q)
        ds.canonicalize(ox.CanonicalizationAlgorithm.RDFC_1_0)
        lines = sorted(f"{q} ." for q in ds)
        canon = "\n".join(lines) + "\n"
        return hashlib.sha256(canon.encode("utf-8")).hexdigest(), lines

    h_a, lines_a = rdfc10_hash(nq_a)
    h_b, lines_b = rdfc10_hash(nq_b)
    h_t, _ = rdfc10_hash(nq_tampered)

    # Cross-check with pyld URDNA2015 on the same JSON-LD document
    doc_a = {
        "@context": {"saf": SAF, "qudt": "http://qudt.org/schema/qudt/", "unit": "http://qudt.org/vocab/unit/"},
        "@id": "saf:visit_301",
        "saf:record": {
            "@id": "_:b1",
            "saf:duration": {"@id": "_:b2", "qudt:numericValue": 90, "qudt:unit": {"@id": "unit:MIN"}},
        },
    }
    doc_b = {
        "@context": {"saf": SAF, "qudt": "http://qudt.org/schema/qudt/", "unit": "http://qudt.org/vocab/unit/"},
        "@id": "saf:visit_301",
        "saf:record": {
            "@id": "_:x99",
            "saf:duration": {"@id": "_:y42", "qudt:numericValue": 90, "qudt:unit": {"@id": "unit:MIN"}},
        },
    }
    u_a = jsonld.normalize(doc_a, {"algorithm": "URDNA2015", "format": "application/n-quads"})
    u_b = jsonld.normalize(doc_b, {"algorithm": "URDNA2015", "format": "application/n-quads"})

    return {
        "rdfc10_equal_isomorphic": h_a == h_b and lines_a == lines_b,
        "rdfc10_differs_on_tamper": h_a != h_t,
        "rdfc10_sha256_prefix": h_a[:16],
        "rdfc10_tamper_prefix": h_t[:16],
        "urdna2015_equal_isomorphic": u_a == u_b,
        "canonical_quads": len(lines_a),
    }


def run_part_b() -> dict:
    """Part B: JSON-LD 1.1 scoped contexts, @protected term guards and framing."""
    scoped_ctx = {
        "@version": 1.1,
        "saf": SAF,
        "ServiceTicket": {
            "@id": "saf:ServiceTicket",
            "@context": {"status": "saf:ticketStatus"},
        },
        "Warranty": {
            "@id": "saf:Warranty",
            "@context": {"status": "saf:warrantyStatus"},
        },
        "owns": {"@id": "saf:owns", "@type": "@id", "@protected": True},
        "name": {"@id": "saf:name", "@protected": True},
        "coveredBy": {"@id": "saf:coveredBy", "@type": "@id"},
    }
    scoped_doc = {
        "@context": scoped_ctx,
        "@graph": [
            {"@id": "saf:ticket_104", "@type": "ServiceTicket", "status": "open"},
            {"@id": "saf:W-std-2291", "@type": "Warranty", "status": "in_force"},
        ],
    }
    expanded = jsonld.expand(scoped_doc)
    preds = {node["@id"]: [k for k in node.keys() if k.startswith(SAF)] for node in expanded}

    # Attempt malicious override of @protected term "owns"
    protected_blocked = False
    protected_error = ""
    bad_override_doc = {
        "@context": [
            scoped_ctx,
            {"owns": "https://evil.example/hijackedOwns"},
        ],
        "@id": "saf:cust_anita_k",
        "owns": "saf:FL340-2291",
    }
    try:
        jsonld.expand(bad_override_doc)
    except jsonld.JsonLdError as exc:
        protected_blocked = True
        protected_error = f"{type(exc).__name__} ({getattr(exc, 'code', 'error')})"

    # Framing a flat graph into a nested customer -> appliance -> warranty tree
    flat_doc = {
        "@context": scoped_ctx,
        "@graph": [
            {"@id": "saf:cust_anita_k", "@type": "saf:Customer", "name": "Anita Kulkarni", "owns": "saf:FL340-2291"},
            {"@id": "saf:FL340-2291", "@type": "saf:Appliance", "coveredBy": "saf:W-std-2291"},
            {"@id": "saf:W-std-2291", "@type": "Warranty", "status": "in_force"},
        ],
    }
    frame = {
        "@context": scoped_ctx,
        "@type": "saf:Customer",
        "owns": {"@embed": "@always", "coveredBy": {"@embed": "@always"}},
    }
    framed = jsonld.frame(flat_doc, frame)
    # Round-trip isomorphism via URDNA2015
    flat_nq = jsonld.normalize(flat_doc, {"algorithm": "URDNA2015", "format": "application/n-quads"})
    framed_nq = jsonld.normalize(framed, {"algorithm": "URDNA2015", "format": "application/n-quads"})

    return {
        "ticket_status_iri": preds[f"{SAF}ticket_104"][0],
        "warranty_status_iri": preds[f"{SAF}W-std-2291"][0],
        "protected_override_blocked": protected_blocked,
        "protected_error": protected_error,
        "framed_root_id": framed["@id"],
        "framed_nested_warranty_id": framed["owns"]["coveredBy"]["@id"],
        "framed_roundtrip_isomorphic": flat_nq == framed_nq,
    }


def run_part_c() -> dict:
    """Part C: W3C RDF 1.2 triple terms, rdf:reifies, directional language tags & SPARQL 1.2."""
    ttl12 = """
VERSION "1.2"
PREFIX saf:  <https://example.org/saffron#>
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>

# Unasserted proposition with TWO independent conflicting reifiers
saf:claim_ext_a rdf:reifies <<( saf:cust_anita_p saf:owns saf:FL340-2291 )>> ;
    prov:wasDerivedFrom saf:bulletin_501 ;
    saf:confidence "0.62"^^xsd:decimal .

saf:claim_ext_b rdf:reifies <<( saf:cust_anita_p saf:owns saf:FL340-2291 )>> ;
    prov:wasDerivedFrom saf:invoice_2291 ;
    saf:confidence "0.94"^^xsd:decimal .

# Asserted triple with inline RDF 1.2 annotation & explicit reifier
saf:cust_anita_k saf:owns saf:FL340-2291 ~ saf:claim_501 {|
    prov:wasDerivedFrom saf:ref_sheet_2_4_2 ;
    saf:confidence "1.0"^^xsd:decimal
|} .

# Directional language-tagged string (RDF 1.2 rdf:dirLangString)
saf:FL340-2291 saf:displayLabel "ثلاجة فرست لاين"@ar--rtl .
""".strip()

    store = ox.Store()
    store.load(ttl12.encode("utf-8"), ox.RdfFormat.TURTLE)

    # Check asserted vs unasserted ownership triples
    asserted_anita_k = bool(store.query(
        "PREFIX saf: <https://example.org/saffron#> ASK { saf:cust_anita_k saf:owns saf:FL340-2291 }"
    ))
    asserted_anita_p = bool(store.query(
        "PREFIX saf: <https://example.org/saffron#> ASK { saf:cust_anita_p saf:owns saf:FL340-2291 }"
    ))

    # Query all statement-level reifiers via SPARQL 1.2
    reifiers = []
    for row in store.query("""
        PREFIX saf:  <https://example.org/saffron#>
        PREFIX prov: <http://www.w3.org/ns/prov#>
        PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        SELECT ?r ?subj ?src ?conf WHERE {
            ?r rdf:reifies <<( ?subj saf:owns saf:FL340-2291 )>> ;
               prov:wasDerivedFrom ?src ;
               saf:confidence ?conf .
        } ORDER BY ?r
    """):
        reifiers.append({
            "reifier": row["r"].value.split("#")[-1],
            "subject": row["subj"].value.split("#")[-1],
            "source": row["src"].value.split("#")[-1],
            "confidence": float(row["conf"].value),
        })

    # Verify directional language-tagged string round-trip in N-Triples 1.2
    nt12 = store.dump(format=ox.RdfFormat.N_TRIPLES, from_graph=ox.DefaultGraph()).decode("utf-8")
    rtl_preserved = "@ar--rtl" in nt12

    # Confirm rdflib 7.6.0 fails early on VERSION "1.2"
    rdflib_rejected = False
    try:
        rdflib.Graph().parse(data=ttl12, format="turtle")
    except Exception as exc:
        rdflib_rejected = type(exc).__name__ == "BadSyntax"

    return {
        "oxigraph_version": ox.__version__,
        "loaded_quads": len(store),
        "asserted_anita_k": asserted_anita_k,
        "asserted_anita_p": asserted_anita_p,
        "reifiers": reifiers,
        "rtl_dir_lang_preserved": rtl_preserved,
        "rdflib_version_directive_rejected": rdflib_rejected,
    }


def run_part_d() -> dict:
    """Part D: Live HTTP-served SPARQL Service Description + VoID + DCAT 3 dual-parser check."""
    # Actual mini dataset counts
    master_triples = 111
    ontology_triples = 11
    sd_ttl = f"""
@prefix sd:      <http://www.w3.org/ns/sparql-service-description#> .
@prefix void:    <http://rdfs.org/ns/void#> .
@prefix dcat:    <http://www.w3.org/ns/dcat#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix xsd:     <http://www.w3.org/2001/XMLSchema#> .
@prefix gr:      <https://example.org/saffron/graph/> .
@prefix saf:     <https://example.org/saffron#> .

saf:sparql_service a sd:Service, dcat:DataService ;
    sd:endpoint <http://127.0.0.1/sparql> ;
    sd:supportedLanguage sd:SPARQL11Query ;
    sd:defaultDataset saf:saffron_dataset_0_5_4 ;
    dcat:servesDataset saf:saffron_dataset_0_5_4 .

saf:saffron_dataset_0_5_4 a sd:Dataset, void:Dataset, dcat:Dataset ;
    dcterms:title "Saffron Operational Knowledge Graph"@en ;
    dcat:version "0.5.4" ;
    dcat:previousVersion saf:saffron_dataset_0_5_3 ;
    dcterms:modified "2026-12-03"^^xsd:date ;
    void:triples "{master_triples + ontology_triples}"^^xsd:integer ;
    sd:namedGraph [
        a sd:NamedGraph ;
        sd:name gr:master ;
        sd:graph [ a void:Dataset ; void:triples "{master_triples}"^^xsd:integer ]
    ] , [
        a sd:NamedGraph ;
        sd:name gr:ontology ;
        sd:graph [ a void:Dataset ; void:triples "{ontology_triples}"^^xsd:integer ]
    ] .
""".strip().encode("utf-8")

    class SDHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/turtle; charset=utf-8")
            self.send_header("Content-Length", str(len(sd_ttl)))
            self.end_headers()
            self.wfile.write(sd_ttl)

        def log_message(self, format, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SDHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/sparql", headers={"Accept": "text/turtle"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            status = resp.status
            ctype = resp.headers.get("Content-Type")
            body = resp.read()
    finally:
        srv.shutdown()
        srv.server_close()

    # Dual-parser verification: rdflib 7.6.0 AND pyoxigraph 0.5.13
    g_rdf = rdflib.Graph().parse(data=body, format="turtle")
    st_ox = ox.Store()
    st_ox.load(body, ox.RdfFormat.TURTLE)

    # Extract named graph counts and DCAT 3 version via SPARQL in Oxigraph
    ng_counts = {}
    for row in st_ox.query("""
        PREFIX sd:   <http://www.w3.org/ns/sparql-service-description#>
        PREFIX void: <http://rdfs.org/ns/void#>
        SELECT ?name ?n WHERE {
            [] sd:namedGraph [ sd:name ?name ; sd:graph [ void:triples ?n ] ] .
        } ORDER BY ?name
    """):
        ng_counts[row["name"].value.split("/")[-1]] = int(row["n"].value)

    ver_rows = list(st_ox.query("""
        PREFIX dcat: <http://www.w3.org/ns/dcat#>
        SELECT ?v ?prev WHERE { ?ds dcat:version ?v ; dcat:previousVersion ?prev . }
    """))
    dcat_ver = ver_rows[0]["v"].value
    dcat_prev = ver_rows[0]["prev"].value.split("#")[-1]

    return {
        "http_status": status,
        "content_type": ctype,
        "rdflib_triples": len(g_rdf),
        "oxigraph_triples": len(st_ox),
        "dual_parser_count_match": len(g_rdf) == len(st_ox),
        "dcat_version": dcat_ver,
        "dcat_previous_version": dcat_prev,
        "named_graph_void_counts": ng_counts,
        "sum_matches_dataset_total": sum(ng_counts.values()) == (master_triples + ontology_triples),
    }


def main() -> None:
    a = run_part_a()
    b = run_part_b()
    c = run_part_c()
    d = run_part_d()

    metrics = {"part_a_rdfc10": a, "part_b_jsonld11": b, "part_c_rdf12": c, "part_d_served_sd_void_dcat": d}
    (HERE / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "=== PART A: W3C RDFC-1.0 CANONICALISATION (pyoxigraph + pyld) ===",
        f"  isomorphic relabelled datasets equal (RDFC-1.0) = {a['rdfc10_equal_isomorphic']} | sha256={a['rdfc10_sha256_prefix']}... ({a['canonical_quads']} quads)",
        f"  tampered dataset (90 -> 95) differs  (RDFC-1.0) = {a['rdfc10_differs_on_tamper']} | sha256={a['rdfc10_tamper_prefix']}...",
        f"  pyld URDNA2015 cross-check equal                = {a['urdna2015_equal_isomorphic']}",
        "",
        "=== PART B: JSON-LD 1.1 SCOPED CONTEXTS, @protected & FRAMING ===",
        f"  scoped 'status' on ServiceTicket -> {b['ticket_status_iri']}",
        f"  scoped 'status' on Warranty      -> {b['warranty_status_iri']}",
        f"  @protected override blocked      = {b['protected_override_blocked']} ({b['protected_error']})",
        f"  framed root={b['framed_root_id']} -> nested warranty={b['framed_nested_warranty_id']} | round-trip isomorphic={b['framed_roundtrip_isomorphic']}",
        "",
        "=== PART C: W3C RDF 1.2 TRIPLE TERMS, REIFIERS & DIRECTIONAL STRINGS ===",
        f"  pyoxigraph {c['oxigraph_version']} loaded_quads={c['loaded_quads']} | asserted(anita_k)={c['asserted_anita_k']} | asserted(anita_p)={c['asserted_anita_p']}",
        f"  SPARQL 1.2 reifiers: " + ", ".join(f"{r['reifier']}({r['subject']}<-{r['source']}, conf={r['confidence']})" for r in c["reifiers"]),
        f"  directional language tag (@ar--rtl) preserved in N-Triples 1.2 = {c['rtl_dir_lang_preserved']}",
        f"  rdflib 7.6.0 fails early on VERSION \"1.2\" (BadSyntax)          = {c['rdflib_version_directive_rejected']}",
        "",
        "=== PART D: LIVE HTTP SERVED SPARQL SD + VoID + DCAT 3 (DUAL PARSER) ===",
        f"  HTTP GET /sparql -> {d['http_status']} ({d['content_type']})",
        f"  rdflib={d['rdflib_triples']} triples vs pyoxigraph={d['oxigraph_triples']} triples (match={d['dual_parser_count_match']})",
        f"  DCAT 3 version={d['dcat_version']} (prev={d['dcat_previous_version']}) | VoID counts={d['named_graph_void_counts']} | sum_ok={d['sum_matches_dataset_total']}",
    ]
    out_txt = "\n".join(lines) + "\n"
    (HERE / "run_output.txt").write_text(out_txt, encoding="utf-8")
    print(out_txt, end="")


if __name__ == "__main__":
    main()
