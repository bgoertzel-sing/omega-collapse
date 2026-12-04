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
