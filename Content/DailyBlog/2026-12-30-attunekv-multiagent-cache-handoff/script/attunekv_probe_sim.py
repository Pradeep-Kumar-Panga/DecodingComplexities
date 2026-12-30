#!/usr/bin/env python3
"""
AttuneKV Suffix-Token Probing & Cache Allocation Simulation
===========================================================
Illustrative educational simulation demonstrating the dual-decision probing mechanism
introduced in AttuneKV (arXiv:2612.37607, ICLR 2027 by Lin et al.):

1. Suffix-token probing: A single receiver-owned suffix token (t_0) produces a query
   q_{t_0} that attends across transferred sender key-value (KV) states.
2. Dual signals from one forward:
   - Attention weight a_i serves as recomputation sensitivity (s_rec).
   - Local removal sensitivity r_i = (a_i / (1 - a_i)) * ||v_i - o||_2 ranks retention (s_ret).
3. Allocation:
   - R: Top b% recomputed positions (nominal b = 10%).
   - U: Top rho% retention positions (nominal rho = 50%) united with R (R subset U).

NOTE: This is a simplified illustrative simulation using synthetic embeddings to
demonstrate the mathematical mechanics of Eq. (1)-(7) from Lin et al. (2026).
Real-world systems evaluate full transformer layers with RoPE remapping on live models.
"""

import math
import random
from typing import List, Set, Tuple


def dot(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def vec_norm(a: List[float]) -> float:
    return math.sqrt(sum(x * x for x in a))


def vec_sub(a: List[float], b: List[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def vec_scale(a: List[float], s: float) -> List[float]:
    return [x * s for x in a]


def vec_add(a: List[float], b: List[float]) -> List[float]:
    return [x + y for x, y in zip(a, b)]


def softmax(scores: List[float]) -> List[float]:
    max_s = max(scores)
    exp_s = [math.exp(s - max_s) for s in scores]
    sum_exp = sum(exp_s)
    return [e / sum_exp for e in exp_s]


def simulate_attunekv(
    seq_len: int = 120,
    d_k: int = 64,
    recompute_budget: float = 0.10,
    retention_budget: float = 0.50,
    seed: int = 42,
) -> None:
    rng = random.Random(seed)

    # 1. Generate synthetic sender KV cache for incoming message M
    k_sender: List[List[float]] = []
    v_sender: List[List[float]] = []
    for _ in range(seq_len):
        k_sender.append([rng.gauss(0, 1) for _ in range(d_k)])
        v_sender.append([rng.gauss(0, 1) for _ in range(d_k)])

    # Inject salient reasoning positions (mimicking sparse attention in reasoning tasks)
    salient_positions = [14, 28, 45, 62, 89, 104]
    for idx in salient_positions:
        for d in range(d_k):
            k_sender[idx][d] += rng.gauss(2.4, 0.4)
            v_sender[idx][d] += rng.gauss(2.0, 0.4)

    # 2. Simulate context-dependent shift (true receiver KV under new prefix context)
    k_true: List[List[float]] = []
    v_true: List[List[float]] = []
    for i in range(seq_len):
        k_true.append([k_sender[i][d] + rng.gauss(0, 0.35) for d in range(d_k)])
        v_true.append([v_sender[i][d] + rng.gauss(0, 0.35) for d in range(d_k)])

    # 3. Simulate receiver-suffix token t_0 query vector
    # Aligns with salient reasoning tokens in the message context
    q_t0 = [rng.gauss(0, 1) for _ in range(d_k)]
    for d in range(d_k):
        salient_avg = sum(k_sender[p][d] for p in salient_positions[:3]) / 3.0
        q_t0[d] += salient_avg * 0.85
    q_norm = vec_norm(q_t0)
    q_t0 = [x / q_norm for x in q_t0]

    # 4. Forward single token t_0 over imported cache (Eq. 4)
    scale = 1.0 / math.sqrt(d_k)
    raw_scores = [dot(k_sender[i], q_t0) * scale for i in range(seq_len)]
    a = softmax(raw_scores)  # Attention weights a_i

    # Compute head output under imported cache: o = sum_i (a_i * v_i)
    o = [0.0] * d_k
    for i in range(seq_len):
        for d in range(d_k):
            o[d] += a[i] * v_sender[i][d]

    # 5. Compute dual selection signals from the single token forward
    # Recomputation sensitivity: s_rec = a_i (Eq. 2 & 6)
    s_rec = list(a)

    # Retention removal sensitivity: r_i = (a_i / (1 - a_i)) * ||v_i - o||_2 (Eq. 3, 5, 6)
    s_ret: List[float] = []
    for i in range(seq_len):
        diff = vec_sub(v_sender[i], o)
        diff_norm = vec_norm(diff)
        denom = max(1.0 - a[i], 1e-7)
        r_i = (a[i] / denom) * diff_norm
        s_ret.append(r_i)

    # 6. Allocate computation R and memory U (Eq. 7)
    num_recompute = math.ceil(recompute_budget * seq_len)
    num_retention = math.ceil(retention_budget * seq_len)

    ranked_rec = sorted(range(seq_len), key=lambda i: s_rec[i], reverse=True)
    R: Set[int] = set(ranked_rec[:num_recompute])

    ranked_ret = sorted(range(seq_len), key=lambda i: s_ret[i], reverse=True)
    U: Set[int] = set(ranked_ret[:num_retention]) | R
    realized_retention_ratio = len(U) / seq_len

    # 7. Evaluate Attention Output Fidelity under different handoff strategies
    # Ideal dense prefill output (ground truth receiver head output)
    raw_scores_true = [dot(k_true[i], q_t0) * scale for i in range(seq_len)]
    a_true = softmax(raw_scores_true)
    o_ideal = [0.0] * d_k
    for i in range(seq_len):
        for d in range(d_k):
            o_ideal[d] += a_true[i] * v_true[i][d]
    ideal_norm = vec_norm(o_ideal)

    # Strategy A: Direct KV Reuse (0% recomputation, 100% memory, imported uncorrected KV)
    err_direct = vec_norm(vec_sub(o, o_ideal)) / ideal_norm

    # Strategy B: AttuneKV (10% recomputation on R, retain U, drop M \ U)
    # Positions in R use true recomputed KV; positions in U \ R use imported KV
    u_list = sorted(list(U))
    scores_attune = []
    v_attune_sub = []
    for i in u_list:
        k_used = k_true[i] if i in R else k_sender[i]
        v_used = v_true[i] if i in R else v_sender[i]
        scores_attune.append(dot(k_used, q_t0) * scale)
        v_attune_sub.append(v_used)
    a_attune = softmax(scores_attune)
    o_attune = [0.0] * d_k
    for idx_u, i in enumerate(u_list):
        for d in range(d_k):
            o_attune[d] += a_attune[idx_u] * v_attune_sub[idx_u][d]
    err_attune = vec_norm(vec_sub(o_attune, o_ideal)) / ideal_norm

    # Strategy C: Random 50% Retention (without selective recomputation)
    rand_pool = list(range(seq_len))
    rng.shuffle(rand_pool)
    rand_indices = sorted(rand_pool[: len(U)])
    scores_rand = [dot(k_sender[i], q_t0) * scale for i in rand_indices]
    a_rand = softmax(scores_rand)
    o_rand = [0.0] * d_k
    for idx_r, i in enumerate(rand_indices):
        for d in range(d_k):
            o_rand[d] += a_rand[idx_r] * v_sender[i][d]
    err_rand = vec_norm(vec_sub(o_rand, o_ideal)) / ideal_norm

    # Strategy D: Recompute-Only (10% recomputation on R, 100% memory retained)
    scores_recomp = []
    v_recomp = []
    for i in range(seq_len):
        k_used = k_true[i] if i in R else k_sender[i]
        v_used = v_true[i] if i in R else v_sender[i]
        scores_recomp.append(dot(k_used, q_t0) * scale)
        v_recomp.append(v_used)
    a_recomp = softmax(scores_recomp)
    o_recomp = [0.0] * d_k
    for i in range(seq_len):
        for d in range(d_k):
            o_recomp[d] += a_recomp[i] * v_recomp[i][d]
    err_recomp = vec_norm(vec_sub(o_recomp, o_ideal)) / ideal_norm

    # Display report
    print("=" * 74)
    print("AttuneKV Dual-Decision Probe Simulation (Illustrative Model)")
    print(f"Message Length: {seq_len} tokens | Head Dimension: {d_k}")
    print(f"Target Recompute Budget (b): {recompute_budget * 100:.0f}% ({num_recompute} tokens)")
    print(f"Target Retention Budget (rho): {retention_budget * 100:.0f}% ({num_retention} tokens)")
    print(f"Realized Retained Subset (|U|): {len(U)} tokens ({realized_retention_ratio * 100:.1f}%)")
    print("-" * 74)
    print(f"{'Strategy':<26} | {'Recompute':<10} | {'Retained KV':<12} | {'Rel. Output Error':<16}")
    print("-" * 74)
    print(f"{'Dense Prefill (Ground Truth)':<26} | {'100.0%':<10} | {'100.0%':<12} | {'0.00% (Baseline)':<16}")
    print(f"{'Direct KV Reuse':<26} | {'0.0%':<10} | {'100.0%':<12} | {f'{err_direct * 100:.2f}%':<16}")
    print(f"{'Random 50% Retention':<26} | {'0.0%':<10} | {f'{realized_retention_ratio * 100:.1f}%':<12} | {f'{err_rand * 100:.2f}%':<16}")
    print(f"{'Recompute-Only (b=10%)':<26} | {f'{num_recompute / seq_len * 100:.1f}%':<10} | {'100.0%':<12} | {f'{err_recomp * 100:.2f}%':<16}")
    print(f"{'AttuneKV (b=10%, rho=50%)':<26} | {f'{num_recompute / seq_len * 100:.1f}%':<10} | {f'{realized_retention_ratio * 100:.1f}%':<12} | {f'{err_attune * 100:.2f}%':<16}")
    print("=" * 74)
    print("\nProbe Inspection Details:")
    overlap = len(R & set(ranked_ret[:num_retention]))
    print(f"- Overlap between Top-10% Recompute and Top-50% Retention: {overlap}/{len(R)} tokens")
    salient_in_R = len(set(salient_positions) & R)
    salient_in_U = len(set(salient_positions) & U)
    print(f"- Salient Reasoning Positions Captured in Recompute (R): {salient_in_R}/{len(salient_positions)}")
    print(f"- Salient Reasoning Positions Captured in Retention (U): {salient_in_U}/{len(salient_positions)}")
    salient_att = sum(a[p] for p in salient_positions)
    print(f"- Suffix Token Attention Mass on Salient Positions: {salient_att * 100:.2f}%")


if __name__ == "__main__":
    simulate_attunekv()
