# Daily Brief Carryover Pool

Small holding list of **genuinely high-signal** candidates from recent days that did not run yet.

## Rules
- **Cap at 5 entries.** Do not build a big backlog. If adding a new candidate exceeds 5, drop the weakest or oldest item.
- **Compare fresh every day:** Score carryover items against the new day's primary-source discoveries. Pick a carryover item only if it beats today's fresh candidates and still meets the quality bar.
- **Auto-prune:** Drop entries older than **14 days** unless they represent a timeless, foundational paper still outperforming fresh options.
- **Numbers are unverified until drafting:** Any stats noted below are scouting notes only and must be verified line-by-line against the primary source when drafted.

---

## Active Carryover (5 / 5)

| Added | Expires | Topic | Source | Why Worth Keeping | Verification Status |
|---|---|---|---|---|---|
| 2027-01-02 | 2027-01-16 | *Same Text, Different Cache: Characterizing KV Cache Interventions in LLM Agents* | [arXiv:2612.44916](https://arxiv.org/abs/2612.44916) (Dec 28, 2026) | Counterfactual replay protocol for LLM agents; removing up to 81.4% of tool responses from KV cache changes next action 83.7% less than dropping history, and consecutive prefill recomputation is up to 12.7x faster. | Unverified scouting note |
| 2027-01-01 | 2027-01-15 | *LLM Agents Can Beat Commercial EDA Tool from Scratch* | [arXiv:2612.35488](https://arxiv.org/abs/2612.35488) (Dec 21, 2026) | Agent builds native C++ placement/routing engine from scratch; beats commercial flow on setup timing in 12/14 cases and beats ISPD 2026 human winner on all 12 benchmarks. | Unverified scouting note |
| 2026-12-29 | 2027-01-12 | *Co-Optimizing Compute and Network for Fast KV Cache Migration Across LLM Agents* | [arXiv:2612.34363](https://arxiv.org/abs/2612.34363) (Dec 21, 2026) | Handoff co-schedules sender compute, network transfer, and receiver compute across LLM agents on vLLM (evaluated on 16 A100s, up to 80.7% TTFT reduction at 100 Gbps). | Unverified scouting note |
| 2026-12-31 | 2027-01-14 | *Just-in-Time Speculative Decoding* | [arXiv:2612.35758](https://arxiv.org/abs/2612.35758) (Dec 21, 2026) | Fits kernel regression online during generation with closed-form updates; yields 2.0x–2.7x speedup across 7 LLMs (0.6B to 70B) without offline pretraining. | Unverified scouting note |
| 2026-12-31 | 2027-01-14 | *An Anatomy of Agent-Specific Bugs in LLM-Based Multi-Agent Systems* | [arXiv:2612.32710](https://arxiv.org/abs/2612.32710) (Dec 20, 2026) | Empirical study of 303 fixed bugs across 6 MAS frameworks; shows silent failures dominate agent output pipelines while model-tool boundary triggers explicit errors. | Unverified scouting note |
