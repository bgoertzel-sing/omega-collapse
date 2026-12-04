# t-2026-12-04-omega-collapse-s0-metrics: S0c metrics, GO rule, blind judge

## Summary
S0c asked for the measurement side of the omega-collapse pilot: the paper's metrics, re-anchoring to interval 2, the pre-registered GO/NO-GO rule, and a blind quality judge with an agreement check. Review 1 failed v1 for two gaps: there was no judge repeatability number, and the paper's IID unigram reference was not ported. v2 fixes both and every other finding. A new `judge.repeatability()` routine (CLI `judge_runs --repeat-check`) sends identical prompts several times and reports the judge's self-agreement. It ran live at $0 on the hive endpoint with a non-OpenAI judge (deepseek-v4-flash): 4 pairs × 3 identical calls, exact score agreement 0.94, within-1 agreement 1.00, weighted κ 0.985, same preference every time. The test set is easy, so this is an upper bound; the routine re-measures on the pilot's own excerpts. The unigram reference is ported and matches the paper's script, run unchanged, to 7e-15. A run with a few short windows is now a per-run failure with a reason instead of a crash. The gate.json/judge.json contract is in the shared docs/INTERFACES.md. The judge refuses the whole OpenAI family. The live-run evidence is now in the repo. Branch `hive/t-2026-12-04-omega-collapse-s0-metrics` (23 commits on 26d0447; the last adds this report as docs/S0c_REPORT.md), 57 unit tests pass, and the canary passes 6/6 through the production CLI. All metric ports still give the paper's numbers (byte-identical CSVs, Vendi diff 0.0, regression 1e-14). $0 spent.

Still open, needing a person (details in §7): (1) Ben's verbatim goal sentence for the judge's "interesting" criterion (a paraphrase is in place). (2) An OpenAI key for the real text-embedding-3-large canary (≈ $0.06). (3) Which judge the pilot uses. deepseek-v4-flash on the hive endpoint works today at $0; a frontier judge needs a name and key. (4) Sign-off on 3 pre-registered thresholds. (5) About 2 h of human rating for the 50-item calibration. (6) Synthetic live runs suggest seed noise may be as large as the 0.03 GO margin; §4 recommends a guard, and the rule itself is unchanged.

## 1. What was built (repo omega-collapse, branch hive/t-2026-12-04-omega-collapse-s0-metrics)
| module | does | checked against |
|---|---|---|
| `metrics/semantic.py` (+`fake_embed.py`, `tools/ref_diff/`) | within-run (vs interval 1), divergence (vs previous), cross-run; `reanchored(v, 2)`; `late_window(101-200)` | the paper's 2 scripts run **unchanged** in a py3.10 venv on 3 synthetic 200-round logs (stub `openai`, same raw vectors): 9 CSVs byte-identical |
| `metrics/vendi.py` | rarefied normalized Vendi: m=30, 200 draws, seed 20260537, same RNG stream | paper `compute_rarefied_metrics`: max abs diff 0.0 (n = 30, 37, 55; all summary + QC fields) |
| `metrics/lexical.py` | paper tokeniser, cumulative types per 10 rounds; **added** `lexical_plateau` (late/early new-type ratio < 0.10) and 4-gram repetition rate | known-answer tests |
| `metrics/unigram.py` **(v2)** | IID unigram reference: observed new types per 100 tokens vs the expectation under IID draws from the run's own unigram distribution; per interval and per segment (pilot: early 1-5, late 11-20) | the paper's `analyze_unigram_baseline.py` imported **unchanged** (`tools/ref_diff/unigram_ref.py`): 3 synth 200-round logs + 3 Zipf 1000-round streams, 5,457 values, max abs diff 7e-15 |
| `metrics/stats.py` | `y ~ C(arm, ref=B) + C(window)`, OLS, cluster-robust by run (CR1), t with G−1 df, Holm; numpy only (incomplete-beta t CDF) | paper `fit_clustered_ols` (statsmodels): coef/SE/p max diff 1.1e-14; Holm identical |
| `metrics/embed.py` | `CachedEmbeddings` (sha256(model+text) → .npy; cached = live byte for byte), **refuses** all-zero / non-finite / wrong-dim vectors, cost counter; paper utterance batching | tests |
| `metrics/utterances.py` | paper Vendi utterance parser; `read_transcript_jsonl` (INTERFACES s1) | tests |
| `eval/go_rule.py` | design s4 in order: gate → transfer → P check → GO / NO_GO_D_EQUALS_P / NO_GO, with reasons | 10 outcome tests |
| `eval/judge.py`, `eval/judge_runs.py` | blinding (names → Speaker n, also inside the text, case-insensitive since v2; arm/move dropped; rounds renumbered), pairwise prompt, strict JSON (refuses anything else, 1 retry), both orders averaged (position bias cancels), idea dedup, pair plan vs B, 50-item stratified calibration sheet + private key, quadratic-weighted κ. **v2:** `repeatability()` re-sends identical prompts and reports self-agreement; `judge_runs --repeat-check N` writes `judge_repeatability.json`. The runner writes `judge.json` per run and refuses any OpenAI-family judge (gpt-*, o1-o9, chatgpt, openai/*, incl. gpt-oss) | tests; κ == sklearn |
| `eval/pipeline.py` | CLI: `runs/*/transcript.jsonl` → paper log format → metrics.json + decision | canary |
| `eval/canary.py` | known-answer canary through the CLI | itself (6/6 PASS) |
| `docs/S0c.md`, `docs/INTERFACES.md` §6 **(v2)** | module table, commands, comparability notes; the gate.json / judge.json contract in the shared interfaces file | |
| `tools/live_check/` **(v2)** | live scripts and their outputs (UAE canaries, judge repeatability), so §4 can be re-checked | |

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
- **Vendi RNG (v2 detail, review finding 6).** The pipeline also scores only windows 11-20, so even inside a run the draws differ from the paper's windows 1-20 stream. Review 1 measured at most 9e-4 in mean_norm_vendi on 33-utterance windows. The pilot's windows have exactly 30 utterances, where rarefaction is deterministic and the difference is 0. Kept, and documented in docs/S0c.md.
- **Short windows (v2, finding 3).** 3 agents × 10 rounds gives exactly m = 30 utterances, so one lost turn used to crash the whole command. Now each window still refuses to pad: a window with fewer than 30 utterances is left out of the run's Vendi mean and listed in `vendi_short_windows`. If more than 2 of the 10 late windows are short, the run is unscorable. It is listed in `failed_runs` with a reason, and the decision is STOP_HARNESS naming it, because a 2-seed pilot that is missing a run is a different design. The limit of 2 keeps Vendi on ≥ 8 windows.
- **Repeatability measure (v2, finding 1).** The same prompt (same pair, same order) is sent 3 times at temperature 0, as in the pilot. Each repeat is compared with the first on every 1-5 score: exact agreement, within-1 agreement, quadratic-weighted κ, mean |Δ quality| per excerpt, and agreement of the more-interesting choice. Same order every time, so this measures pure judge noise; position bias is cancelled separately by both-order averaging.
- **Judge family (v2, finding 5).** Any OpenAI-family model is refused (the agents are gpt-4o-mini): gpt-*, o1-o9, chatgpt, davinci/babbage/codex and anything under `openai/`, including gpt-oss.
- **Unigram segments (v2, finding 2).** The paper's early 1-20 / late 81-100 need 1000 rounds. The pilot has 200, so the segments are a parameter, set to early 1-5 / late 11-20. The result is reported per run in metrics.json and is not part of the GO rule.

## 3. Sanity gate: known-answer canary (docs/EXPERIMENT_SANITY_GATE.md)
`python3 -m omega_collapse.eval.canary --work DIR` builds the pilot layout of design s4 (A0 × 1, A/B/P/D × 2 seeds, 200 rounds, 3 speakers). Diversity is set by construction: each 12-word utterance has a set share of words never used before. It then runs the **production CLI** (`pipeline.main`, only the embedder swapped for the deterministic fake) and compares the decision with the known answer.

| scenario | D novelty vs others | expected | got |
|---|---|---|---|
| go | 0.5 vs 0.2 | GO (D − max(B,P) = +0.17 / +0.17) | GO |
| d_equals_p | 0.2 vs 0.2 | NO_GO_D_EQUALS_P (D − P = +0.013) | NO_GO_D_EQUALS_P |
| judge_worse | 0.5, judge 2.9 vs B 3.5 | NO_GO (judge_noninferior) | NO_GO |
| gate_missing | D_s1 without gate.json | STOP_HARNESS | STOP_HARNESS |
| one_short_window **(v2)** | as go, one turn dropped in round 150 of D_s0 | GO (window 15 skipped and listed) | GO |
| three_short_windows **(v2)** | as go, a turn dropped in 3 late windows of B_s1 | STOP_HARNESS (B_s1 unscorable, named) | STOP_HARNESS |

On the first try (v1) the canary failed 2 of 4. Both failures were real bugs, now fixed:
1. *Canary bug, but a real property of the paper's metric:* the fresh words contained digits. The paper's lexical tokeniser (`[a-z]+`, 2-20 chars) strips digits, so all "new" words collapsed into a few tokens and D showed a false lexical plateau. Fresh words are now letters only. **Note for the harness:** the paper's lexical metric ignores numbers and identifiers.
2. *Pipeline bug:* a run without gate.json crashed (seed unknown) instead of producing STOP_HARNESS. The seed now falls back to the `_s<N>` run-id suffix, and the run fails the gate as designed.

Per-run numbers in the GO scenario (fake embedder): A0 interval-1 late distance 0.134 (inside the 0.09-0.20 gate range), slope within ±0.02. D re-anchored 0.30-0.31 vs B/P 0.13-0.14. Vendi D 0.88 vs 0.66. Cross-run D 0.31 vs B 0.14. 4-gram repetition D 0.03 vs 0.43.

## 4. Live run with a real embedder (hive endpoint, UAE-Large-V1, 1024-d, $0)
This host has no OpenAI key, so the CLI was run live with `--cross-check-model WhereIsAI/UAE-Large-V1` against the hive embedding endpoint. That is the same code path as 3-large except for the model name and dimension. 5,740 texts were embedded, the cache filled, and the run resumed cleanly after an HTTP 429 (the client now retries up to 8 times, and the cache keeps finished work).

**Result on the canary's "go" runs: NO_GO_D_EQUALS_P, not GO** (`tools/live_check/uae_crosscheck/live_uae_go.json` + log). Under the real embedder, D's random letter-string "fresh words" add no *semantic* diversity: re-anchored late distance D 0.073-0.075 vs B/P 0.08-0.09, and Vendi 0.062-0.066 for every arm. The lexical metrics still separate D (4-gram repetition 0.03 vs 0.43). This is the paper's own point (lexical explosion, semantic collapse), and it shows the pipeline does not mistake new tokens for new meaning. It also means the fake-embedder canary checks the plumbing and the decision logic. It does not validate the semantic scale.

**Second live run, with real words** (`canary/semantic_canary.py`). This time D's fresh words are real English words taken from the preprint (3,649 types, novelty 0.6 vs 0.1). Outcome: NO_GO_D_EQUALS_P again, and the numbers are informative:
- *Utterance-level* Vendi separates D clearly: 0.226-0.235 vs 0.119-0.122 for every other arm.
- *Window-level* distances do not: re-anchored late D 0.109 vs B 0.108-0.127 and P 0.114-0.124, and cross-run D 0.107 vs B 0.119. A 10-round window is embedded as one document (the paper's method). A word-soup document has the same gist whichever words it contains, so this metric measures topic/gist shift, not word novelty. That is what the paper intends, and it is why the canary cannot drive it.
- **Seed noise is about the size of the GO margin.** For identical conditions, re-anchored late distance differs between the two seeds by 0.064 (A: 0.178 vs 0.114), 0.020 (B) and 0.010 (P). The GO rule requires D − max(B, P) ≥ 0.03 in *both* seeds. If real transcripts are as noisy, the 2-seed pilot decision will be dominated by noise. This is synthetic text, so it is a warning, not a measurement. Recommendation (needs the design owner's decision, so the rule is unchanged): in the pilot, report the A-vs-B and seed-to-seed spread next to the margin, and if the spread is ≥ 0.03, use the interval-level regression (`stats.arm_regression`, D vs B and D vs P, Holm) or add a third seed before calling GO.

## 4b. Judge repeatability, live (v2, acceptance 3)
`tools/live_check/judge_repeat_live.py`. A generator model (gemma-4-31b, which is not used as a judge) wrote 6 three-speaker, 30-turn dialogues on 3 topics. For each topic there is one lively dialogue (new ideas build on each other) and one collapsed dialogue (agreeable restating), so the judge sees a real quality spread. Each dialogue becomes a blinded late-window excerpt, built with the production `blind_excerpt`. There are 4 pairs: 3 lively-vs-collapsed and 1 lively-vs-lively. Each pair's identical prompt goes to the judge 3 times at temperature 0. Judge: deepseek-v4-flash on the hive endpoint (non-OpenAI, $0). A second judge (qwen3.8-27b) was started but ran at about 1 call/min on the endpoint, so it was stopped and is not reported. A sanity check also runs one both-order judgment of each lively-vs-collapsed pair.

| judge | pairs × repeats | score items | calls | exact agreement | within-1 | weighted κ | mean / max abs Δ quality | preference agreement | lively beats collapsed (both orders) |
|---|---|---|---|---|---|---|---|---|---|
| deepseek-v4-flash | 4 × 3 | 32 | 13 (1 retry) | **0.94** | 1.00 | **0.985** | 0.06 / 0.5 | 1.00 | 3/3 |

Caveat: the scores sit near the ends of the scale. Coherence is mostly 5; "interesting" is 5 for lively and 1-2 for collapsed. This set is easy, so the agreement is an upper bound. deepseek's only disagreements were one "interesting" 2 vs 1 and one coherence 5 vs 4, and the lively-vs-lively pair repeated exactly. Real pilot excerpts, from arms that differ less, will be harder. The pilot procedure (docs/S0c.md) therefore runs `judge_runs --repeat-check 4 --repeats 3` on the pilot's own excerpts before scoring, and reports that number next to κ vs humans.

Files: `tools/live_check/data/` (dialogues.json, repeatability_<judge>.json with every score, judge_log.jsonl with token counts).

## 5. Cost
- Spent on this task: **$0** (no paid API). The live embedding cross-check and the live judge repeatability check (v2) both used the hive endpoint, which is not billed per call.
- Pilot metrics with real 3-large: about 6k utterances + 180 window docs per 9-run pilot. The canary counter estimated $0.06 for 12-word utterances. Real utterances run to about 200 output tokens, so roughly ≈ 1.2M tokens ≈ **$0.16** per pilot, in line with the design's ≈ $0.1/run for metrics. The cache makes re-scoring free.
- Judge: 8 non-A0 runs × 10 calls × ≈ 4k tokens at a frontier price is ≈ $1.5 per pilot. The design estimate is ≈ $0.35/run. Note that reasoning judges (deepseek-v4-flash) spend 2-4k output tokens per call before the JSON, so with them the judge cost is about 2× this. On the hive endpoint it is $0.

## 6. How to run
```
cd omega-collapse && python3 -m unittest discover -s tests -t .          # 57 tests, ~2 s
python3 -m omega_collapse.eval.canary --work /tmp/s0c-canary              # 6 scenarios, offline
python3 -m omega_collapse.eval.judge_runs --runs-dir runs --model <non-OpenAI-family judge> --base-url <endpoint> --key-env JUDGE_API_KEY
OPENAI_API_KEY=... python3 -m omega_collapse.eval.pipeline --runs-dir runs --cache-dir cache/emb --out metrics.json
# cross-check with another embedder (bge / hive endpoint):
python3 -m omega_collapse.eval.pipeline ... --cross-check-model <model> --dim <d> --base-url <url> --key-env <VAR>
```
Judge repeatability (any OpenAI-compatible endpoint, non-OpenAI model):
```
python3 -m omega_collapse.eval.judge_runs --runs-dir runs --model <judge> --base-url <url> --key-env <VAR> --repeat-check 4 --repeats 3
PYTHONPATH=. python3 tools/live_check/judge_repeat_live.py deepseek/deepseek-v4-flash-0731   # the §4b check
PYTHONPATH=. <venv with pandas>/bin/python tools/ref_diff/unigram_ref.py <paper repo>                          # unigram diff
```
Interval-level regressions for the S2 main study: `metrics.stats.arm_regression(rows, ref="B", windows=range(11, 21))`, one row per (run, window).

## 7. Open items
1. Ben's verbatim goal sentence → `judge.INTERESTING_CRITERION` (paraphrase in place). Needs: Ben / whoever holds the sentence.
2. OpenAI key on the run host: a real 3-large canary (≈ $0.06) before the pilot, and the S0a simulator needs it anyway (design s4).
3. Pilot judge model: the order wants a frontier model from a different family. The runner takes any OpenAI-compatible endpoint and refuses OpenAI-family models. A $0 stand-in that works today is deepseek-v4-flash on the hive endpoint (its repeatability is in §4b). Confirm it, or name a frontier judge and rerun `judge_runs --repeat-check 4` with it (≈ $0.10).
4. Seed noise vs the 0.03 GO margin (s4): decide whether the pilot adds the regression test or a 3rd seed when the seed spread is ≥ 0.03.
5. Sign-off on the 3 thresholds in `go_rule.Thresholds` (A0 slope ≤ 0.02/100 rounds, A0 range 0.09-0.20, transfer B − A ≥ 0.06). Freeze them before the pilot (pre-registration).
6. S0a must write `gate.json` per run and one MAIN turn per agent per round. The contract is now in the shared docs/INTERFACES.md §6.
7. Human calibration: `judge.calibration_set(excerpts, 50)` → sheet + private key. About 2 h of rating, then report κ.
8. Merge note: the S0b branch also creates empty `omega_collapse/__init__.py` and `tests/__init__.py`. Ours are identical (empty). `docs/INTERFACES.md` here is S0b's file byte for byte plus an appended §6. If S0b merges first, the add/add conflict resolves by taking this branch's version.

## 8. Commits (branch hive/t-2026-12-04-omega-collapse-s0-metrics, base 26d0447)
v1: d978f13 Vendi + lexical + utterance parser · f2a9dcb regression + Holm · c75f769 within/cross/divergence port + ref-diff harness + fixtures · 42267d0 GO rule · 283f560 jsonl reader · 1480428 judge · d0c5480 embedding cache · 7f2a913 pipeline CLI, judge runner, canary, docs/S0c.md · e6a1b7e cross-check embedder option · 56057d5 embedding-client retries · 55af1ba v1 report.
v2: bfef1ef repeatability routine, case-insensitive blinding, OpenAI-family refusal, stdlib judge client · fae9081 short windows → per-run failure + canary scenarios · 97723b8 docs/INTERFACES.md §6 · 71a8935 IID unigram port + ref diff, comparability notes · 2589ffe, d4ee3cf UAE cross-check evidence into the repo · 49a0b1b ref-diff scripts/logs, judge live-check script · 8d384cc drop duplicate copies · b0dbb19 judge procedure in docs/S0c.md · 87fddd4 judge_runs tests · 101505d live judge repeatability data (dialogues, results, call logs) · last commit: this report (docs/S0c_REPORT.md).
Evidence in the repo (v2): `tools/ref_diff/{vendi_ref,stats_ref,unigram_ref}.py` + `tools/ref_diff/out/*.log`, `tools/live_check/` (live scripts and outputs). On the host only: `work/tmp/s0c/canary/run2.log`.

## Revision history
- v1 (55af1ba): first submission. Review 1 failed it.
- v2 (this report): response to review 1.

| # | review 1 finding | v2 |
|---|---|---|
| 1 | no repeatability number, no repeated-item routine (blocking); lower-case name survives blinding | `judge.repeatability()` + `judge_runs --repeat-check`; **live number** with 2 non-OpenAI judges at $0 (§4b); blinding is case-insensitive (test). No block was needed for an endpoint: the hive endpoint serves non-OpenAI chat models, so the check ran here. The choice of the pilot's judge stays an open item (§7.3) |
| 2 | IID unigram reference not ported (blocking) | `metrics/unigram.py`, diffed against the paper script run unchanged (max 7e-15), reported per run |
| 3 | one short window crashes the command | per-run failure with a reason, or a listed skipped window; 2 new canary scenarios (6/6 PASS) |
| 4 | contract not in docs/INTERFACES.md | `docs/INTERFACES.md` §6 (gate.json, judge.json, one turn per agent per round, outputs) |
| 5 | family check nominal | whole OpenAI family refused (test with 13 names) |
| 6 | Vendi RNG stream also differs by window range | documented (§2, docs/S0c.md); 0 for the pilot's exact-30 windows |
| 7 | live claims unverifiable | scripts + outputs in the repo: `tools/live_check/uae_crosscheck/` (both UAE runs: script, logs, JSONs, README) and `tools/live_check/judge_repeat_live.py` + `data/` (dialogues, repeatability JSONs, call logs with token counts) |
| 8 | lexical parser caveat | documented in docs/S0c.md: the port reads transcript.jsonl directly and never runs the paper's fuzzy log parser on the rendered log |
