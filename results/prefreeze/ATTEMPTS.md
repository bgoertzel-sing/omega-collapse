# Pre-freeze eval attempts (DEV LOOK, pilot topic, DeepSeek)

Input set: work/pf_eval = copies of B_s0,B_s1,P_s0,P_s1 (pf_runs, 200r) and dev6 R_s0,R_s1,D2g_s0,D2g_s1.
Judge: judge_runs, model deepseek/deepseek-v4-flash-0731 via the hive endpoint, ref arm B, 5 windows [11,13,15,17,20], seed 0.
Plan: 6 non-B runs x 5 windows = 30 pairs. No code or judge setting was changed between attempts.
Only change: attempt 2 added the existing judge_runs flag --skip-unusable.

| attempt | start (UTC) | step | end | judge calls | truncated (finish=length) |
|---|---|---|---|---|---|
| 1 | 2026-12-21T10:18:19Z | judge_runs | abort: judge reply truncated twice (8000, then 16000) | 13 | 2 |
| 2 | 2026-12-21T11:08:15Z | judge_runs --skip-unusable | abort: network TimeoutError (SSL read) | 32 | 13 (4 pairs skipped) |
| 3 | 2026-12-21T11:56:49Z | judge_runs --skip-unusable | rc=0 at 13:14:11Z | 84 | 36 (8 of 30 pairs skipped) |
| 3 | (same run) | s2_eval judge_equalized | abort 13:21:32Z: judge reply truncated twice (8000, then 16000); s2_eval has no skip option | 3 | 2 |

## Attempt 3 judge_runs: pairs used, out of 5 per non-B run
D2g_s0 2, D2g_s1 5, P_s0 4, P_s1 4, R_s0 3, R_s1 4 (B: B_s0 9, B_s1 13 judgments; 22 pairs in total).
Skipped pairs: D2g_s0/B_s0 3, R_s0/B_s0 2, R_s1/B_s1 1, P_s0/B_s0 1, P_s1/B_s1 1.

## What was and was not computed
- s2_eval wrote no output (stdout empty, no --out file), so no S2 metric table exists.
- Disclosure: s2_eval.evaluate computes res["full"] (evaluate_set on the full runs, s2_eval.py:433) in memory
  before the equalized judge step that failed. Those values were never written or seen.
- Disclosure: I read the 8 judge.json means (full runs) at 13:27Z. m had been committed earlier (0066588/c4016a8/5e5f537).
- I stopped after attempt 3 as decided (a non-network failure means stop). There was no 4th start.

## Truncation detail per attempt (review 1 F3)
Files are in attempts/: the judge_log.jsonl of each attempt (numbers only: input and output tokens, max_tokens, finish), attempt2_judge_skipped.json, attempt3_equalized_judge_log.jsonl and call_map.txt. call_map.txt comes from map_calls.py. The judge logs carry no pair ids, so map_calls.py rebuilds the frozen pair order offline (plan_pairs, seed 0, windows [11,13,15,17,20], ref B; no LLM call) and gives a run of consecutive calls with the same input size (±3 tokens) to the next pair. This mapping is an inference. Check: it reproduces both committed skip lists exactly (attempt 2: 4 pairs; attempt 3: 8 pairs).

Attempt 1 (13 calls, 2 finish=length): pair 6 = D2g_s0 vs B_s0, window 11, input 39851 tokens. The judge used 8000 of 8000 output tokens, then 16000 of 16000 on the retry, and the run aborted.

Attempt 2 (32 calls, 13 length). Skipped pairs: D2g_s0 vs B_s0 w17; D2g_s0 vs B_s0 w11; P_s0 vs B_s0 w20; R_s1 vs B_s1 w11. It then aborted on a network timeout during pair 14.

Attempt 3, judge_runs (84 calls, 36 length). Skipped pairs: D2g_s0 vs B_s0 w17, w20, w13; R_s1 vs B_s1 w13; R_s0 vs B_s0 w13, w20; P_s0 vs B_s0 w20; P_s1 vs B_s1 w20.
Attempt 3, s2_eval judge_equalized (3 calls, 2 length): the first pair, D2g_s0 vs B_s0 w17 on the thinned runs (input 29831), was truncated twice, and the run aborted.

finish=length rate by run, counted as length calls / calls over that run's pairs. Each non-B run is judged against B of its seed, so a B row is the sum over its partners.

| run | attempt 1 | attempt 2 | attempt 3 |
|---|---|---|---|
| D2g_s0 | 2/5 | 5/6 | 9/14 |
| D2g_s1 | 0/2 | 2/6 | 5/15 |
| R_s0 | - | 1/5 | 7/15 |
| R_s1 | - | 3/7 | 9/18 |
| P_s0 | 0/2 | 2/4 | 3/11 |
| P_s1 | 0/4 | 0/4 | 3/11 |
| B_s0 | 2/7 | 8/15 | 19/40 |
| B_s1 | 0/6 | 5/17 | 17/44 |

The rates vary from attempt to attempt on the same pairs (for example, pair 6 truncated in attempts 1 and 2 but finished in attempt 3), so whether a pair truncates is not deterministic at temperature 0.

**Should S2's eval carry --skip-unusable?** Recommendation: yes. Without it, one cut-off reply aborts the whole evaluation, and that happened 3 times here. But the skips are uneven: D2g_s0 lost 3 of its 5 pairs in attempt 3. So S2 should report the skipped pairs per arm and seed, and should either set a floor (for example, at least 3 judged pairs per run, or else the judge condition is "not evaluable") or first raise the judge's output budget. Both choices are cos's to make; I've changed nothing.
