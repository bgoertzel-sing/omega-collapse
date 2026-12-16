# S2 evaluation and arm R

This folder belongs to task t-2026-12-16-omega-collapse-arm-r-eval. The rule it applies is the S2 pre-registration in
ACCELERATED.md §4, as andy amended it on 2026-12-16. The code lives in `omega_harness/s2_eval.py`. Its module docstring
gives the full rule and marks every choice the text leaves open.

| File | What it does |
|---|---|
| `../../omega_harness/s2_eval.py` | Scores a results folder of runs (arm × topic × seed). Prints the tier (Full / Partial / Null) and the reason, every condition, and every metric twice (full and equal-utterance). Invalid runs make the headline PENDING_RERUN. |
| `on_topic_margin.py` | Computes the on-topic margin m from arm A and arm B runs: m = max(max(0, mean_A − mean_B), 2·sd_B). The script proposes this rule; cos and andy fix the final m at the freeze. |
| `local_embed.py` | Runs a sentence-transformers model locally with the OpenAI embeddings interface. Use it when the endpoint for the evaluation embedder can't be reached. |
| `arm_r_mock.py` | Runs arm R end to end on the vendored scaffold against a mock LLM, with real WMTM memory. It writes `summary.json` with the kind counts and the norm checks. |

Arm R is defined in `omega_collapse/memgoal/moves.py`, in the section after the original code: `admissible_targets` (the norm
filter), `TargetSampler` (STI weighting with a refractory cooldown), `choose_kind_uniform` and `ArmR`. Its harness wrapper is in
`omega_harness/dthin.py` (`LazyR`, `arm_r_config`, `ARMS`). Arm R is identical to D2 except for the kind choice only if
D2's adapter calls the same `admissible_targets` and `TargetSampler`.

## Commands

    # S2, once the runs exist (text-embedding-3-large is the default embedder)
    python -m omega_harness.s2_eval --results <dir> --cache-dir <cache> --judge-dir <judge dir> --margin-m <m> --out s2.json
    # provisional m on the DeepSeek S1 A and B runs
    python tools/s2_eval/on_topic_margin.py --a results/s1_ds/transcripts/A_s{0,1,2} --b results/s1_ds/transcripts/B_s{0,1,2} \
        --cache-dir <cache> --local-model WhereIsAI/UAE-Large-V1 --out results/s2_eval/on_topic_margin_s1_ds.json
    # arm R mock run
    python tools/s2_eval/arm_r_mock.py --out results/arm_r_mock --rounds 30 --seed 3

The exit code is 0 when a tier is decided. It is 3 when the tier is not decidable (an arm is missing, or m was not
given) or when some runs are invalid.

## Choices open for the freeze

Each of these is a flag or a constant in `S2Rule`:

- **Margin test.** With `point` (the default), D2 − X must be at least 0.03 and the Holm-adjusted two-sided p for D2 − X = 0 must be below α. With `shifted`, the Holm-adjusted one-sided p for H0: D2 − X ≤ 0.03 must be below α. Both are always computed.
- **α = 0.05.**
- **The conditions bind Partial too.** None of them involves R.
- **Cross-run diversity is computed per topic, then averaged over topics.**
- **The arm-level regression is the paper's.** It is y ~ C(arm) + C(window) with no topic term, on the late windows 11–20 of arms B, P, R and D2.
- **A controller arm with no failed-turn count is invalid.**
