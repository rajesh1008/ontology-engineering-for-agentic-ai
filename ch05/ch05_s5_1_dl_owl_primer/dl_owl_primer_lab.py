#!/usr/bin/env python3
"""Section 5.1 Laboratory — Formal Knowledge Representation, Description Logics & OWL 2 Primer.

Executes five deterministic parts:
  Part A: First-principles miniature ALC Tableau prover (Python) with trace on Saffron TBox.
  Part B: First-principles miniature EL consequence-based classifier (Python) with role-chain CR5.
  Part C: Live engine showdown (ROBOT HermiT vs ROBOT ELK vs OWL-RL vs pySHACL) on Saffron OWL 2 DL,
          demonstrating profile boundaries, soundness/incompleteness, incoherence vs inconsistency,
          OWA vs SHACL, and non-UNA owl:sameAs vs owl:differentFrom.
  Part D: Live W3C OWL 2 syntax conversion via ROBOT convert (Turtle, Functional, Manchester, OWL/XML).
  Part E: Direct Semantics punning isolation check in HermiT.

Lab-only 510-block identifiers (registered in README.md and U49):
  ticket_511, ticket_512, unit_512_a, unit_512_b, manual_fl340, fridge_alias.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

import owlrl
from pyshacl import validate as shacl_validate
from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef, XSD

LAB_DIR = Path(__file__).resolve().parent
ROOT = LAB_DIR.parent.parent
ROBOT_JAR = ROOT / "tools" / "robot" / "robot.jar"
JAVA_BIN = "/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home/bin/java"
if not Path(JAVA_BIN).exists():
    JAVA_BIN = "java"

SAF = Namespace("https://example.org/saffron#")


# =============================================================================
# Part A: Miniature ALC Tableau Prover (Python, first principles)
# =============================================================================
class Concept:
    pass


@dataclass(frozen=True)
class Top(Concept):
    def __str__(self) -> str:
        return "⊤"


@dataclass(frozen=True)
class Bot(Concept):
    def __str__(self) -> str:
        return "⊥"


@dataclass(frozen=True)
class Atom(Concept):
    name: str

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class Not(Concept):
    c: Concept

    def __str__(self) -> str:
        return f"¬{self.c}"


@dataclass(frozen=True)
class And(Concept):
    left: Concept
    right: Concept

    def __str__(self) -> str:
        return f"({self.left} ⊓ {self.right})"


@dataclass(frozen=True)
class Or(Concept):
    left: Concept
    right: Concept

    def __str__(self) -> str:
        return f"({self.left} ⊔ {self.right})"


@dataclass(frozen=True)
class Some(Concept):
    role: str
    filler: Concept

    def __str__(self) -> str:
        return f"∃{self.role}.{self.filler}"


@dataclass(frozen=True)
class All(Concept):
    role: str
    filler: Concept

    def __str__(self) -> str:
        return f"∀{self.role}.{self.filler}"


def nnf(c: Concept) -> Concept:
    """Convert an ALC concept expression into Negation Normal Form."""
    if isinstance(c, (Top, Bot, Atom)):
        return c
    if isinstance(c, And):
        return And(nnf(c.left), nnf(c.right))
    if isinstance(c, Or):
        return Or(nnf(c.left), nnf(c.right))
    if isinstance(c, Some):
        return Some(c.role, nnf(c.filler))
    if isinstance(c, All):
        return All(c.role, nnf(c.filler))
    if isinstance(c, Not):
        inner = c.c
        if isinstance(inner, Top):
            return Bot()
        if isinstance(inner, Bot):
            return Top()
        if isinstance(inner, Atom):
            return c
        if isinstance(inner, Not):
            return nnf(inner.c)
        if isinstance(inner, And):
            return Or(nnf(Not(inner.left)), nnf(Not(inner.right)))
        if isinstance(inner, Or):
            return And(nnf(Not(inner.left)), nnf(Not(inner.right)))
        if isinstance(inner, Some):
            return All(inner.role, nnf(Not(inner.filler)))
        if isinstance(inner, All):
            return Some(inner.role, nnf(Not(inner.filler)))
    raise TypeError(f"Unsupported concept: {c!r}")


def tableau_satisfiable(
    target: Concept, gcis: List[Tuple[Concept, Concept]]
) -> Tuple[bool, Dict[str, int], Optional[Dict[str, List[str]]]]:
    """Deterministic ALC tableau with atomic GCI absorption (lazy unfolding) and subset blocking.

    Returns (is_satisfiable, stats, sample_model_if_sat).
    """
    # Lazy unfolding / atomic GCI absorption: A ⊑ B fires deterministically only when A is present!
    atomic_rules: Dict[Atom, List[Concept]] = {}
    global_concepts: List[Concept] = []
    for lhs, rhs in gcis:
        if isinstance(lhs, Atom):
            atomic_rules.setdefault(lhs, []).append(nnf(rhs))
        else:
            global_concepts.append(nnf(Or(Not(lhs), rhs)))
    stats = {"branches": 1, "clashes": 0, "witnesses": 0}

    def has_clash(label: Set[Concept]) -> bool:
        if Bot() in label:
            return True
        for c in label:
            if isinstance(c, Atom) and Not(c) in label:
                return True
        return False

    def is_blocked(node: int, parent: Dict[int, Optional[int]], labels: Dict[int, Set[Concept]]) -> bool:
        anc = parent.get(node)
        while anc is not None:
            if labels[node].issubset(labels[anc]):
                return True
            anc = parent.get(anc)
        return False

    def expand(
        labels: Dict[int, Set[Concept]],
        edges: Dict[Tuple[int, str], Set[int]],
        parent: Dict[int, Optional[int]],
        next_id: int,
    ) -> Optional[Dict[int, Set[Concept]]]:
        # 1. Deterministic closure: lazy atomic unfolding, non-atomic GCIs, ⊓-rule, ∀-rule
        changed = True
        while changed:
            changed = False
            for n in sorted(labels):
                if has_clash(labels[n]):
                    stats["clashes"] += 1
                    return None
                for gc in global_concepts:
                    if gc not in labels[n]:
                        labels[n].add(gc)
                        changed = True
                for c in list(labels[n]):
                    if isinstance(c, Atom) and c in atomic_rules:
                        for rhs_c in atomic_rules[c]:
                            if rhs_c not in labels[n]:
                                labels[n].add(rhs_c)
                                changed = True
                    elif isinstance(c, And):
                        for part in (c.left, c.right):
                            if part not in labels[n]:
                                labels[n].add(part)
                                changed = True
                    elif isinstance(c, All):
                        for succ in edges.get((n, c.role), ()):
                            if c.filler not in labels[succ]:
                                labels[succ].add(c.filler)
                                changed = True
                if has_clash(labels[n]):
                    stats["clashes"] += 1
                    return None

        # 2. Nondeterministic ⊔-rule (deterministic order by string representation)
        for n in sorted(labels):
            ors = sorted(
                (c for c in labels[n] if isinstance(c, Or) and c.left not in labels[n] and c.right not in labels[n]),
                key=str,
            )
            if ors:
                chosen = ors[0]
                stats["branches"] += 1
                for branch in (chosen.left, chosen.right):
                    new_labels = {k: set(v) for k, v in labels.items()}
                    new_edges = {k: set(v) for k, v in edges.items()}
                    new_parent = dict(parent)
                    new_labels[n].add(branch)
                    res = expand(new_labels, new_edges, new_parent, next_id)
                    if res is not None:
                        return res
                return None

        # 3. ∃-rule (generating fresh witnesses unless node is blocked)
        for n in sorted(labels):
            if is_blocked(n, parent, labels):
                continue
            somes = sorted((c for c in labels[n] if isinstance(c, Some)), key=str)
            for c in somes:
                succs = edges.get((n, c.role), set())
                if any(c.filler in labels[s] for s in succs):
                    continue
                new_node = next_id
                next_id += 1
                stats["witnesses"] += 1
                labels[new_node] = {c.filler}
                edges.setdefault((n, c.role), set()).add(new_node)
                parent[new_node] = n
                # Propagate existing ∀ restrictions on (n, c.role)
                for a in labels[n]:
                    if isinstance(a, All) and a.role == c.role:
                        labels[new_node].add(a.filler)
                return expand(labels, edges, parent, next_id)

        return labels

    init_labels = {0: {nnf(target)}}
    model = expand(init_labels, {}, {0: None}, 1)
    if model is None:
        return False, stats, None
    readable = {
        f"x{n}": sorted(str(c) for c in cs if isinstance(c, (Atom, Not)))
        for n, cs in sorted(model.items())
    }
    return True, stats, readable


def run_part_a() -> Tuple[List[str], Dict]:
    # Saffron TBox in ALC
    A = Atom
    gcis: List[Tuple[Concept, Concept]] = [
        (A("Fridge"), A("Appliance")),
        (A("ExtendedWarranty"), A("Warranty")),
        (A("Customer"), A("Party")),
        (A("Party"), Not(A("Appliance"))),
        # CoveredAppliance ≡ Appliance ⊓ ∃coveredBy.Warranty
        (A("CoveredAppliance"), And(A("Appliance"), Some("coveredBy", A("Warranty")))),
        (And(A("Appliance"), Some("coveredBy", A("Warranty"))), A("CoveredAppliance")),
        # CoveredFridge ≡ Fridge ⊓ ∃coveredBy.ExtendedWarranty
        (A("CoveredFridge"), And(A("Fridge"), Some("coveredBy", A("ExtendedWarranty")))),
        (And(A("Fridge"), Some("coveredBy", A("ExtendedWarranty"))), A("CoveredFridge")),
        # Disjunction example for Technician
        (A("Technician"), Or(A("SeniorTech"), A("JuniorTech"))),
        (A("SeniorTech"), Some("certifiedFor", A("FridgeModel"))),
        (A("JuniorTech"), Some("supervisedBy", A("SeniorTech"))),
        # Incoherent class: GhostApplianceCustomer ≡ Customer ⊓ Appliance
        (A("GhostApplianceCustomer"), And(A("Customer"), A("Appliance"))),
    ]

    checks = [
        ("CoveredFridge ⊑ CoveredAppliance", And(A("CoveredFridge"), Not(A("CoveredAppliance"))), "subsumption"),
        (
            "Technician ⊑ ∃certifiedFor.FridgeModel ⊔ ∃supervisedBy.SeniorTech",
            And(A("Technician"), Not(Or(Some("certifiedFor", A("FridgeModel")), Some("supervisedBy", A("SeniorTech"))))),
            "subsumption",
        ),
        ("Appliance ⊑ CoveredAppliance (OWA test)", And(A("Appliance"), Not(A("CoveredAppliance"))), "subsumption"),
        ("Satisfiability of GhostApplianceCustomer", A("GhostApplianceCustomer"), "sat"),
    ]

    lines = ["=== PART A: MINIATURE ALC TABLEAU PROVER (PYTHON) ==="]
    metrics = {}
    for label, query, mode in checks:
        sat, st, model = tableau_satisfiable(query, gcis)
        if mode == "subsumption":
            entailed = not sat
            status = f"ENTAILED={entailed} (negation {'UNSAT' if not sat else 'SAT'})"
        else:
            entailed = None
            status = f"SATISFIABLE={sat}"
        line = f"  {label}: {status} | branches={st['branches']}, clashes={st['clashes']}, witnesses={st['witnesses']}"
        lines.append(line)
        if model is not None:
            lines.append(f"    counter-model x0 atoms: {model['x0']}")
        metrics[label] = {"satisfiable": sat, "entailed": entailed, "stats": st, "model": model}
    return lines, metrics


# =============================================================================
# Part B: Miniature EL Consequence-Based Classifier (CR1–CR5, Python)
# =============================================================================
def el_classify(
    concepts: List[str],
    cr1: List[Tuple[str, str]],            # A ⊑ B
    cr2: List[Tuple[str, str, str]],       # A1 ⊓ A2 ⊑ B
    cr3: List[Tuple[str, str, str]],       # A ⊑ ∃r.B
    cr4: List[Tuple[str, str, str]],       # ∃r.A ⊑ B
    cr5: List[Tuple[str, str, str]],       # r ∘ s ⊑ t
) -> Tuple[Dict[str, Set[str]], Dict[str, Set[Tuple[str, str]]], int]:
    """Polynomial-time EL completion calculus (Baader, Brandt & Lutz 2005; Kazakov et al. 2014)."""
    S: Dict[str, Set[str]] = {c: {c, "⊤"} for c in concepts}
    R: Dict[str, Set[Tuple[str, str]]] = {}
    passes = 0
    changed = True
    while changed:
        changed = False
        passes += 1
        # CR1: if A ∈ S(X) and A ⊑ B then add B to S(X)
        for x in concepts:
            for a, b in cr1:
                if a in S[x] and b not in S[x]:
                    S[x].add(b)
                    changed = True
        # CR2: if A1, A2 ∈ S(X) and A1 ⊓ A2 ⊑ B then add B to S(X)
        for x in concepts:
            for a1, a2, b in cr2:
                if a1 in S[x] and a2 in S[x] and b not in S[x]:
                    S[x].add(b)
                    changed = True
        # CR3: if A ∈ S(X) and A ⊑ ∃r.B then add (X, B) to R(r)
        for x in concepts:
            for a, r, b in cr3:
                if a in S[x]:
                    if (x, b) not in R.setdefault(r, set()):
                        R[r].add((x, b))
                        changed = True
        # CR5: if (X, Y) ∈ R(r) and (Y, Z) ∈ R(s) and r ∘ s ⊑ t then add (X, Z) to R(t)
        for r, s, t in cr5:
            pairs_r = list(R.get(r, ()))
            pairs_s = list(R.get(s, ()))
            for x, y in pairs_r:
                for y2, z in pairs_s:
                    if y == y2 and (x, z) not in R.setdefault(t, set()):
                        R[t].add((x, z))
                        changed = True
        # CR4: if (X, Y) ∈ R(r) and A ∈ S(Y) and ∃r.A ⊑ B then add B to S(X)
        for r, a, b in cr4:
            for x, y in list(R.get(r, ())):
                if a in S[y] and b not in S[x]:
                    S[x].add(b)
                    changed = True
    return S, R, passes


def run_part_b() -> Tuple[List[str], Dict]:
    concepts = [
        "RefrigerantValve",
        "Compressor",
        "Fridge",
        "Appliance",
        "FridgeComponent",
        "CoveredFridge",
        "CoveredAppliance",
        "Warranty",
        "ExtendedWarranty",
    ]
    cr1 = [
        ("Fridge", "Appliance"),
        ("ExtendedWarranty", "Warranty"),
        ("CoveredFridge", "Fridge"),
    ]
    cr2 = [
        ("Appliance", "HasWarrantyMarker", "CoveredAppliance"),
    ]
    # Add auxiliary concept HasWarrantyMarker for normalised ∃coveredBy.Warranty
    concepts.append("HasWarrantyMarker")
    cr3 = [
        ("RefrigerantValve", "partOf", "Compressor"),
        ("Compressor", "partOf", "Fridge"),
        ("CoveredFridge", "coveredBy", "ExtendedWarranty"),
    ]
    cr4 = [
        ("partOf", "Fridge", "FridgeComponent"),
        ("coveredBy", "Warranty", "HasWarrantyMarker"),
    ]
    cr5 = [
        ("partOf", "partOf", "partOf"),
    ]
    S, R, passes = el_classify(concepts, cr1, cr2, cr3, cr4, cr5)
    rv_supers = sorted(c for c in S["RefrigerantValve"] if c not in ("RefrigerantValve", "⊤"))
    cf_supers = sorted(c for c in S["CoveredFridge"] if c not in ("CoveredFridge", "⊤", "HasWarrantyMarker"))
    lines = [
        "",
        "=== PART B: MINIATURE EL CONSEQUENCE-BASED CLASSIFIER (CR1–CR5, PYTHON) ===",
        f"  saturation passes (0 branches, polynomial time): {passes}",
        f"  derived superclasses of RefrigerantValve: {rv_supers}",
        f"  derived superclasses of CoveredFridge:    {cf_supers}",
        f"  derived partOf links:                     {sorted(R.get('partOf', set()))}",
    ]
    return lines, {
        "passes": passes,
        "RefrigerantValve_supers": rv_supers,
        "CoveredFridge_supers": cf_supers,
        "partOf_links": sorted(list(x) for x in R.get("partOf", set())),
    }


# =============================================================================
# Part C, D, E: Real ROBOT (HermiT & ELK) + OWL-RL + pySHACL + 5-Syntax Round-Trip
# =============================================================================
SAFFRON_DL_TTL = """@prefix saf:  <https://example.org/saffron#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix dct:  <http://purl.org/dc/terms/> .

<https://example.org/saffron-ch05-primer> a owl:Ontology ;
    owl:versionIRI <https://example.org/saffron-ch05-primer/0.5.1> ;
    owl:versionInfo "0.5.1" ;
    rdfs:label "Saffron Appliances Section 5.1 DL & OWL 2 Primer Ontology"@en ;
    dct:description "Fictional teaching ontology exercising OWL 2 DL, EL and RL boundaries."@en .

# --- TBox: Classes & Class Expressions ---
saf:Party a owl:Class .
saf:Customer a owl:Class ; rdfs:subClassOf saf:Party .
saf:Technician a owl:Class ; rdfs:subClassOf saf:Party .
saf:Appliance a owl:Class .
saf:Fridge a owl:Class ; rdfs:subClassOf saf:Appliance .
saf:Washer a owl:Class ; rdfs:subClassOf saf:Appliance .
saf:Warranty a owl:Class .
saf:ExtendedWarranty a owl:Class ; rdfs:subClassOf saf:Warranty .
saf:ServiceTicket a owl:Class .
saf:SafetyEscalation a owl:Class ; rdfs:subClassOf saf:ServiceTicket .
saf:CoolingOutage a owl:Class ; rdfs:subClassOf saf:ServiceTicket .
saf:CertifiedTechnician a owl:Class ; rdfs:subClassOf saf:Technician .

saf:Party owl:disjointWith saf:Appliance .

# Existential equivalence (valid in OWL 2 DL, EL, and LHS-direction of RL)
saf:CoveredAppliance a owl:Class ;
    owl:equivalentClass [
        a owl:Class ;
        owl:intersectionOf (
            saf:Appliance
            [ a owl:Restriction ; owl:onProperty saf:coveredBy ; owl:someValuesFrom saf:Warranty ]
        )
    ] .

# Disjunction equivalence (valid in OWL 2 DL; NOT in OWL 2 EL)
saf:PriorityCase a owl:Class ;
    owl:equivalentClass [
        a owl:Class ;
        owl:unionOf ( saf:SafetyEscalation saf:CoolingOutage )
    ] .

# Existential RHS + max-1 qualified cardinality (valid in OWL 2 DL; RHS ∃ valid in EL, NOT in RL!)
saf:ServiceTicket rdfs:subClassOf
    [ a owl:Restriction ; owl:onProperty saf:concerns ; owl:someValuesFrom saf:Appliance ] ,
    [ a owl:Restriction ; owl:onProperty saf:concerns ; owl:maxQualifiedCardinality "1"^^xsd:nonNegativeInteger ; owl:onClass saf:Appliance ] .

# Chained RHS existential + transitive partOf (valid in OWL 2 DL & EL; OWL-RL drops anonymous witness!)
saf:RefrigerantValve a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty saf:partOf ; owl:someValuesFrom saf:Compressor ] .
saf:Compressor a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty saf:partOf ; owl:someValuesFrom saf:Fridge ] .
saf:FridgeComponent a owl:Class ;
    owl:equivalentClass [ a owl:Restriction ; owl:onProperty saf:partOf ; owl:someValuesFrom saf:Fridge ] .
saf:partOf a owl:ObjectProperty , owl:TransitiveProperty .

# Universal restriction (valid in OWL 2 DL & RL RHS; NOT in OWL 2 EL)
saf:SafetyEscalation rdfs:subClassOf
    [ a owl:Restriction ; owl:onProperty saf:assignedTo ; owl:allValuesFrom saf:CertifiedTechnician ] .

# --- RBox: Properties ---
saf:owns a owl:ObjectProperty ;
    rdfs:domain saf:Customer ;
    rdfs:range saf:Appliance .

saf:ownedBy a owl:ObjectProperty ;
    owl:inverseOf saf:owns .

saf:coveredBy a owl:ObjectProperty ;
    rdfs:domain saf:Appliance ;
    rdfs:range saf:Warranty .

saf:concerns a owl:ObjectProperty ;
    rdfs:domain saf:ServiceTicket ;
    rdfs:range saf:Appliance .

saf:assignedTo a owl:ObjectProperty ;
    rdfs:domain saf:ServiceTicket ;
    rdfs:range saf:Technician .

saf:serialNumber a owl:DatatypeProperty ;
    rdfs:domain saf:Appliance ;
    rdfs:range xsd:string .

# --- ABox: Canonical Saffron individuals (cust_anita_k intentionally untyped) ---
saf:cust_anita_k a owl:NamedIndividual ;
    saf:owns saf:unit_FL340_2291 , saf:unit_AW7_0817 .

saf:unit_FL340_2291 a owl:NamedIndividual , saf:Fridge ;
    saf:serialNumber "FL340-2291" ;
    saf:coveredBy saf:w_std_2291 .

saf:unit_AW7_0817 a owl:NamedIndividual , saf:Washer ;
    saf:serialNumber "AW7-0817" ;
    saf:coveredBy saf:xw_5530 .

saf:w_std_2291 a owl:NamedIndividual , saf:Warranty .
saf:xw_5530 a owl:NamedIndividual , saf:ExtendedWarranty .

# Safety escalation assigned to tech_ravi (untyped as CertifiedTechnician)
saf:ticket_511 a owl:NamedIndividual , saf:SafetyEscalation ;
    saf:assignedTo saf:tech_ravi .

saf:tech_ravi a owl:NamedIndividual , saf:Technician .
saf:valve_511 a owl:NamedIndividual , saf:RefrigerantValve .
"""

SHACL_TICKET_TTL = """@prefix saf: <https://example.org/saffron#> .
@prefix sh:  <http://www.w3.org/ns/shacl#> .

saf:TicketShape a sh:NodeShape ;
    sh:targetClass saf:ServiceTicket ;
    sh:property [
        sh:path saf:concerns ;
        sh:class saf:Appliance ;
        sh:minCount 1 ;
        sh:maxCount 1 ;
        sh:message "Every ServiceTicket must record exactly one Appliance link before dispatch." ;
    ] .
"""


def run_robot(args: List[str]) -> subprocess.CompletedProcess:
    cmd = [JAVA_BIN, "-jar", str(ROBOT_JAR)] + args
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def run_part_c_d_e() -> Tuple[List[str], Dict]:
    lines: List[str] = []
    metrics: Dict = {}

    with tempfile.TemporaryDirectory(prefix="saffron_ch05_") as td:
        tdir = Path(td)
        ont_ttl = tdir / "saffron_dl_primer.ttl"
        ont_ttl.write_text(SAFFRON_DL_TTL, encoding="utf-8")

        # 1. Run ROBOT HermiT & ROBOT ELK with full axiom generators
        hermit_out = tdir / "hermit_out.ttl"
        elk_out = tdir / "elk_out.ttl"

        gen_flags = [
            "--axiom-generators",
            "SubClass EquivalentClass ClassAssertion PropertyAssertion InverseObjectProperties",
            "--include-indirect",
            "true",
        ]
        p_h = run_robot(["reason", "--reasoner", "HermiT", "--input", str(ont_ttl), *gen_flags, "--output", str(hermit_out)])
        assert p_h.returncode == 0, f"HermiT failed: {p_h.stderr}"

        p_e = run_robot(["reason", "--reasoner", "ELK", "--input", str(ont_ttl), *gen_flags, "--output", str(elk_out)])
        assert p_e.returncode == 0, f"ELK failed: {p_e.stderr}"

        g_raw = Graph().parse(ont_ttl, format="turtle")
        g_h = Graph().parse(hermit_out, format="turtle")
        g_e = Graph().parse(elk_out, format="turtle")
        g_rl = Graph().parse(ont_ttl, format="turtle")
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g_rl)

        def check_entailments(g: Graph) -> Dict[str, bool]:
            return {
                "anita_is_Customer": (SAF.cust_anita_k, RDF.type, SAF.Customer) in g,
                "anita_is_Party": (SAF.cust_anita_k, RDF.type, SAF.Party) in g,
                "fridge_ownedBy_anita": (SAF.unit_FL340_2291, SAF.ownedBy, SAF.cust_anita_k) in g,
                "xw_is_Warranty": (SAF.xw_5530, RDF.type, SAF.Warranty) in g,
                "fridge_is_CoveredAppliance": (SAF.unit_FL340_2291, RDF.type, SAF.CoveredAppliance) in g,
                "ticket_is_PriorityCase": (SAF.ticket_511, RDF.type, SAF.PriorityCase) in g,
                "valve_is_FridgeComponent": (SAF.valve_511, RDF.type, SAF.FridgeComponent) in g,
                "ravi_is_CertifiedTech": (SAF.tech_ravi, RDF.type, SAF.CertifiedTechnician) in g,
            }

        e_raw = check_entailments(g_raw)
        e_h = check_entailments(g_h)
        e_e = check_entailments(g_e)
        e_rl = check_entailments(g_rl)

        lines.append("")
        lines.append("=== PART C: ENGINE SHOWDOWN (HERMIT vs ELK vs OWL-RL vs SHACL) ===")
        lines.append(f"  Asserted graph triples: {len(g_raw)} | OWL-RL expanded triples: {len(g_rl)}")
        lines.append("  Entailment comparison (True = derived, False = missed/not in profile):")
        lines.append(f"  {'Check':<30} {'Raw':<7} {'HermiT(DL)':<12} {'ELK(EL)':<9} {'OWL-RL':<7}")
        for k in e_raw:
            lines.append(f"  {k:<30} {str(e_raw[k]):<7} {str(e_h[k]):<12} {str(e_e[k]):<9} {str(e_rl[k]):<7}")

        # 2. Incoherence (unsatisfiable class, 0 instances) vs Inconsistency (1 instance)
        incoh_ttl = tdir / "incoherent.ttl"
        incoh_ttl.write_text(
            SAFFRON_DL_TTL
            + """
saf:GhostApplianceCustomer a owl:Class ;
    owl:equivalentClass [ a owl:Class ; owl:intersectionOf ( saf:Customer saf:Appliance ) ] .
""",
            encoding="utf-8",
        )
        p_incoh = run_robot(["reason", "--reasoner", "HermiT", "--input", str(incoh_ttl), "--output", str(tdir / "incoh_out.ttl")])
        incons_ttl = tdir / "inconsistent.ttl"
        incons_ttl.write_text(
            incoh_ttl.read_text(encoding="utf-8") + "\nsaf:bad_511 a owl:NamedIndividual , saf:GhostApplianceCustomer .\n",
            encoding="utf-8",
        )
        p_incons = run_robot(["reason", "--reasoner", "HermiT", "--input", str(incons_ttl), "--output", str(tdir / "incons_out.ttl")])

        # 3. OWA vs SHACL on ticket_511 (missing saf:concerns)
        g_shacl = Graph().parse(data=SHACL_TICKET_TTL, format="turtle")
        conforms, _, rtext = shacl_validate(g_raw, shacl_graph=g_shacl, inference="none")

        # 4. Non-UNA: ticket_512 concerns two distinct IRIs without vs with owl:differentFrom
        non_una_ttl = tdir / "non_una.ttl"
        non_una_ttl.write_text(
            SAFFRON_DL_TTL
            + """
saf:unit_512_a a owl:NamedIndividual , saf:Fridge .
saf:unit_512_b a owl:NamedIndividual , saf:Appliance .
saf:ticket_512 a owl:NamedIndividual , saf:ServiceTicket ;
    saf:concerns saf:unit_512_a , saf:unit_512_b .
""",
            encoding="utf-8",
        )
        p_nonuna = run_robot([
            "reason", "--reasoner", "HermiT", "--input", str(non_una_ttl),
            "--axiom-generators", "ClassAssertion", "--include-indirect", "true",
            "--output", str(tdir / "non_una_out.ttl"),
        ])
        assert p_nonuna.returncode == 0, f"{p_nonuna.stdout}\n{p_nonuna.stderr}"
        g_nonuna = Graph().parse(tdir / "non_una_out.ttl", format="turtle")
        # Under maxQualifiedCardinality 1, HermiT merges unit_512_a and unit_512_b so unit_512_b inherits Fridge!
        hermit_merged_types = (SAF.unit_512_b, RDF.type, SAF.Fridge) in g_nonuna
        # And OWL-RL explicitly materialises owl:sameAs via cls-maxqc4 / cls-maxc2 (for maxQualifiedCardinality 1):
        g_nonuna_rl = Graph().parse(non_una_ttl, format="turtle")
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g_nonuna_rl)
        same_as_inferred = (
            (SAF.unit_512_a, OWL.sameAs, SAF.unit_512_b) in g_nonuna_rl
            or (SAF.unit_512_b, OWL.sameAs, SAF.unit_512_a) in g_nonuna_rl
        )

        diff_ttl = tdir / "non_una_diff.ttl"
        diff_ttl.write_text(
            non_una_ttl.read_text(encoding="utf-8") + "\nsaf:unit_512_a owl:differentFrom saf:unit_512_b .\n",
            encoding="utf-8",
        )
        p_diff = run_robot(["reason", "--reasoner", "HermiT", "--input", str(diff_ttl), "--output", str(tdir / "diff_out.ttl")])

        lines.append("")
        lines.append("  Incoherence vs Inconsistency, OWA vs SHACL, and Non-UNA checks (HermiT + OWL-RL + pySHACL):")
        lines.append(f"  - GhostApplianceCustomer (0 instances): HermiT rc={p_incoh.returncode} (unsatisfiable class detected = {p_incoh.returncode != 0})")
        lines.append(f"  - GhostApplianceCustomer (1 instance):  HermiT rc={p_incons.returncode} (ontology inconsistent = {p_incons.returncode != 0})")
        lines.append(f"  - ticket_511 missing concerns:          HermiT consistent = True (OWA); pySHACL conforms = {conforms}")
        lines.append(f"  - ticket_512 concerns 2 appliances (no differentFrom): HermiT merges unit_512_b->Fridge = {hermit_merged_types}; OWL-RL owl:sameAs = {same_as_inferred}")
        lines.append(f"  - ticket_512 + owl:differentFrom:       HermiT rc={p_diff.returncode} (inconsistent = {p_diff.returncode != 0})")

        metrics["part_c"] = {
            "raw_triples": len(g_raw),
            "owlrl_triples": len(g_rl),
            "entailments": {"raw": e_raw, "hermit": e_h, "elk": e_e, "owlrl": e_rl},
            "incoherent_detected": p_incoh.returncode != 0,
            "inconsistent_detected": p_incons.returncode != 0,
            "ticket_511_shacl_conforms": bool(conforms),
            "non_una_hermit_merged_types": bool(hermit_merged_types),
            "non_una_sameAs_inferred": bool(same_as_inferred),
            "non_una_with_differentFrom_inconsistent": p_diff.returncode != 0,
        }

        # =====================================================================
        # Part D: W3C OWL 2 Syntaxes via ROBOT convert
        # =====================================================================
        lines.append("")
        lines.append("=== PART D: W3C OWL 2 SYNTAX CONVERSION VIA ROBOT CONVERT ===")
        fmt_stats = {}
        excerpts: Dict[str, str] = {}
        for fmt, ext in [("ofn", "ofn"), ("omn", "omn"), ("owx", "owx"), ("owl", "owl"), ("ttl", "ttl")]:
            out_f = tdir / f"converted.{ext}"
            pc = run_robot(["convert", "--input", str(ont_ttl), "--format", fmt, "--output", str(out_f)])
            assert pc.returncode == 0, f"convert {fmt} failed: {pc.stderr}"
            txt = out_f.read_text(encoding="utf-8")
            fmt_stats[fmt] = {"lines": len(txt.splitlines()), "bytes": len(txt.encode("utf-8"))}
            if fmt == "ofn":
                for ln in txt.splitlines():
                    if "EquivalentClasses" in ln and "CoveredAppliance" in ln:
                        excerpts["ofn"] = ln.strip()
                        break
            elif fmt == "omn":
                ls_omn = txt.splitlines()
                for idx, ln in enumerate(ls_omn):
                    if ln.strip().startswith("Class:") and "CoveredAppliance" in ln:
                        block = [ln.strip()]
                        for nxt in ls_omn[idx + 1 : idx + 12]:
                            s = nxt.strip()
                            if s.startswith("Class:") or s.startswith("ObjectProperty:") or s.startswith("Individual:"):
                                break
                            if s:
                                block.append(s)
                        excerpts["omn"] = " | ".join(block)
                        break

        # Round-trip ofn -> ttl and verify HermiT gives identical entailments
        rt_ttl = tdir / "roundtrip.ttl"
        assert run_robot(["convert", "--input", str(tdir / "converted.ofn"), "--format", "ttl", "--output", str(rt_ttl)]).returncode == 0
        rt_h = tdir / "roundtrip_h.ttl"
        assert run_robot(["reason", "--reasoner", "HermiT", "--input", str(rt_ttl), *gen_flags, "--output", str(rt_h)]).returncode == 0
        e_rt = check_entailments(Graph().parse(rt_h, format="turtle"))
        rt_identical = (e_rt == e_h)

        for fmt in ("ttl", "ofn", "omn", "owx", "owl"):
            lines.append(f"  format={fmt:<4} lines={fmt_stats[fmt]['lines']:<4} bytes={fmt_stats[fmt]['bytes']}")
        lines.append(f"  Functional syntax (CoveredAppliance): {excerpts.get('ofn', '')}")
        lines.append(f"  Manchester syntax (CoveredAppliance): {excerpts.get('omn', '')}")
        lines.append(f"  Round-trip TTL -> OFN -> TTL HermiT entailments identical: {rt_identical}")

        metrics["part_d"] = {
            "formats": fmt_stats,
            "excerpts": excerpts,
            "roundtrip_identical": rt_identical,
        }

        # =====================================================================
        # Part E: Direct Semantics Punning Isolation (HermiT)
        # =====================================================================
        pun_ttl = tdir / "punning.ttl"
        pun_ttl.write_text(
            SAFFRON_DL_TTL
            + """
saf:ProductLine a owl:Class .
saf:Manual a owl:Class .
saf:hasManual a owl:ObjectProperty .
saf:manual_fl340 a owl:NamedIndividual , saf:Manual .
saf:Fridge a owl:NamedIndividual , saf:ProductLine ;
    saf:hasManual saf:manual_fl340 .
saf:fridge_alias a owl:Class , owl:NamedIndividual ;
    owl:sameAs saf:Fridge .
""",
            encoding="utf-8",
        )
        pun_out = tdir / "punning_out.ttl"
        p_pun = run_robot([
            "reason", "--reasoner", "HermiT", "--input", str(pun_ttl),
            "--axiom-generators", "SubClass EquivalentClass ClassAssertion PropertyAssertion",
            "--include-indirect", "true", "--output", str(pun_out),
        ])
        assert p_pun.returncode == 0, p_pun.stderr
        g_pun = Graph().parse(pun_out, format="turtle")
        unit_gets_manual = (SAF.unit_FL340_2291, SAF.hasManual, SAF.manual_fl340) in g_pun
        unit_is_alias_class = (SAF.unit_FL340_2291, RDF.type, SAF.fridge_alias) in g_pun
        alias_gets_manual = (SAF.fridge_alias, SAF.hasManual, SAF.manual_fl340) in g_pun

        lines.append("")
        lines.append("=== PART E: DIRECT SEMANTICS PUNNING ISOLATION (HERMIT) ===")
        lines.append(f"  Punning saf:Fridge as Class + ProductLine individual: HermiT consistent = True")
        lines.append(f"  Does unit_FL340_2291 inherit saf:hasManual from class IRI saf:Fridge? {unit_gets_manual}")
        lines.append(f"  Does owl:sameAs(fridge_alias, Fridge) equate class extensions under Direct Semantics? {unit_is_alias_class}")
        lines.append(f"  Does owl:sameAs propagate individual property hasManual to fridge_alias? {alias_gets_manual}")

        metrics["part_e"] = {
            "consistent": True,
            "unit_inherits_class_manual": bool(unit_gets_manual),
            "sameAs_equates_classes_under_direct_semantics": bool(unit_is_alias_class),
            "sameAs_propagates_individual_property": bool(alias_gets_manual),
        }

    return lines, metrics


def main() -> None:
    all_lines: List[str] = []
    all_metrics: Dict = {}

    la, ma = run_part_a()
    lb, mb = run_part_b()
    lcde, mcde = run_part_c_d_e()

    all_lines.extend(la)
    all_lines.extend(lb)
    all_lines.extend(lcde)
    all_metrics["part_a_tableau"] = ma
    all_metrics["part_b_el_consequence"] = mb
    all_metrics.update(mcde)

    out_text = "\n".join(all_lines) + "\n"
    (LAB_DIR / "run_output.txt").write_text(out_text, encoding="utf-8")
    (LAB_DIR / "metrics.json").write_text(json.dumps(all_metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out_text, end="")
    print(f"run_output.txt SHA-256: {hashlib.sha256(out_text.encode('utf-8')).hexdigest()}")


if __name__ == "__main__":
    main()
