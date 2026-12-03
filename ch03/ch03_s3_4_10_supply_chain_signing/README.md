# Section 3.4.10 Laboratory — Cryptographic Artifact Signing, Dependency Catalogs, Semantic Compatibility & Supply-Chain Security (Gap-Fill G3)

Accompanies **Section 3.4.10** of *The Ontology Engineering for Agentic AI Handbook*.

## Parts
- **Part A:** Real deterministic **Ed25519** signing and verification via OpenSSL (`pkeyutl -rawin`) over an in-toto / SLSA v1.0-style provenance attestation binding the ontology SHA-256 digest; proves intact verification passes and rejects 1-byte tampering or wrong-key forgery.
- **Part B:** OASIS XML Catalog (`catalog-v001.xml`) + lockfile (`ontology-lock.json`) resolution and diamond version conflict detection (`kernel/1.0.0` vs `kernel/2.0.0`).
- **Part C:** HermiT (ROBOT v1.9.11) semantic compatibility diff gate distinguishing conservative compatible upgrades from entailment-dropping or clash-introducing upgrades.
- **Part D:** Four-vector agentic supply-chain attack detector catching unpinned IRI hijacks, silent privilege-escalation axioms, Denial-of-Reasoning (DoR) cardinality bombs, and prompt-injection payloads hidden inside `rdfs:comment` annotations (which pass HermiT under OWL 2 Direct Semantics!).

## Lab-Only Identifiers (U49)
- Canonical Saffron IDs: `cust_anita_k`, `unit_FL340_2291`.
- Lab-only teaching class: `saf:ApprovedRefundRecipient`.
- RFC 8032 §7.1 public test vectors (strictly non-production keys) are used solely for byte-identical CI reproducibility.

## Running
```bash
../../.venv-labs/bin/python supply_chain_signing_lab.py
../../.venv-labs/bin/pytest -q
```
