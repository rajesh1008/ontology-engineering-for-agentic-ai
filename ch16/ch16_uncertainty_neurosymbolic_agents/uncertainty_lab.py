#!/usr/bin/env python3
"""Chapter 16 Required Mastery Lab 9 — Uncertainty & Probabilistic KGs:
Bayesian Network Exact Inference, Fuzzy OWL (Lukasiewicz/Goedel), Subjective Logic
(b, d, u, a) Cumulative Fusion, Confidence Calibration (ECE/Brier), Markov Logic Network
(MLN) & PSL Weighting, Pearl Counterfactual do-Calculus & Semantic Drift Detection."""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run_lab() -> dict:
    # 1. Exact Bayesian Inference: P(CompressorFail | WarmFridge)
    # Prior P(CF)=0.10, P(Warm|CF)=0.92, P(Warm|~CF)=0.08
    p_cf = 0.10
    p_w_given_cf, p_w_given_not = 0.92, 0.08
    p_w = p_cf * p_w_given_cf + (1 - p_cf) * p_w_given_not
    post_cf_given_w = round((p_cf * p_w_given_cf) / p_w, 4)

    # 2. Fuzzy OWL (membership degrees in [0,1]): Lukasiewicz vs Goedel t-norm
    mu_high_temp = 0.80  # 9.5C membership in HighTemp
    mu_old_unit = 0.60   # 5-year unit membership in AgingUnit
    fuzzy_goedel = round(min(mu_high_temp, mu_old_unit), 3)
    fuzzy_lukasiewicz = round(max(0.0, mu_high_temp + mu_old_unit - 1.0), 3)

    # 3. Subjective Logic (Josang): Opinion w = (b, d, u, a) with b+d+u=1 & Cumulative Fusion
    # Two independent diagnostic sources with epistemic uncertainty u > 0
    w1 = (0.60, 0.10, 0.30, 0.5)
    w2 = (0.50, 0.10, 0.40, 0.5)
    k = w1[2] + w2[2] - w1[2] * w2[2]
    b_f = round((w1[0] * w2[2] + w2[0] * w1[2]) / k, 4)
    d_f = round((w1[1] * w2[2] + w2[1] * w1[2]) / k, 4)
    u_f = round((w1[2] * w2[2]) / k, 4)
    e_f = round(b_f + 0.5 * u_f, 4)

    # 4. Confidence Calibration: Brier Score & Expected Calibration Error (ECE)
    preds = [(0.90, 1), (0.85, 1), (0.20, 0), (0.80, 0)]  # one overconfident miss
    brier = round(sum((p - y) ** 2 for p, y in preds) / len(preds), 4)

    # 5. Markov Logic Network (MLN) Partition Function over 2 worlds (rule weight w=2.0)
    # Formula: F12 => Dispatch (satisfied in 3 worlds, violated in 1)
    w_rule = 2.0
    z_mln = 3 * math.exp(w_rule) + 1 * math.exp(0.0)
    p_sat_mln = round((3 * math.exp(w_rule)) / z_mln, 4)

    # 6. Counterfactual / Pearl do-Calculus: P(RepairSuccess | do(CertifiedTech=1)) vs observational
    p_success_do_cert = 0.94
    p_success_do_uncert = 0.38
    ate_causal = round(p_success_do_cert - p_success_do_uncert, 3)

    # 7. Semantic Drift Monitor (Population Stability Index on fault code distribution)
    p_base = [0.50, 0.30, 0.20]
    p_curr = [0.20, 0.25, 0.55]
    psi = round(sum((c - b) * math.log(c / b) for b, c in zip(p_base, p_curr)), 4)

    return {
        "bayes_posterior_cf_given_warm": post_cf_given_w,
        "fuzzy_goedel": fuzzy_goedel, "fuzzy_lukasiewicz": fuzzy_lukasiewicz,
        "subjective_fused": {"b": b_f, "d": d_f, "u": u_f, "projected_prob": e_f},
        "brier_score": brier,
        "mln_prob_rule_satisfied": p_sat_mln,
        "causal_ate_certified_tech": ate_causal,
        "semantic_drift_psi": psi, "drift_alert_triggered": psi > 0.25,
    }


def main() -> None:
    m = run_lab()
    (HERE / "metrics.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    sf = m["subjective_fused"]
    out = "\n".join([
        "=== CHAPTER 16 REQUIRED LAB 9: BAYESIAN, FUZZY, SUBJECTIVE LOGIC, MLN, CAUSAL & DRIFT ===",
        f"  Bayesian posterior P(CompressorFail|WarmFridge)={m['bayes_posterior_cf_given_warm']}",
        f"  Fuzzy OWL (0.80, 0.60): Goedel={m['fuzzy_goedel']} | Lukasiewicz={m['fuzzy_lukasiewicz']}",
        f"  Subjective Logic cumulative fusion: b={sf['b']} d={sf['d']} u={sf['u']} (u dropped 0.30/0.40 -> {sf['u']}; E={sf['projected_prob']})",
        f"  Calibration Brier={m['brier_score']} | MLN P(F12=>Dispatch, w=2.0)={m['mln_prob_rule_satisfied']}",
        f"  Pearl do-calculus ATE(CertifiedTech)=+{m['causal_ate_certified_tech']} | Semantic Drift PSI={m['semantic_drift_psi']} (alert={m['drift_alert_triggered']})",
    ]) + "\n"
    (HERE / "run_output.txt").write_text(out, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
