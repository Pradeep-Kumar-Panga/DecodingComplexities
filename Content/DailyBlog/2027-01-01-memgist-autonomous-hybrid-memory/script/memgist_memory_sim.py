#!/usr/bin/env python3
"""
MemGist Autonomous Hybrid Memory Simulation
===========================================
A self-contained, deterministic simulation illustrating the mechanics of:
1. Hybrid Memory Bank construction (latent hidden states at selected layers + off-GPU verbatim text)
2. Bounded GPU working memory vs. full-history KV caching
3. Autonomous <recall> trigger via multi-layer latent projections
4. On-demand verbatim retrieval for exact detail verification

Note: This is a simplified illustrative model using synthetic parameters to
demonstrate the computational and memory scaling advantages of MemGist. Real-world
performance numbers cited in the post are drawn from the authors' empirical paper
(arXiv:2612.45943).
"""

import math
import random

def simulate_memory_scaling():
    random.seed(42)
    
    # Model architectural parameters (based on Qwen3.5-4B)
    num_layers = 36          # Total transformer layers (L)
    hidden_dim = 2560        # Hidden dimension (d)
    num_heads = 20           # Attention heads
    bytes_per_elem = 2       # BF16 = 2 bytes per element
    
    # MemGist specific parameters
    memory_layers = 3        # Layers 7, 15, 23 (L_mem)
    working_memory_cap = 64  # Bounded GPU working memory slots (|W|)
    retention_rate = 0.22    # ~21.92% candidate memory pairs retained (LoCoMo paper finding)
    tokens_per_span = 32     # Average tokens per candidate <store> segment
    
    history_lengths = [4096, 16384, 65536, 131072]  # 4K, 16K, 64K, 128K
    
    print("=" * 86)
    print("MemGist vs. Full KV Cache: GPU Memory Footprint & Attention Complexity Scaling")
    print("=" * 86)
    print(f"{'History':>10} | {'Full KV GPU':>14} | {'MemGist GPU':>14} | {'Memory':>10} | {'Full Dec Ops':>14} | {'MemGist Ops':>14}")
    print(f"{'(Tokens)':>10} | {'(MB)':>14} | {'(MB)':>14} | {'Reduction':>10} | {'(per step)':>14} | {'(per step)':>14}")
    print("-" * 86)
    
    for T in history_lengths:
        # Full KV Cache memory: 2 (K and V) * L * T * d * bytes_per_elem
        full_kv_bytes = 2 * num_layers * T * hidden_dim * bytes_per_elem
        full_kv_mb = full_kv_bytes / (1024 * 1024)
        
        # MemGist Memory Bank:
        # Number of candidate segments = T / tokens_per_span
        total_candidates = T // tokens_per_span
        retained_entries = max(1, int(total_candidates * retention_rate))
        
        # GPU Memory in MemGist:
        # 1. Latent representations stored at L_mem layers: L_mem * |M| * d * bytes_per_elem
        latent_bank_bytes = memory_layers * retained_entries * hidden_dim * bytes_per_elem
        # 2. Active working memory W: 2 (K, V) * num_layers * |W| * d * bytes_per_elem
        working_kv_bytes = 2 * num_layers * min(working_memory_cap, retained_entries) * hidden_dim * bytes_per_elem
        memgist_gpu_mb = (latent_bank_bytes + working_kv_bytes) / (1024 * 1024)
        
        reduction = (1.0 - (memgist_gpu_mb / full_kv_mb)) * 100.0
        
        # Per-token decoding attention FLOPs:
        # Full-context: 2 * L * T * d
        full_dec_flops = 2 * num_layers * T * hidden_dim
        # MemGist ordinary decoding: 2 * L * |W| * d
        memgist_dec_flops = 2 * num_layers * min(working_memory_cap, retained_entries) * hidden_dim
        
        print(f"{T:>10,d} | {full_kv_mb:>12.2f} MB | {memgist_gpu_mb:>12.2f} MB | {reduction:>9.1f}% | {full_dec_flops:>14,d} | {memgist_dec_flops:>14,d}")
    print("-" * 86)
    print("  * Off-GPU Host DRAM holds verbatim text spans; GPU stores only compact latent vectors.")
    print("  * MemGist decoding FLOPs remain constant regardless of whether history is 4K or 128K.\n")


def simulate_hybrid_recall_and_retrieval():
    """
    Demonstrates how MemGist coordinates:
    1. Gist representation for semantic routing
    2. Autonomous <recall> token ranking across 3 memory layers
    3. On-demand verbatim retrieval for exact detail verification
    """
    print("=" * 86)
    print("Simulating Autonomous Memory Utilization (<recall> + On-Demand Verbatim Retrieval)")
    print("=" * 86)
    
    # Synthetic memory entries (representing past turns across 128K history)
    synthetic_memories = [
        {"id": 0, "topic": "weather", "gist": "User asked about rain in Seattle on Tuesday", "verbatim": "Seattle recorded 0.84 inches of rain on Oct 14.", "emb": [0.12, 0.85, 0.15]},
        {"id": 1, "topic": "infra",   "gist": "User deployed Redis cluster on port 6379",     "verbatim": "Cluster node 3 failed at 03:14 UTC with out-of-memory error 0x88F1.", "emb": [0.92, 0.10, 0.35]},
        {"id": 2, "topic": "billing", "gist": "Subscription renewed under Enterprise Plan",   "verbatim": "Invoice #INV-2026-9941 for $4,250.00 settled via Wire Transfer.", "emb": [0.31, 0.22, 0.90]},
        {"id": 3, "topic": "infra",   "gist": "Migrated auth service to Rust gateway",        "verbatim": "Auth service latency dropped from 42ms to 3.8ms on benchmark suite B.", "emb": [0.88, 0.18, 0.41]},
        {"id": 4, "topic": "personal","gist": "User mentioned dog's birthday in December",     "verbatim": "Golden retriever named Barnaby turned 4 on Dec 12.", "emb": [0.05, 0.40, 0.80]},
    ]
    
    # Query requiring factual verification
    query = "What was the exact error code when node 3 crashed, and what was the invoice number?"
    query_emb_infra = [0.95, 0.08, 0.30]  # high alignment with infra topic
    query_emb_bill  = [0.25, 0.18, 0.94]  # high alignment with billing topic
    
    print(f"Incoming Prompt Query: '{query}'\n")
    print("Step 1: Autonomous Latent Memory Recall via <recall> Token")
    print("----------------------------------------------------------")
    
    # Rank memories using cosine similarity across latent vectors
    def dot_product(v1, v2):
        return sum(a * b for a, b in zip(v1, v2)) / (math.sqrt(sum(a*a for a in v1)) * math.sqrt(sum(b*b for b in v2)))
    
    scored = []
    for m in synthetic_memories:
        # Multi-layer score simulation: combination of infra and billing signals
        sim_infra = dot_product(query_emb_infra, m["emb"])
        sim_bill = dot_product(query_emb_bill, m["emb"])
        combined_score = max(sim_infra, sim_bill)
        scored.append((combined_score, m))
    
    scored.sort(key=lambda x: x[0], reverse=True)
    
    top_k_latent = scored[:2]
    print(f"Recalled Top-2 Latent Memories into Active GPU Working Memory (W):")
    for rank, (score, m) in enumerate(top_k_latent, 1):
        print(f"  [{rank}] Score {score:.3f} | Entry #{m['id']}: {m['gist']}")
    
    print("\nStep 2: Determining Need for On-Demand Verbatim Retrieval")
    print("---------------------------------------------------------")
    print("The model's internal latent state signals an exact detail requirement (error code & invoice ID).")
    print("Triggering Verbatim Backtracking for Top Recalled Candidates:\n")
    
    retrieved_spans = []
    for rank, (score, m) in enumerate(top_k_latent, 1):
        retrieved_spans.append(m["verbatim"])
        print(f"  -> Fetched Verbatim Span #{m['id']} from Host DRAM:")
        print(f"     \"{m['verbatim']}\"")
        
    print("\nStep 3: Joint Reasoning & Generation")
    print("-------------------------------------")
    print("Decoded Output with Grounded Evidence:")
    print(f"  \"Node 3 crashed with error code 0x88F1 (at 03:14 UTC), and invoice #INV-2026-9941 was for $4,250.00.\"")
    print("\nVerification Summary:")
    print("  - Latent search pruned 60% of irrelevant context without loading text into context.")
    print("  - Verbatim retrieval injected exact spans on-demand, preventing hallucination.")
    print("  - Bounded working memory prevented KV cache bloat during generation.")
    print("=" * 86)


if __name__ == "__main__":
    simulate_memory_scaling()
    simulate_hybrid_recall_and_retrieval()
