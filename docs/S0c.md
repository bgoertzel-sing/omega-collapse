# S0c: metrics, GO rule, blind judge

Source of the measures and the rule: scoping-design-v2.md s2 "Measures" and s4 "Go/no-go after the pilot".
Paper code ported: Kong & Lai, github.com/TeerryKkkk/semantic-collapse-replication (MIT), HEAD tarball 2026-12-04.

## Modules
| module | what | checked against |
|---|---|---|
| `metrics/semantic.py` | within-run (sim to interval 1), divergence, cross-run; `reanchored(..., 2)`, `late_window` | paper scripts run unchanged: byte-identical CSVs (9 files), `tools/ref_diff/` |
| `metrics/vendi.py` | rarefied normalized Vendi (m=30, 200 draws, seed 20260537) | paper `compute_rarefied_metrics`: max diff 0.0 on 3 sets (n=30, 37, 55) |
| `metrics/lexical.py` | paper tokeniser, cumulative types; `lexical_plateau`, `ngram_repetition_rate` | known-answer tests |
| `metrics/stats.py` | `y ~ C(arm, ref) + C(window)`, cluster-robust by run (CR1), t(G-1), Holm | statsmodels via paper `fit_clustered_ols`: max diff 1.1e-14 |
| `metrics/embed.py` | `CachedEmbeddings` (sha256(model+text) -> .npy), zero/non-finite/dim refusal, paper utterance batching | tests |
| `metrics/utterances.py` | paper utterance parser; `read_transcript_jsonl` (INTERFACES s1) | tests |
| `eval/go_rule.py` | `decide(runs, cross_run)` -> STOP_HARNESS / RESCOPE_TRANSFER / RESCOPE_P / GO / NO_GO_D_EQUALS_P / NO_GO | 10 outcome tests |
| `eval/judge.py` | blinding, pairwise prompt, strict JSON, both-order judging, pair plan, 50-item calibration set, weighted kappa | tests; kappa == sklearn |
| `eval/pipeline.py` | CLI: runs/*/transcript.jsonl -> metrics.json + decision | canary |
| `eval/canary.py` | known-answer canary through the CLI (4 scenarios) | itself |

## Run-directory contract (harness writes, S0c reads)
Contract for gate.json and judge.json: docs/INTERFACES.md section 6 (summary below).
`runs/<run_id>/transcript.jsonl` (INTERFACES s1), `runs/<run_id>/gate.json`:
`{"seed": int, "zero_embeddings": int, "records_written": int, "records_indexed": int}`.
No gate.json, zero_embeddings > 0 or indexed < written => the run fails the gate (never assumed OK).
After judging: `runs/<run_id>/judge.json` `{"quality": float, "ideas": float, ...}` (full form in INTERFACES s6).

## Commands
```
python3 -m unittest discover -s tests -t .
python3 -m omega_collapse.eval.canary --work /tmp/s0c-canary            # offline, ~1-2 min
OPENAI_API_KEY=... python3 -m omega_collapse.eval.pipeline --runs-dir runs --cache-dir cache/emb --out metrics.json
```

## Comparability notes (review 1)
- **Lexical parsing.** The paper's lexical scripts read simulator logs with a fuzzy regex that expects a `->` line
  after each `said:` line. The pipeline's rendered log has no `->` lines, so the paper's lexical *parser* must not be
  run on it (it would read the whole file as one round). The port does not use that parser: `lexical.tokens_by_window`
  and `unigram.unigram_reference` take the utterances straight from transcript.jsonl and apply the paper's tokeniser
  (`[a-z]+`, 2-20 chars, same stopwords). Note: the tokeniser drops digits, so numbers and identifiers are invisible
  to every lexical metric.
- **IID unigram reference** (`metrics/unigram.py`): port of `lexical_unigram_reference/analyze_unigram_baseline.py`;
  per run, observed new types per 100 tokens vs the expectation under IID draws from the run's own unigram
  distribution. Diffed against the paper's script, imported unchanged: `tools/ref_diff/unigram_ref.py`
  (3 synthetic 200-round logs + 3 Zipf 1000-round streams, 5,457 values, max abs diff 7e-15; log in
  `tools/ref_diff/out/`). Pilot segments are early 1-5 / late 11-20 (the paper's 1-20 / 81-100 need 1000 rounds).
  Reported per run in metrics.json (`unigram_reference`); not part of the GO rule.
- **Vendi RNG stream.** The paper draws one RNG stream across a cohort's runs and windows 1-20. The pipeline seeds a
  fresh `default_rng(20260537)` per run and scores windows 11-20 only (short windows skipped), so for windows with
  more than 30 utterances the draws differ from the paper's (measured by review 1: max 9e-4 in mean_norm_vendi).
  For the pilot's exact-30 windows rarefaction is deterministic and the difference is 0.
- **Short windows.** See INTERFACES s6: <= 2 short late windows are skipped and listed (`vendi_short_windows`);
  more make the run unscorable (reported in `failed_runs`, decision STOP_HARNESS), never a crash.

## Judge procedure for the pilot (v2)
1. Pick a judge from a different family than the agents (`judge_runs` refuses OpenAI-family names).
2. Repeatability first, on the pilot's own excerpts:
   `python3 -m omega_collapse.eval.judge_runs --runs-dir runs --model <judge> --base-url <url> --key-env <VAR> --repeat-check 4 --repeats 3`
   -> `runs/judge_repeatability.json` (exact / within-1 agreement, weighted kappa, |delta quality|, preference agreement).
   Report it next to the human-calibration kappa. If |delta quality| is large compared with the 0.3 non-inferiority
   margin, the judge is too noisy for the rule: change the judge before scoring.
3. Score: the same command without `--repeat-check` writes `runs/<run_id>/judge.json`.
Live reference numbers ($0, hive endpoint): `tools/live_check/judge_repeat_live.py`, results in `tools/live_check/data/`.
