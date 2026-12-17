# S2 evaluation and arm R

This folder belongs to task t-2026-12-16-omega-collapse-arm-r-eval. The rule it applies is the S2 pre-registration in
ACCELERATED.md §4, as andy amended it on 2026-12-16. The code lives in `omega_harness/s2_eval.py`. Its module docstring
gives the full rule and marks every choice the text leaves open.

| File | What it does |
|---|---|
| `../../omega_harness/s2_eval.py` | Scores a results folder of runs (arm × topic × seed). Prints the tier (Full / Partial / Null) and the reason, every condition, and every metric twice (full and equal-utterance). Invalid runs make the headline PENDING_RERUN. |
| `on_topic_margin.py` | Computes the on-topic margin m from arm A and arm B runs: m = max(max(0, mean_A − mean_B), 2·sd_B). The script proposes this rule; cos and andy fix the final m at the freeze. |
| `local_embed.py` | Runs a sentence-transformers model locally with the OpenAI embeddings interface. Use it when the endpoint for the evaluation embedder can't be reached. |
| `arm_r_mock.py` | Runs arm R end to end on the vendored scaffold against a mock LLM, with real WMTM memory and D2's GoalChainer v2 core (`--core v2_native`). It writes `summary.json` with the kind counts and the norm checks. |

Arm R is D2's adapter (`omega_harness/drive.py`) with one method replaced. `omega_harness/drive_hook.py` holds
`RandomKindDrive` (a `drive.Drive` subclass whose `review()` takes the admissible set from D2's core and draws the kind
with `choose_kind_uniform`; everything else, including the sensors' `observe()`, `decide()` with D2's `TargetChooser`,
and `attempt()`, is Drive's code) and `DriveHook`, the one move hook for both D2 and R. The harness wrappers are in
`omega_harness/dthin.py` (`LazyD2`, `LazyR`, `drive_arm_config`, `arm_r_config`, `ARMS`). `tests/test_arm_r.py` runs D2
and R side by side with R's kind forced to D2's and requires identical moves, targets, sensor calls and core traffic
(reference core, and GoalChainer v2 when its runtime is on the host).

## Commands

    # S2, once the runs exist (text-embedding-3-large is the default embedder)
    python -m omega_harness.s2_eval --results <dir> --cache-dir <cache> --judge-dir <judge dir> --margin-file <m.json> --out s2.json
    # --margin-file takes on_topic_margin.py's output and refuses it unless its "embedder" is this evaluation's
    # embedder (an on-topic margin is a cosine difference and does not carry over between embedding spaces).
    # The committed provisional m (results/s2_eval/on_topic_margin_s1_ds.json) is on local:WhereIsAI/UAE-Large-V1, so
    # it is accepted only with --local-model WhereIsAI/UAE-Large-V1; a text-embedding-3-large evaluation needs m
    # recomputed with on_topic_margin.py on that embedder.
    # provisional m on the DeepSeek S1 A and B runs
    python tools/s2_eval/on_topic_margin.py --a results/s1_ds/transcripts/A_s{0,1,2} --b results/s1_ds/transcripts/B_s{0,1,2} \
        --cache-dir <cache> --local-model WhereIsAI/UAE-Large-V1 --out results/s2_eval/on_topic_margin_s1_ds.json
    # arm R mock run
    python tools/s2_eval/arm_r_mock.py --out results/arm_r_mock --rounds 30 --seed 3 --core v2_native
    # equal-utterance judge: keep the thinned runs, judge them with the S1 judge, then evaluate with them
    python -m omega_harness.s2_eval ... --write-equalized <eq dir>
    python -m omega_collapse.eval.judge_runs --runs-dir <eq dir> --base-url <u> --key-env JUDGE_API_KEY
    python -m omega_harness.s2_eval ... --judge-equal-dir <eq dir>
    # (or in one step: --write-equalized <eq dir> --judge-equal-model <m> --judge-base-url <u>)

The exit code is 0 when a tier is decided. It is 3 when the tier is not decidable (an arm is missing, or m was not
given) or when some runs are invalid.

## Choices open for the freeze

Each of these is a flag or a constant in `S2Rule`:

- **Margin test.** D2 beats X when the Holm-adjusted (over B, P, R) one-sided p for H0: D2 − X ≤ 0.03 is below α. An estimate of exactly 0.03 never passes. The zero-null p is printed as a diagnostic only.
- **Equal utterances per interval.** In each 10-round interval w every run keeps exactly k[w] utterances, k[w] being the smallest count of w over all runs evaluated (no floor). The evaluation checks the thinned counts and refuses any difference. An interval below Vendi's 30 is then short in every run alike, and score_run's short-window rule applies to all of them.
- **Equal-utterance judge metrics are recomputed, never copied.** Without a judge for the thinned runs they are reported as not computed, and the judge and idea conditions are NOT EVALUATED in the equal-utterance column.
- **Extractor and sensor failures count.** A controller turn is failed when its decision raised or when an extractor or sensor call failed since the previous decision.
- **α = 0.05.**
- **The conditions bind Partial too.** None of them involves R.
- **Cross-run diversity is computed per topic, then averaged over topics.**
- **The arm-level regression is the paper's.** It is y ~ C(arm) + C(window) with no topic term, on the late windows 11–20 of arms B, P, R and D2.
- **A controller arm with no failed-turn count is invalid.**
