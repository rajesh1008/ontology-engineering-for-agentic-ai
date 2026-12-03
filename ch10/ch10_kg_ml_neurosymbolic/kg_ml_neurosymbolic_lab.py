#!/usr/bin/env python3
"""Chapter 10 Required Mastery Lab 10 — KG Embeddings (TransE with Negative Sampling &
Filtered Hits@k/MRR), Box Embeddings (EL++ containment), AMIE Rule Mining (PCA Confidence),
Differentiable Neuro-Symbolic Logic (Product t-norm / DeepProbLog-style) & Schema-Grounded NL-to-SPARQL."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run_lab() -> dict:
    rng = random.Random(42)
    # 1. TransE KG Embeddings trained with margin ranking loss + negative sampling & filtered Hits@1/MRR
    entities = ["anita", "vikram", "fl340", "aw7", "w_std", "w_ext", "pune", "mumbai"]
    rels = ["owns", "coveredBy", "inCity"]
    triples = [
        ("anita", "owns", "fl340"), ("vikram", "owns", "aw7"),
        ("fl340", "coveredBy", "w_std"), ("aw7", "coveredBy", "w_ext"),
        ("anita", "inCity", "pune"), ("vikram", "inCity", "mumbai"),
    ]
    all_set = set(triples)
    dim = 6
    E = {e: [rng.uniform(-0.5, 0.5) for _ in range(dim)] for e in entities}
    R = {r: [rng.uniform(-0.5, 0.5) for _ in range(dim)] for r in rels}

    def l2(h, r, t):
        return math.sqrt(sum((E[h][i] + R[r][i] - E[t][i]) ** 2 for i in range(dim)))

    lr, margin = 0.08, 1.0
    for _ in range(250):
        for h, r, t in triples:
            # Corrupt tail (negative sampling)
            neg_t = rng.choice([x for x in entities if (h, r, x) not in all_set])
            d_pos, d_neg = l2(h, r, t), l2(h, r, neg_t)
            if d_pos - d_neg + margin > 0:
                for i in range(dim):
                    gp = E[h][i] + R[r][i] - E[t][i]
                    gn = E[h][i] + R[r][i] - E[neg_t][i]
                    E[h][i] -= lr * (gp - gn)
                    R[r][i] -= lr * (gp - gn)
                    E[t][i] += lr * gp
                    E[neg_t][i] -= lr * gn

    # Filtered evaluation (exclude other true tails when ranking)
    ranks = []
    for h, r, t in triples:
        t_score = l2(h, r, t)
        better = sum(1 for cand in entities if cand != t and (h, r, cand) not in all_set and l2(h, r, cand) < t_score)
        ranks.append(better + 1)
    mrr = round(sum(1.0 / rk for rk in ranks) / len(ranks), 3)
    hits1 = round(sum(1 for rk in ranks if rk <= 1) / len(ranks), 3)

    # 2. EL++ Box Embeddings: geometric containment Box(Refrigerator) ⊆ Box(Appliance)
    box_appliance = ([0.0, 0.0], [10.0, 10.0])
    box_fridge = ([1.0, 1.5], [4.5, 5.0])
    box_customer = ([12.0, 12.0], [16.0, 16.0])

    def contains(outer, inner) -> bool:
        return all(outer[0][i] <= inner[0][i] and inner[1][i] <= outer[1][i] for i in range(2))

    def disjoint(b1, b2) -> bool:
        return any(b1[1][i] < b2[0][i] or b2[1][i] < b1[0][i] for i in range(2))

    # 3. AMIE-style Rule Mining (Head Coverage & PCA Confidence)
    # Candidate rule: owns(X, Y) ^ coveredBy(Y, W) => eligibleCustomer(X, W)
    body_pairs = {("anita", "w_std"), ("vikram", "w_ext"), ("rohan", "w_exp")}
    head_facts = {("anita", "w_std"), ("vikram", "w_ext")}
    # PCA denominator counts body pairs (x, w) where x has SOME head fact
    known_subjects = {x for x, _ in head_facts}
    pca_denom = sum(1 for x, w in body_pairs if x in known_subjects)
    support = len(body_pairs & head_facts)
    pca_conf = round(support / max(1, pca_denom), 3)
    head_cov = round(support / len(head_facts), 3)

    # 4. Differentiable Neuro-Symbolic Reasoning (DeepProbLog / Product t-norm)
    # Neural perception probabilities: P(fault=F12)=0.90, P(in_warranty)=0.85; Rule: free_repair :- F12 ^ in_warranty
    p_f12, p_warr = 0.90, 0.85
    p_free_product_tnorm = round(p_f12 * p_warr, 4)
    p_free_goedel_tnorm = round(min(p_f12, p_warr), 4)

    # 5. Schema-grounded NL-to-SPARQL constraint validator
    allowed_preds = {"saf:owns", "saf:coveredBy", "saf:serialNumber"}
    gen_bad = "SELECT ?x WHERE { ?x saf:hallucinatedProp ?y }"
    gen_good = "SELECT ?x WHERE { ?x saf:owns ?y . ?y saf:coveredBy ?w }"
    import re
    check_preds = lambda q: set(re.findall(r"saf:[A-Za-z0-9_]+", q)).issubset(allowed_preds)

    return {
        "transe_filtered_mrr": mrr,
        "transe_filtered_hits1": hits1,
        "box_fridge_in_appliance": contains(box_appliance, box_fridge),
        "box_appliance_disjoint_customer": disjoint(box_appliance, box_customer),
        "amie_pca_confidence": pca_conf,
        "amie_head_coverage": head_cov,
        "neurosymbolic_product_tnorm": p_free_product_tnorm,
        "neurosymbolic_goedel_tnorm": p_free_goedel_tnorm,
        "nl2sparql_bad_rejected": not check_preds(gen_bad),
        "nl2sparql_good_accepted": check_preds(gen_good),
    }


def main() -> None:
    m = run_lab()
    (HERE / "metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    out = "\n".join([
        "=== CHAPTER 10 REQUIRED LAB 10: KG EMBEDDINGS, BOX EMBEDDINGS, AMIE & NEURO-SYMBOLIC AI ===",
        f"  TransE (6-dim, neg sampling): filtered MRR={m['transe_filtered_mrr']} | filtered Hits@1={m['transe_filtered_hits1']}",
        f"  EL++ Box Embeddings: Fridge ⊑ Appliance={m['box_fridge_in_appliance']} | Appliance ⊓ Customer=⊥ ({m['box_appliance_disjoint_customer']})",
        f"  AMIE Rule Mining: support=2 | PCA_confidence={m['amie_pca_confidence']} | head_coverage={m['amie_head_coverage']}",
        f"  Differentiable Neuro-Symbolic (DeepProbLog/t-norm): product={m['neurosymbolic_product_tnorm']} | Goedel={m['neurosymbolic_goedel_tnorm']}",
        f"  Schema-grounded NL-to-SPARQL gate: bad_rejected={m['nl2sparql_bad_rejected']} | good_accepted={m['nl2sparql_good_accepted']}",
    ]) + "\n"
    (HERE / "run_output.txt").write_text(out, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
