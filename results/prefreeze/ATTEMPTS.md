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
