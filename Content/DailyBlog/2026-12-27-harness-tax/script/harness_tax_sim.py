# Harness tax simulation -- why the wrapper around an LLM coding agent
# can cost 2-3x more without changing how well the model codes.
#
# Illustrative token-accounting model inspired by HarnessTax (arXiv:2612.05657).
# Uses standard library only; no API key required.

CACHE_READ_RATE = 0.10  # Typical prompt-cache read price vs. full input price (10%)


def simulate_run(
    prefix_tokens: int,
    task_tokens: int,
    turns: int,
    tool_output_per_turn: int,
    assistant_tokens_per_turn: int,
    use_cache: bool = True,
) -> dict:
    """Compute billed input-token equivalents for a single agent loop."""
    total_raw_prefix = 0
    total_raw_context = 0
    total_billed_input_eq = 0.0
    history = 0

    for t in range(turns):
        static_prefix = prefix_tokens + task_tokens
        total_raw_prefix += static_prefix
        total_raw_context += history

        if use_cache and t > 0:
            # Static prefix and prior turns are mostly cache hits; only new delta is full price.
            prev_step_new = tool_output_per_turn + assistant_tokens_per_turn
            cached_tokens = static_prefix + (history - prev_step_new)
            total_billed_input_eq += cached_tokens * CACHE_READ_RATE + prev_step_new
        else:
            total_billed_input_eq += static_prefix + history

        history += assistant_tokens_per_turn + tool_output_per_turn

    return {
        "raw_prefix": total_raw_prefix,
        "raw_context": total_raw_context,
        "raw_total": total_raw_prefix + total_raw_context,
        "billed_eq": total_billed_input_eq,
    }


def main():
    task_tokens = 600
    assistant_per_turn = 300
    tool_out_per_turn = 1_200

    # Minimal 4-tool harness vs. heavy 23-tool harness (order of magnitude from paper).
    minimal_prefix = 2_500
    heavy_prefix = 33_500

    print("=== 1. Short task (6 turns): the prefix tax ===")
    for cached in (False, True):
        m = simulate_run(minimal_prefix, task_tokens, 6, tool_out_per_turn, assistant_per_turn, use_cache=cached)
        h = simulate_run(heavy_prefix, task_tokens, 6, tool_out_per_turn, assistant_per_turn, use_cache=cached)
        mode = "with 10% cache reads" if cached else "no caching"
        print(f"  {mode:21s} -> minimal: {m['billed_eq']:9,.0f} eq | heavy: {h['billed_eq']:9,.0f} eq | ratio: {h['billed_eq'] / m['billed_eq']:.2f}x")

    print("\n=== 2. Long task (40 turns): accumulated context grows as N*(N-1)/2 ===")
    long_m = simulate_run(minimal_prefix, task_tokens, 40, tool_out_per_turn, assistant_per_turn, use_cache=True)
    long_h = simulate_run(heavy_prefix, task_tokens, 40, tool_out_per_turn, assistant_per_turn, use_cache=True)
    halved_h = simulate_run(heavy_prefix, task_tokens, 40, 600, assistant_per_turn, use_cache=True)
    print(f"  minimal raw prefix:      {long_m['raw_prefix']:10,} | raw context: {long_m['raw_context']:10,} tokens")
    print(f"  heavy   raw prefix:      {long_h['raw_prefix']:10,} | raw context: {long_h['raw_context']:10,} tokens")
    print(f"  billed eq (minimal):     {long_m['billed_eq']:10,.0f}")
    print(f"  billed eq (heavy):       {long_h['billed_eq']:10,.0f}  ({long_h['billed_eq'] / long_m['billed_eq']:.2f}x minimal)")
    print(f"  billed eq (heavy+half):  {halved_h['billed_eq']:10,.0f}  ({halved_h['billed_eq'] / long_h['billed_eq']:.2f}x of heavy at 1,200)")

    print("\n=== 3. Subagent fan-out (1 main loop + 3 helper subagents, 8 turns each) ===")
    main_loop = simulate_run(heavy_prefix, task_tokens, 12, tool_out_per_turn, assistant_per_turn, use_cache=True)
    subagent = simulate_run(heavy_prefix, task_tokens, 8, tool_out_per_turn, assistant_per_turn, use_cache=True)
    total_with_subs = main_loop["billed_eq"] + 3 * subagent["billed_eq"]
    print(f"  main loop only:       {main_loop['billed_eq']:10,.0f} eq")
    print(f"  + 3 subagents:        {total_with_subs:10,.0f} eq  ({total_with_subs / main_loop['billed_eq']:.2f}x main loop alone)")


if __name__ == "__main__":
    main()
