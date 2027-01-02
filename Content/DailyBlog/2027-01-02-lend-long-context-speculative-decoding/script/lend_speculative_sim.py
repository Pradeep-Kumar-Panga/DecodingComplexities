#!/usr/bin/env python3
"""
LEND Speculative Decoding Architecture & Memory Scaling Simulation
==================================================================
Companion script for Decoding Complexities Daily Brief (2027-01-02)
Topic: LEND: Ultra-Long-Context Speculative Decoding Needs Only One Reader
Reference: arXiv:2612.45079 (Lin et al., Dec 28, 2026)

NOTE: This is a standalone, deterministic illustrative simulation demonstrating
the architectural mechanics of LEND (Learn Near, Borrow Far) vs. standard parallel
drafters (DSpark / DFlash). Real-world benchmarks cited in the brief were
measured on NVIDIA H100 GPUs using SGLang and vLLM.
"""

import math
from typing import Dict, List, Tuple


def calculate_kv_cache_bytes(
    seq_len: int,
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    bytes_per_elem: int = 2,  # BF16
) -> int:
    """Calculates KV cache size in bytes for a given context length."""
    # 2 tensors (Keys, Values) * layers * heads * dim * tokens
    return 2 * num_layers * num_kv_heads * head_dim * seq_len * bytes_per_elem


def format_bytes(b: int) -> str:
    """Formats bytes into human-readable string."""
    if b >= 1024**3:
        return f"{b / (1024**3):.2f} GiB"
    if b >= 1024**2:
        return f"{b / (1024**2):.2f} MiB"
    if b >= 1024:
        return f"{b / 1024:.2f} KiB"
    return f"{b} B"


def softmax(scores: List[float]) -> List[float]:
    """Computes stable softmax over a list of floats."""
    max_s = max(scores)
    exp_s = [math.exp(s - max_s) for s in scores]
    sum_exp = sum(exp_s)
    return [e / sum_exp for e in exp_s]


def sigmoid(x: float) -> float:
    """Standard logistic sigmoid function."""
    return 1.0 / (1.0 + math.exp(-max(min(x, 20.0), -20.0)))


def simulate_lend_gated_fusion(
    is_needle_query: bool,
    head_dim: int = 64,
) -> Tuple[float, float, float]:
    """
    Simulates the interaction between near read and borrowed far read.
    Returns: (gate_value, far_attention_on_needle, combined_signal_strength)
    """
    # Synthetic representation for illustrative mechanics:
    # When generating an answer token requiring distant context (is_needle_query=True),
    # the borrowed reader head concentrates >70% of its attention mass on the needle position.
    far_attention_on_needle = 0.79 if is_needle_query else 0.02

    # Near read signal represents local grammatical/syntax confidence
    near_signal = 0.45

    # Gate computation: sigma(h_near * W_gate)
    # The near read's context (e.g. encountering "The password is [MASK]") modulates the gate
    raw_gate_logit = 1.8 if is_needle_query else -1.5
    gate_val = sigmoid(raw_gate_logit)

    # Gated fusion: o_l = rep(h_far) * sigma(h_near * W_gate) + h_near
    combined_signal = (far_attention_on_needle * gate_val) + near_signal
    return gate_val, far_attention_on_needle, combined_signal


def main() -> None:
    print("=" * 76)
    print(" LEND: Learn Near, Borrow Far — Architectural & Memory Simulation")
    print(" Paper: arXiv:2612.45079 (Xiaolin Lin et al., Dec 28, 2026)")
    print("=" * 76)

    # Architectural parameters for Qwen3.5-4B target and drafters (Appendix D & E)
    # Target: 36 layers, 32 Q-heads, 4 KV-heads (GQA)
    # Drafter: 5 draft layers, 16 Q-heads, 4 KV-heads (dim=256), block size B=8 (7 drafts)
    draft_layers = 5
    draft_kv_heads = 4
    draft_head_dim = 256  # 4 * 256 * 2 (K,V) * 2 bytes (BF16) * 5 layers = 20,480 bytes/token
    near_window_tokens = 128

    context_lengths = [4096, 32768, 65536, 131072, 1048576]

    print("\n[1] DRAFFER KV CACHE MEMORY CONSUMPTION SCALING (BF16)")
    print("-" * 76)
    print(f"{'Context Length':<16} | {'DSpark Full KV':<18} | {'LEND Fixed KV (W=128)':<22} | {'Reduction':<12}")
    print("-" * 76)

    lend_fixed_bytes = calculate_kv_cache_bytes(
        seq_len=near_window_tokens,
        num_layers=draft_layers,
        num_kv_heads=draft_kv_heads,
        head_dim=draft_head_dim,
    )

    for ctx in context_lengths:
        dspark_bytes = calculate_kv_cache_bytes(
            seq_len=ctx,
            num_layers=draft_layers,
            num_kv_heads=draft_kv_heads,
            head_dim=draft_head_dim,
        )
        reduction_pct = (1.0 - (lend_fixed_bytes / dspark_bytes)) * 100.0
        ctx_label = f"{ctx // 1024}K" if ctx < 1048576 else "1M"
        print(f"{ctx_label + ' tokens':<16} | {format_bytes(dspark_bytes):<18} | {format_bytes(lend_fixed_bytes):<22} | {reduction_pct:>9.2f}%")

    print("\nNote: LEND drafter KV cache remains invariant at ~2.5 MiB across all lengths.")
    print("At 1M context, full drafter caching requires ~20 GiB GPU memory per request.")

    print("\n[2] BORROWED READER ATTENTION & GATED FUSION MECHANICS")
    print("-" * 76)
    queries = [
        ("Retrieval Step (Needle lookup: 'What was the secret key?')", True),
        ("Fluency Step   (Local continuation: 'Therefore, the result')", False),
    ]

    for label, is_needle in queries:
        gate, far_attn, out_strength = simulate_lend_gated_fusion(is_needle)
        print(f"\nScenario: {label}")
        print(f"  • Borrowed Reader Attention on Target Needle: {far_attn * 100:.1f}%")
        print(f"  • Near Read Learned Gate σ(h_near · W_G):     {gate:.4f}")
        print(f"  • Fused Representation Output Signal:        {out_strength:.4f}")
        if is_needle:
            print("  --> Reader head routes distant factual evidence directly into draft layer.")
        else:
            print("  --> Gate attenuates far read; local sliding window governs next token.")

    print("\n[3] INFERENCE TIMING & SPECULATIVE DECODING SPEEDUP (SGLang H100)")
    print("-" * 76)
    print("Empirical benchmark summary from Lin et al., Tables 3, 5, 22, 23 (Qwen3.5-4B):")
    print(f"{'Context':<8} | {'Method':<12} | {'Tokens/Step':<13} | {'Draft Pass':<12} | {'Speedup over Target':<20}")
    print("-" * 76)

    benchmarks = [
        ("4K", "DSpark", "5.37 tok/step", "1.63 ms", "2.90x"),
        ("4K", "LendSpark", "5.60 tok/step", "1.89 ms", "2.88x"),
        ("128K", "DSpark", "1.31 tok/step", "4.12 ms", "0.85x (preemption stall)"),
        ("128K", "LongSpark", "3.36 tok/step", "2.26 ms", "2.40x"),
        ("128K", "LendSpark", "5.10 tok/step", "1.91 ms", "3.25x"),
        ("1M", "DSpark", "1.38 tok/step", "8.66 ms", "0.78x (net slowdown)"),
        ("1M", "LongSpark", "3.14 tok/step", "2.33 ms", "2.10x"),
        ("1M", "LendSpark", "4.13 tok/step", "1.97 ms", "3.28x (4.56 ms/token)"),
    ]

    for ctx, method, tok_step, pass_time, speedup in benchmarks:
        print(f"{ctx:<8} | {method:<12} | {tok_step:<13} | {pass_time:<12} | {speedup:<20}")

    print("-" * 76)
    print("Conclusion: LEND converts ultra-long-context speculative decoding from a memory-")
    print("and latency-limited liability into a steady 3.1x-3.4x throughput multiplier.")
    print("=" * 76)


if __name__ == "__main__":
    main()
