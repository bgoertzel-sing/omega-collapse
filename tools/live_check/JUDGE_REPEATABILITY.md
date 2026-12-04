# Live judge repeatability (S0c acceptance 3), fg-lane, 2026-12-04
Command (repo root): `EMBEDDING_BASE_URL=<hive endpoint> EMBEDDING_API_KEY=<hive key> PYTHONPATH=. python3 tools/live_check/judge_repeat_live.py deepseek/deepseek-v4-flash-0731 qwen/qwen3.8-27b`
Setup: google/gemma-4-31b-it wrote 6 three-speaker 30-turn dialogues (3 topics x {lively, collapsed}), saved in
tools/live_check/data/dialogues.json. Each became a blinded excerpt (judge.blind_excerpt). 4 pairs (3 lively-vs-collapsed,
1 lively-vs-lively), each identical prompt sent 3x at temperature 0 (judge.repeatability), plus a both-orders sanity
judgment of each lively-vs-collapsed pair. Cost $0 (hive endpoint). First attempt failed: deepseek-v4-flash is a reasoning
model and used all 1500 max_tokens before the JSON -> max_tokens raised to 8000 for the check (8000 is the default in judge_runs, with one retry at 2x if a reply is cut off).
## Results
| judge | pairs x repeats | score items | calls | exact agree | within-1 | weighted kappa | mean / max abs delta quality | preference agree | lively beats collapsed (both orders) |
|---|---|---|---|---|---|---|---|---|---|
| deepseek/deepseek-v4-flash-0731 | 4 x 3 | 32 | 13 (1 retry) | 0.9375 | 1.00 | 0.985 | 0.0625 / 0.5 | 1.00 | 3/3 (pref_a 1.0, 1.0, 1.0) |

Caveat (deepseek): scores sit near the scale ends (coherence mostly 5; interesting 5 for lively, 1-2 for collapsed), so
this set is easy and agreement is an upper bound. The only disagreements: collapsed_1 interesting 2 vs 1 and
collapsed_0 coherence 5 vs 4. The lively-vs-lively pair (5/5 vs 5/4) repeated exactly. Real pilot excerpts (arms that
differ less) will be harder; `judge_runs --repeat-check N` re-measures on them before scoring the pilot.
