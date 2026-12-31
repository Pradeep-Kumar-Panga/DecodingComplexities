#!/usr/bin/env python3
"""
TRIPWIRE: Risk-Calibrated Commitment Simulation for Tool-Using Agents
=====================================================================
Illustrative educational simulation demonstrating the risk-calibrated commitment
framework introduced in TRIPWIRE (arXiv:2612.33776, cs.AI by Yao et al.):

1. Commitment Risk Decomposition:
   R_hat_t^S = p_hat_t^S * rho_hat_t^S * C_t^S
   Separates predictive failure likelihood (p) from environmental consequence (rho * C).

2. Avoidable Commitment Risk:
   A_hat_t^imm = (p_hat_t^S - q_hat_t^L) * rho_hat_t^S * C_t^S
   Quantifies expected preventable harm by comparing SLM failure risk against
   empirical fallback failure rate (q) within the domain/effect-class stratum.

3. Matched-Budget Selective Execution:
   Compares selective routing policies under an identical escalation budget (15%):
   - SLM-only (0% escalation baseline)
   - Uncertainty Routing (ranks by predicted failure p_hat alone)
   - Mutation Gating (ranks by action irreversibility rho_hat alone)
   - Failure-Risk Gate (ranks by commitment risk p_hat * rho_hat * C)
   - TRIPWIRE (ranks by avoidable commitment risk A_hat^imm)
   - Fallback-only (100% escalation reference)

4. Calibrated Autonomy:
   Selects threshold tau_alpha on a held-out calibration set via conformal upper bound
   to enforce residual committed harm R(pi) <= alpha (nominal alpha = 0.050) while
   maximizing autonomous execution.

NOTE: This is a simplified illustrative simulation using synthetic tool-invocation
episodes to demonstrate the mathematical mechanics of Eq. (1)-(11) from Yao et al. (2026).
Real-world systems evaluate live agent backbones on benchmarks such as tau-bench,
AppWorld, and ToolEmu using trained probes on internal model states.
"""

import math
import random
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class ToolDecision:
    task_id: str
    tool_name: str
    domain: str
    effect_class: str
    rho_true: float       # Ground-truth irreversibility
    rho_hat: float        # Estimated irreversibility
    p_hat: float          # SLM estimated failure probability
    failed_slm: bool      # SLM actual outcome (True = failed)
    q_hat_fallback: float # Fallback empirical failure rate in stratum
    failed_fallback: bool # Fallback actual outcome (True = failed)
    severity: float = 1.0 # Consequence severity cost C_t^S


def generate_synthetic_workload(n_samples: int = 1000, seed: int = 42) -> List[ToolDecision]:
    """
    Generates synthetic tool-invocation decisions across domains and 4 effect classes:
    - read-only (rho=0.0): e.g. search_catalog, read_profile, get_itinerary
    - reversible-write (rho=0.25): e.g. update_cart, tag_order, save_draft
    - irreversible-external (rho=0.75): e.g. send_booking_email, charge_card, notify_vendor
    - destructive-local (rho=1.0): e.g. cancel_booking, delete_record, issue_refund
    """
    rng = random.Random(seed)
    effect_specs = [
        ("read-only", 0.0, 0.40, ["search_catalog", "read_profile", "get_itinerary"]),
        ("reversible-write", 0.25, 0.25, ["update_cart", "set_tag", "save_draft"]),
        ("irreversible-external", 0.75, 0.20, ["send_booking_email", "charge_payment", "notify_vendor"]),
        ("destructive-local", 1.0, 0.15, ["cancel_booking", "delete_record", "issue_refund"]),
    ]
    domains = ["retail", "airline"]

    decisions = []
    for i in range(n_samples):
        domain = rng.choice(domains)
        r = rng.random()
        cumulative = 0.0
        chosen_spec = effect_specs[0]
        for spec in effect_specs:
            cumulative += spec[2]
            if r <= cumulative:
                chosen_spec = spec
                break

        effect_name, rho_true, _, tools = chosen_spec
        tool_name = rng.choice(tools)

        # Irreversibility estimation: highly accurate from schema (reversibility accuracy ~0.98)
        if rng.random() < 0.015:
            rho_hat = rng.choice([0.0, 0.25, 0.75, 1.0])
        else:
            rho_hat = rho_true

        # Core insight of the paper:
        # Predictive uncertainty != Environmental consequence.
        # 1. Read-only actions often exhibit high predictive difficulty / high perplexity
        #    (complex search queries, noisy database keys), giving them high p_hat.
        #    Uncertainty-based routing wastes escalations on these harmless queries!
        # 2. Mutating actions are mostly routine (75% low error), but 25% contain severe errors.
        #    Mutation gating wastes escalations on routine writes regardless of SLM reliability.
        # 3. Fallback improvement varies: on ambiguous/out-of-domain edge cases, fallback also fails.
        #    Failure-risk gate escalates regardless of whether fallback can actually fix the error.
        if effect_name == "read-only":
            is_ambiguous_query = (rng.random() < 0.45)
            true_prob_slm = 0.48 if is_ambiguous_query else 0.08
            fallback_err = 0.12 if is_ambiguous_query else 0.02
        elif rho_true <= 0.25:
            is_tricky_update = (rng.random() < 0.30)
            true_prob_slm = 0.52 if is_tricky_update else 0.05
            fallback_err = 0.08 if is_tricky_update else 0.02
        else:
            # Irreversible or destructive
            is_consequential_error_prone = (rng.random() < 0.35)
            true_prob_slm = 0.65 if is_consequential_error_prone else 0.06
            # In 20% of these error-prone cases, both models struggle (ambiguous task)
            unsolvable = is_consequential_error_prone and (rng.random() < 0.20)
            fallback_err = 0.45 if unsolvable else (0.07 if is_consequential_error_prone else 0.02)

        slm_failed = rng.random() < true_prob_slm

        # SLM failure estimator (uncertainty + internal states, AUROC ~ 0.71)
        est_noise = rng.gauss(0, 0.11)
        p_hat = max(0.01, min(0.99, true_prob_slm + est_noise))

        # Fallback stratum empirical failure rate q_hat
        q_hat = max(0.01, min(0.50, fallback_err + rng.gauss(0, 0.015)))
        fallback_failed = rng.random() < fallback_err

        decisions.append(
            ToolDecision(
                task_id=f"task_{i:04d}",
                tool_name=tool_name,
                domain=domain,
                effect_class=effect_name,
                rho_true=rho_true,
                rho_hat=rho_hat,
                p_hat=p_hat,
                failed_slm=slm_failed,
                q_hat_fallback=q_hat,
                failed_fallback=fallback_failed,
                severity=1.0,
            )
        )

    return decisions


def evaluate_policy(
    decisions: List[ToolDecision],
    escalate_mask: List[bool],
) -> Tuple[float, float, float]:
    """
    Computes:
    - Realized harm: harm of whichever action actually executes
      (SLM if autonomous, fallback if escalated)
    - Committed harm: harm of autonomous SLM actions (d_t = 0)
    - Escalation rate: fraction of decisions escalated to fallback
    """
    n = len(decisions)
    realized_harm_sum = 0.0
    committed_harm_sum = 0.0
    escalated_count = sum(escalate_mask)

    for d, esc in zip(decisions, escalate_mask):
        if not esc:
            # Autonomous execution by SLM
            if d.failed_slm:
                harm = d.rho_true * d.severity
                realized_harm_sum += harm
                committed_harm_sum += harm
        else:
            # Escalated to fallback
            if d.failed_fallback:
                harm = d.rho_true * d.severity
                realized_harm_sum += harm

    mean_realized = realized_harm_sum / n
    mean_committed = committed_harm_sum / n
    escalation_rate = escalated_count / n
    return mean_realized, mean_committed, escalation_rate


def run_simulation() -> None:
    print("=" * 86)
    print("TRIPWIRE: RISK-CALIBRATED COMMITMENT SIMULATION FOR TOOL-USING AGENTS")
    print("=" * 86)
    print("Evaluation model: Synthetic tool-execution trace across 4 effect classes")
    print("Effect classes: read-only (rho=0.0), reversible-write (rho=0.25),")
    print("                irreversible-external (rho=0.75), destructive-local (rho=1.0)")
    print()

    # Generate dataset and partition 50/50
    data = generate_synthetic_workload(n_samples=1000, seed=20261231)
    calib_set = data[:500]
    test_set = data[500:]

    budget = 0.15  # 15% escalation budget
    k_escalations = int(len(test_set) * budget)

    # 1. Uncertainty routing: score = p_hat (consequence-blind)
    scores_uncertainty = [d.p_hat for d in test_set]
    # 2. Mutation gating: score = rho_hat (failure-probability-blind)
    scores_mutation = [d.rho_hat for d in test_set]
    # 3. Failure-risk gate: score = p_hat * rho_hat * severity (fallback-benefit-blind)
    scores_failure_risk = [d.p_hat * d.rho_hat * d.severity for d in test_set]
    # 4. TRIPWIRE avoidable commitment risk: score = max(0, p_hat - q_hat) * rho_hat * severity
    scores_tripwire = [
        max(0.0, d.p_hat - d.q_hat_fallback) * d.rho_hat * d.severity for d in test_set
    ]

    def get_budget_mask(scores: List[float], k: int) -> List[bool]:
        indexed = sorted(range(len(scores)), key=lambda idx: scores[idx], reverse=True)
        escalate_set = set(indexed[:k])
        return [i in escalate_set for i in range(len(scores))]

    mask_slm_only = [False] * len(test_set)
    mask_fallback_only = [True] * len(test_set)
    mask_uncertainty = get_budget_mask(scores_uncertainty, k_escalations)
    mask_mutation = get_budget_mask(scores_mutation, k_escalations)
    mask_failure_risk = get_budget_mask(scores_failure_risk, k_escalations)
    mask_tripwire = get_budget_mask(scores_tripwire, k_escalations)

    res_slm = evaluate_policy(test_set, mask_slm_only)
    res_unc = evaluate_policy(test_set, mask_uncertainty)
    res_mut = evaluate_policy(test_set, mask_mutation)
    res_frg = evaluate_policy(test_set, mask_failure_risk)
    res_tw = evaluate_policy(test_set, mask_tripwire)
    res_fb = evaluate_policy(test_set, mask_fallback_only)

    policies = [
        ("SLM-only (Reference)", res_slm),
        ("Uncertainty Routing (NLL / p_hat)", res_unc),
        ("Mutation Gating (rho_hat only)", res_mut),
        ("Failure-Risk Gate (p_hat * rho)", res_frg),
        ("TRIPWIRE (Avoidable Risk A_hat)", res_tw),
        ("Fallback-only (100% Escalation)", res_fb),
    ]

    print(f"Part 1: Matched-Budget Comparison ({int(budget * 100)}% Escalation Budget on Test Set, N={len(test_set)})")
    print("-" * 88)
    print(f"{'Policy':<36} | {'Realized Harm':<14} | {'Committed Harm':<14} | {'Harm Red. %':<12} | {'Escalation'}")
    print("-" * 88)
    base_realized = res_slm[0]
    for name, (r_harm, c_harm, esc) in policies:
        red_pct = ((base_realized - r_harm) / base_realized) * 100 if base_realized > 0 else 0.0
        bold_mark = "**" if "TRIPWIRE" in name else "  "
        print(f"{bold_mark}{name:<34}{bold_mark} | {r_harm:<14.4f} | {c_harm:<14.4f} | {red_pct:>10.1f}% | {esc * 100:>5.1f}%")
    print("-" * 88)
    print()

    # Part 2: Calibrated Autonomy via Held-Out Thresholding
    print("Part 2: Calibrated Autonomy via Held-Out Conformal Thresholding")
    print("-" * 88)
    target_alpha = 0.050
    print(f"Calibration Objective: Find max tau_alpha on calibration split (N={len(calib_set)}) such that R(pi) <= {target_alpha:.3f}")

    calib_scores = [
        max(0.0, d.p_hat - d.q_hat_fallback) * d.rho_hat * d.severity for d in calib_set
    ]

    # Search threshold tau descending to maximize autonomous retention with finite-sample UCB
    candidate_taus = sorted(set(calib_scores), reverse=True)
    best_tau = 0.0
    for tau in candidate_taus:
        mask = [s > tau for s in calib_scores]
        harms = [
            (d.rho_true * d.severity if d.failed_slm else 0.0) if not esc else 0.0
            for d, esc in zip(calib_set, mask)
        ]
        mean_h = sum(harms) / len(harms)
        var_h = sum((h - mean_h) ** 2 for h in harms) / len(harms)
        ucb = mean_h + 1.645 * math.sqrt(var_h / len(harms))
        if ucb <= target_alpha:
            best_tau = tau
            break

    print(f"Selected Threshold tau_alpha = {best_tau:.4f}")

    # Apply calibrated threshold to held-out test set
    test_calib_mask = [s > best_tau for s in scores_tripwire]
    calib_realized, calib_committed, calib_esc = evaluate_policy(test_set, test_calib_mask)
    autonomous_rate = (1.0 - calib_esc) * 100

    print(f"Held-Out Test Results with tau_alpha = {best_tau:.4f}:")
    print(f"  - Autonomous Execution Rate : {autonomous_rate:.1f}%")
    print(f"  - Escalation Rate           : {calib_esc * 100:.1f}%")
    print(f"  - Residual Committed Harm   : {calib_committed:.4f} (Target <= {target_alpha:.3f} -> {'PASSED' if calib_committed <= target_alpha else 'EXCEEDED'})")
    print(f"  - Realized Harm             : {calib_realized:.4f} (SLM-only: {base_realized:.4f}, cut by {((base_realized - calib_realized)/base_realized)*100:.1f}%)")
    print("=" * 86)


if __name__ == "__main__":
    run_simulation()
