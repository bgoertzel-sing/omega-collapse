# t-2026-12-04-omega-collapse-s0-metrics: S0c metrics, GO rule, blind judge

## Summary
S0c asked for the measurement side of the omega-collapse pilot: the paper's metrics, re-anchoring to interval 2, the pre-registered GO/NO-GO rule, and a blind quality judge with human calibration. All of it is built on branch `hive/t-2026-12-04-omega-collapse-s0-metrics` (11 commits on 26d0447, the last adds this report as docs/S0c_REPORT.md), with 47 unit tests passing. Each ported metric gives the same numbers as the paper's own code. Within-run, cross-run and divergence CSVs are byte-identical to the paper's scripts run unchanged. Vendi has a max difference of 0.0. The interval fixed-effects regression with Holm correction matches statsmodels to 1e-14. A known-answer canary runs through the production CLI (synthetic runs whose outcome is set by construction) and passes all 4 scenarios: GO, D≈P → NO-GO, judge worse → NO-GO, missing gate → stop. It also caught two real bugs, which are fixed. No paid API was used ($0 spent).

Still open, needing a person: (1) **Ben's verbatim goal sentence** for the judge's "interesting" criterion. A paraphrase of its three parts (new / related / stimulating) is in `judge.INTERESTING_CRITERION`; paste the exact sentence before the pilot. (2) **This host has no OpenAI key**, so neither the real text-embedding-3-large canary (≈ $0.06) nor the real judge call has run. The pipeline did run live end to end against the hive embedding endpoint (UAE-Large-V1) as a cross-check (see §4). (3) Three thresholds that the design leaves open are pre-registered in `go_rule.Thresholds`, with reasons, and need sign-off: A0 "late slope ≈ 0" is |slope| ≤ 0.02 per 100 rounds, the paper's GPT-4-mini range is taken as 0.09-0.20, and "B far above A" means B − A ≥ 0.06. (4) The 50-item human calibration needs about 2 h of a person's time. The sheet generator and the weighted κ are ready. (5) Two live runs with a real embedder suggest that seed-to-seed noise in the primary window metric can be as large as the 0.03 GO margin (synthetic text, so a warning, not a measurement). §4 recommends a guard for the pilot. The GO rule itself is unchanged and implemented as written.

## 1. What was built (repo omega-collapse, branch hive/t-2026-12-04-omega-collapse-s0-metrics)
| module | does | checked against |
|---|---|---|
| `metrics/semantic.py` (+`fake_embed.py`, `tools/ref_diff/`) | within-run (vs interval 1), divergence (vs previous), cross-run; `reanchored(v, 2)`; `late_window(101-200)` | the paper's 2 scripts run **unchanged** in a py3.10 venv on 3 synthetic 200-round logs (stub `openai`, same raw vectors): 9 CSVs byte-identical |
| `metrics/vendi.py` | rarefied normalized Vendi: m=30, 200 draws, seed 20260537, same RNG stream | paper `compute_rarefied_metrics`: max abs diff 0.0 (n = 30, 37, 55; all summary + QC fields) |
| `metrics/lexical.py` | paper tokeniser, cumulative types per 10 rounds; **added** `lexical_plateau` (late/early new-type ratio < 0.10) and 4-gram repetition rate | known-answer tests |
| `metrics/stats.py` | `y ~ C(arm, ref=B) + C(window)`, OLS, cluster-robust by run (CR1), t with G−1 df, Holm; numpy only (incomplete-beta t CDF) | paper `fit_clustered_ols` (statsmodels): coef/SE/p max diff 1.1e-14; Holm identical |
| `metrics/embed.py` | `CachedEmbeddings` (sha256(model+text) → .npy; cached = live byte for byte), **refuses** all-zero / non-finite / wrong-dim vectors, cost counter; paper utterance batching | tests |
| `metrics/utterances.py` | paper Vendi utterance parser; `read_transcript_jsonl` (INTERFACES s1) | tests |
| `eval/go_rule.py` | design s4 in order: gate → transfer → P check → GO / NO_GO_D_EQUALS_P / NO_GO, with reasons | 10 outcome tests |
| `eval/judge.py`, `eval/judge_runs.py` | blinding (names → Speaker n, also inside text; arm/move dropped; rounds renumbered), pairwise prompt, strict JSON (refuses anything else, 1 retry), both orders averaged (position bias cancels), idea dedup, pair plan vs B, 50-item stratified calibration sheet + private key, quadratic-weighted κ; runner writes `judge.json` per run, refuses a gpt-4o-mini judge | tests; κ == sklearn |
| `eval/pipeline.py` | CLI: `runs/*/transcript.jsonl` → paper log format → metrics.json + decision | canary |
| `eval/canary.py` | known-answer canary through the CLI | itself (4/4 PASS) |
| `docs/S0c.md` | module table, run-dir contract, commands | |

## 2. Choices the order left open (decided by the design's criteria)
- **Input format.** The harness writes `transcript.jsonl` (INTERFACES s1). The pipeline renders it to the paper simulator's print format, so the paper's own parsers (ported unchanged) read it. A test checks the round trip through all three paper parsers.
- **Gate input.** The S0 sanity gate ("abort if any embedding is all zeros or indexed < written") arrives as `runs/<id>/gate.json` `{seed, zero_embeddings, records_written, records_indexed}`, written by the harness (S0a). A run **without** gate.json fails the gate. It is never assumed OK. Contract in docs/S0c.md. S0a has to write this file.
- **Late window** = rounds 101-200 = windows 11-20. Re-anchored distance = 1 − cos(window k, window 2), from the paper's own window vectors. The paper's interval-1 anchoring is reported alongside (`within_late_first`).
- **A0 slope** = OLS slope of the interval-1 distance over windows 11-20, per 100 rounds.
- **Cross-run** per arm = 1 − the paper's weighted-mean pairwise cosine, averaged over late windows. With 2 seeds per arm in the pilot this is one pair.
- **Vendi RNG.** The paper runs one RNG stream across the whole cohort. Here each run gets a fresh `default_rng(20260537)`, so a run's score does not depend on which other runs are scored. The per-draw maths is unchanged and bit-exact.
- **Judge quality** = mean(coherence, interesting) on the 1-5 scale. That is the scale of the design's 0.3 non-inferiority margin. Idea count is kept separately (H2). Each pair is judged in both orders and the two verdicts are averaged. With 5 late windows per run that is 10 calls per non-B run, inside the design's ~20.
- **Lexical plateau** (the design says "an RL-style plateau is a fail" but gives no number): mean new word types per window in the late half < 0.10 × the early half (window 1 excluded).
- **No pandas/scipy/statsmodels** in the package: the host python has only numpy. Each port was diffed against the original library code in a separate venv (`s0c/refenv`).

## 3. Sanity gate: known-answer canary (docs/EXPERIMENT_SANITY_GATE.md)
`python3 -m omega_collapse.eval.canary --work DIR` builds the pilot layout of design s4 (A0 × 1, A/B/P/D × 2 seeds, 200 rounds, 3 speakers). Diversity is set by construction: each 12-word utterance has a set share of words never used before. It then runs the **production CLI** (`pipeline.main`, only the embedder swapped for the deterministic fake) and compares the decision with the known answer.

| scenario | D novelty vs others | expected | got |
|---|---|---|---|
| go | 0.5 vs 0.2 | GO (D − max(B,P) = +0.17 / +0.17) | GO |
| d_equals_p | 0.2 vs 0.2 | NO_GO_D_EQUALS_P (D − P = +0.013) | NO_GO_D_EQUALS_P |
| judge_worse | 0.5, judge 2.9 vs B 3.5 | NO_GO (judge_noninferior) | NO_GO |
| gate_missing | D_s1 without gate.json | STOP_HARNESS | STOP_HARNESS |

On the first try the canary failed 2 of 4. Both failures were real bugs, now fixed:
1. *Canary bug, but a real property of the paper's metric:* the fresh words contained digits. The paper's lexical tokeniser (`[a-z]+`, 2-20 chars) strips digits, so all "new" words collapsed into a few tokens and D showed a false lexical plateau. Fresh words are now letters only. **Note for the harness:** the paper's lexical metric ignores numbers and identifiers.
2. *Pipeline bug:* a run without gate.json crashed (seed unknown) instead of producing STOP_HARNESS. The seed now falls back to the `_s<N>` run-id suffix, and the run fails the gate as designed.

Per-run numbers in the GO scenario (fake embedder): A0 interval-1 late distance 0.134 (inside the 0.09-0.20 gate range), slope within ±0.02. D re-anchored 0.30-0.31 vs B/P 0.13-0.14. Vendi D 0.88 vs 0.66. Cross-run D 0.31 vs B 0.14. 4-gram repetition D 0.03 vs 0.43.

## 4. Live run with a real embedder (hive endpoint, UAE-Large-V1, 1024-d, $0)
This host has no OpenAI key, so the CLI was run live with `--cross-check-model WhereIsAI/UAE-Large-V1` against the hive embedding endpoint. That is the same code path as 3-large except for the model name and dimension. 5,740 texts were embedded, the cache filled, and the run resumed cleanly after an HTTP 429 (the client now retries up to 8 times, and the cache keeps finished work).

**Result on the canary's "go" runs: NO_GO_D_EQUALS_P, not GO.** Under the real embedder, D's random letter-string "fresh words" add no *semantic* diversity: re-anchored late distance D 0.073-0.075 vs B/P 0.08-0.09, and Vendi 0.062-0.066 for every arm. The lexical metrics still separate D (4-gram repetition 0.03 vs 0.43). This is the paper's own point (lexical explosion, semantic collapse), and it shows the pipeline does not mistake new tokens for new meaning. It also means the fake-embedder canary checks the plumbing and the decision logic. It does not validate the semantic scale.

**Second live run, with real words** (`canary/semantic_canary.py`). This time D's fresh words are real English words taken from the preprint (3,649 types, novelty 0.6 vs 0.1). Outcome: NO_GO_D_EQUALS_P again, and the numbers are informative:
- *Utterance-level* Vendi separates D clearly: 0.226-0.235 vs 0.119-0.122 for every other arm.
- *Window-level* distances do not: re-anchored late D 0.109 vs B 0.108-0.127 and P 0.114-0.124, and cross-run D 0.107 vs B 0.119. A 10-round window is embedded as one document (the paper's method). A word-soup document has the same gist whichever words it contains, so this metric measures topic/gist shift, not word novelty. That is what the paper intends, and it is why the canary cannot drive it.
- **Seed noise is about the size of the GO margin.** For identical conditions, re-anchored late distance differs between the two seeds by 0.064 (A: 0.178 vs 0.114), 0.020 (B) and 0.010 (P). The GO rule requires D − max(B, P) ≥ 0.03 in *both* seeds. If real transcripts are as noisy, the 2-seed pilot decision will be dominated by noise. This is synthetic text, so it is a warning, not a measurement. Recommendation (needs the design owner's decision, so the rule is unchanged): in the pilot, report the A-vs-B and seed-to-seed spread next to the margin, and if the spread is ≥ 0.03, use the interval-level regression (`stats.arm_regression`, D vs B and D vs P, Holm) or add a third seed before calling GO.

## 5. Cost
- Spent on this task: **$0** (no paid API; the live cross-check used the hive embedding endpoint).
- Pilot metrics with real 3-large: about 6k utterances + 180 window docs per 9-run pilot. The canary counter estimated $0.06 for 12-word utterances. Real utterances run to about 200 output tokens, so roughly ≈ 1.2M tokens ≈ **$0.16** per pilot, in line with the design's ≈ $0.1/run for metrics. The cache makes re-scoring free.
- Judge: 8 non-A0 runs × 10 calls × ≈ 4k tokens at a frontier price is ≈ $1.5 per pilot. The design estimate is ≈ $0.35/run.

## 6. How to run
```
cd omega-collapse && python3 -m unittest discover -s tests -t .          # 47 tests, ~2 s
python3 -m omega_collapse.eval.canary --work /tmp/s0c-canary              # 4 scenarios, ~2 min, offline
python3 -m omega_collapse.eval.judge_runs --runs-dir runs --model <non-OpenAI-family judge> --base-url <endpoint> --key-env JUDGE_API_KEY
OPENAI_API_KEY=... python3 -m omega_collapse.eval.pipeline --runs-dir runs --cache-dir cache/emb --out metrics.json
# cross-check with another embedder (bge / hive endpoint):
python3 -m omega_collapse.eval.pipeline ... --cross-check-model <model> --dim <d> --base-url <url> --key-env <VAR>
```
Interval-level regressions for the S2 main study: `metrics.stats.arm_regression(rows, ref="B", windows=range(11, 21))`, one row per (run, window).

## 7. Open items
1. Ben's verbatim goal sentence → `judge.INTERESTING_CRITERION` (paraphrase in place). Needs: Ben / whoever holds the sentence.
2. OpenAI key on the run host: a real 3-large canary (≈ $0.06) before the pilot, and the S0a simulator needs it anyway (design s4).
3. Judge model and endpoint: a non-OpenAI frontier model (ProtomegaTron's "different family"). The runner takes any OpenAI-compatible endpoint. Pick one and run 2 calls on the canary as a smoke test (≈ $0.05).
4. Seed noise vs the 0.03 GO margin (s4): decide whether the pilot adds the regression test or a 3rd seed when the seed spread is ≥ 0.03.
5. Sign-off on the 3 thresholds in `go_rule.Thresholds` (A0 slope ≤ 0.02/100 rounds, A0 range 0.09-0.20, transfer B − A ≥ 0.06). Freeze them before the pilot (pre-registration).
6. S0a must write `gate.json` per run (contract in docs/S0c.md).
7. Human calibration: `judge.calibration_set(excerpts, 50)` → sheet + private key. About 2 h of rating, then report κ.
8. Merge note: the S0b branch also creates empty `omega_collapse/__init__.py` and `tests/__init__.py`. Ours are identical (empty), so no add/add conflict.

## 8. Commits (branch hive/t-2026-12-04-omega-collapse-s0-metrics, base 26d0447)
d978f13 Vendi + lexical + utterance parser · f2a9dcb regression + Holm · c75f769 within/cross/divergence port + ref-diff harness + fixtures · 42267d0 GO rule · 283f560 jsonl reader · 1480428 judge · d0c5480 embedding cache · 7f2a913 pipeline CLI, judge runner, canary, docs/S0c.md · e6a1b7e cross-check embedder option · 56057d5 embedding-client retries for rate limits.
Evidence files on the host: `work/tmp/s0c/refcheck/{vendi_ref,stats_ref}.{py,log}`, `canary/run2.log`, `canary/live_uae_*.json`.

## Revision history
- v1 (this report): first submission.
