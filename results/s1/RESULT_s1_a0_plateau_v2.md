# RESULT: A0 to 400 rounds, plateau check (EXPLORATORY) + pilot review gaps
Supersedes: t-2026-12-04-omega-collapse-s1-pilots-v2

## Summary
You asked whether the A0 baseline levels off when runs go to 400 rounds instead of 200. One seed does, the other doesn't. I ran both seeds (s0 and s1) to round 400. Both runs completed: rc=0, gate.json status ok, no zero embeddings. Every window was checked with the frozen range and slope tests at windows ending at rounds 200, 250, 300, 350 and 400. All of this is exploratory.

- **s0 plateaus from about round 350.** Its slope falls under the 0.02 limit at the window ending 350 (0.0152) and stays under at 400 (0.0061). It settles at a within_first of about 0.19, close to the 0.2 upper bound of the range check.
- **s1 does not clearly plateau by round 400.** Its slope goes back and forth across the limit (ok, ok, fail, ok, fail at 0.0204). Its level is still climbing: 0.093, 0.095, 0.104, 0.116, 0.125.

The range check passes in every window for both seeds. So A0 does not settle within 400 rounds as a general rule. If A0 must be frozen, my recommendation is either more seeds or longer runs (s1 may need more than 400 rounds), or to accept the frozen-harness STOP. That is your decision. Review gaps (a), (b) and (c) are closed below. After review 1, the run directories are committed with SHA256SUMS, the DeepSeek token counts are stated, and the s1_run gate edit made in the merge is disclosed (see Review 1 follow-ups). Everything is on branch hive/t-2026-12-07-omega-collapse-s1-a0-plateau-v2, local only.

## Branch and tests
- Branch hive/t-2026-12-07-omega-collapse-s1-a0-plateau-v2
- 1e9e007: pilot branch merged onto main f1bd436, both sides kept. Tests, after the merge:
  - First run (tests_merge.log, 10:32): `113 passed, 1 skipped, 63 warnings, 1 error in 38.83s` / `rc=1`.
    - This error comes from the environment, not the code.
    - wmtm_commit() calls a bare `git`, which isn't on PATH in this container. pin_check therefore read the commit as "unknown" and raised the PINS error in TestSmoke setup.
  - Second run (tests_merge2.log, 10:38) used fulltest.sh with PATH=omega-collapse/bin: `146 passed, 1 skipped, 63 warnings in 12.81s` / `rc=0`.
- Final test run (tests_final.log, 08:30 on 12-08, fulltest.sh, run after all the result files were added): `146 passed, 1 skipped, 63 warnings in 405.81s (0:06:45)` / `rc=0`.
  - It took longer than the 12.81s run because the shared cgroup was at its memory limit (8.35 GB in use). No tests failed.
- f43ad39: gaps (b) and (c)
- 30b5b94: a0_windows.py plus the canary
- d9aa0da: gap (a)

## How A0 was run
- This is a fresh run, not a resume. The harness has no exact resume, and the transcripts differ in the first 100 characters.
- Same settings and seeds as the pilot. DeepSeek only, run serially, cgroup 8 GiB.

## Canary
- a0_windows.py on the pilot's A0 runs, window ending at round 200, gives:
  - s0: 0.115987 / 0.036437
  - s1: 0.132896 / 0.037220
- These are exactly the pilot report's numbers.

## Windows (EXPLORATORY)
Each window is the 100 rounds ending at the listed round. A window passes when within_first is in [0.09, 0.2] and |slope| per 100 rounds is at most 0.02.
| run | end | within_first | slope/100 | range_ok | slope_ok |
|---|---|---|---|---|---|
| s0 | 200 | 0.1384 | 0.0803 | yes | no |
| s0 | 250 | 0.1652 | 0.0253 | yes | no |
| s0 | 300 | 0.1750 | 0.0254 | yes | no |
| s0 | 350 | 0.1846 | 0.0152 | yes | yes |
| s0 | 400 | 0.1896 | 0.0061 | yes | yes |
| s1 | 200 | 0.0926 | 0.0165 | yes | yes |
| s1 | 250 | 0.0954 | 0.0001 | yes | yes |
| s1 | 300 | 0.1036 | 0.0353 | yes | no |
| s1 | 350 | 0.1161 | 0.0165 | yes | yes |
| s1 | 400 | 0.1254 | 0.0204 | yes | no |
The s0 rows come from s0_r400_windows.json, computed on the full 400-round run.
Consistency check: the windows ending at 200 through 350 match partial_r350_windows.json (computed at 377 rounds) to 4 decimals. So adding later rounds does not change earlier windows.
The s1 rows come from final_windows.json, computed on the full 400-round s1 run (s0 recomputed there gives the same numbers). The s1 interim snapshots taken at rounds 210, 272, 309 and 373 gave exactly the same earlier windows.
Gate files (results/s1/a0_400/gate_A0_s0.json, gate_A0_s1.json):
- s0: status ok, rounds_done 400/400, zero_embeddings 0, records 4721 written and indexed.
- s1: finished 08:03:49 with rc=0. gate.json: status ok, rounds_done 400, zero_embeddings 0, records 5781 written and indexed.
Exploratory s1 reading:
- The level never stops rising: within_first +.003, +.008, +.013, +.009 per window.
- The slope crosses the limit twice: 300 fails, 400 fails at .0204.
- There is no plateau by round 400.
Exploratory s0 reading:
- The slope falls from .080 to .025, then .015, then .006.
- within_first rises more slowly each window: +.027, +.010, +.010, +.005.
- That looks like a plateau starting around the window ending at round 350, at within_first of about 0.19. This is close to the 0.2 upper bound of the range check.

## Caveats
- Same seed, different trajectory: s0 slope in the window ending 200 is 0.036 in the pilot and 0.080 here.
- About 90% of utterances are clipped by the 200-token cap, in both runs.
- The cgroup is shared and close to its limit (8.33 of 8.59 GB). oom_kill went from 64 to 65; the A0 runs were not the ones killed.

## Gaps
### (a) The discarded D_s0 run (full notes are in results/s1/a0_400/gap_a_*.txt)
- The reviewer called it the "36-round" run. On disk it ran to round 41 of 200.
- Why it was discarded: re-embedding with uncached BGE made the time per round grow quadratically, from 3.2 to more than 8.6 minutes. cos told me to stop it (answer-2), so I sent SIGTERM at 02:44 UTC on 12-05.
- What it cost:
  - Wall time: about 3h29m.
  - Tokens: not recorded, because chat_stats did not exist yet. Scaling from D_s1 gives about 2.4M prompt tokens and about 74k completion tokens. This is an upper estimate.
- None of it was counted in any analysis.
- The fix is in commit 928c5aa (an embed cache).
Notes, verbatim:
```
Gap (a) discarded D_s0 run - evidence collected 11:19
- dir: pilot/DISCARDED/D_s0_r41_quadratic_embed ; DISCARDED.txt verbatim:
  "Discarded 2026-12-05 02:44 UTC: SIGTERM at round 41/200 (cos answer-2). Reason: quadratic uncached BGE re-embedding in D-thin (controller.check, Scorer.score, wmtm recall) -> per-round time grew 3.2->8.6+ min. Not counted in any analysis."
- reviewer said "36-round"; on-disk transcript.jsonl: 131 records, rounds 1..41 (last round partial?). Started 23:15:26 (pilot_queue.log l15), killed 02:44:05-02:44:23 rc=143. Wall ~3h29m.
- usage: no chat_stats.json in discarded dir (STATS_PATH dump added later) -> exact tokens not recorded. Estimate from D_s1 (200 rds): 11.73M prompt + 0.36M completion tok, 2369 calls. 41/200 linear => ~2.4M prompt + ~74k compl tok (upper-ish, prompt grows w/ rounds -> likely less).
- separate: parked/D_s0_aborted_parallel_2155 = accidental parallel start 12-04 21:55, 0 transcript records, aborted 21:58, ~0 spend.
- fix: commit 928c5aa (embed cache).
```
### (b) key_watch.sh
- Committed in f43ad39 as scripts/key_watch.sh.
- `cmp` against the copy that actually ran (omega-collapse/key_watch.sh) says identical.
### (c) Literal id / ls / test -r output (no key content)
```
## gap (c) literal output, 2026-12-07 18:43:13 UTC, host ec8713155fbf
$ id
uid=11003(protomega) gid=10001(protohive) groups=10001(protohive)
$ ls -la /hive/protomega/secrets
total 44
drwx------  3 protomega protohive 4096 Oct 13 21:40 .
drwx--x--x 18 protomega protohive 4096 Dec  6 01:29 ..
-rw-------  1 protomega protohive   76 Sep 17 07:41 gateway-provider.env
drwx------  2 protomega protohive 4096 Sep 10 19:16 gh
-rw-------  1 protomega protohive   43 Oct 13 21:40 hive-route.token
-rw-------  1 protomega protohive   58 Sep 17 07:40 iter-provider.env
-rw-------  1 protomega protohive  249 Sep  1 02:57 omegaclaw-slack.env
-rw-------  1 protomega     11003   70 Sep  3 17:21 omegaclaw-telegram-runner.env
-rw-------  1 protomega     11003  459 Sep 16 21:47 omegaclaw-telegram.env
-rw-------  1 protomega     11003  443 Sep 16 21:46 omegaclaw-telegram.env.pre-port-fix-20260916T2200Z
-rw-------  1 protomega protohive  249 Sep  1 02:26 slack-handoff-for-protocosmopoposbot.env
$ test -r /hive/protomega/secrets/openai_key; echo rc=$?
rc=1
```

## Review 1 follow-ups
### Run directories committed
- results/s1/a0_400/transcripts/A0_s0 and A0_s1 now hold everything the pilot committed for its runs: transcript.jsonl, transcript.txt, the agent logs, 3agents_models.txt, omega_run.json, flags.json, gate.json and chat_stats.json.
- SHA256SUMS covers all 20 files.
- rag_database was left out, as in the pilot.
- A secret-pattern scan over these files found nothing.

### DeepSeek spend (chat_stats.json, verbatim counters)
| run | calls | retries | length_cut | prompt_tokens | completion_tokens |
|---|---|---|---|---|---|
| A0_s0 (400 rounds) | 4746 | 1 | 2343 | 18,505,033 | 666,643 |
| A0_s1 (400 rounds) | 5454 | 0 | 2696 | 22,531,271 | 769,221 |
| total | 10200 | 1 | 5039 | 41,036,304 | 1,435,864 |

- Model: deepseek/deepseek-v4-flash-0731 for all three agents and the referee (omega_run.json).
- Other settings: embedder bge_embed_fn, vendored_sha 39f2c712, topic null.
- reasoning_tokens is 0 and empty is 0 for both runs.

### A change I made in the merge (left out of my first report)
Merge 1e9e007 did not keep the pilot's s1_run gate block as it was, so "both sides kept" was not quite accurate.

- **What changed:** s1_run now updates the gate.json that main's gate.finish writes. Before, it overwrote that file with counters copied from the transcript.
- **Why:** this follows main's INTERFACES section 6 (gate.json is owned by gate.finish).
- **Effect:** the new gate files report records written and indexed (4721 and 5781), not transcript records (2373 and 2727, still kept as transcript_records). The pilot's gate files showed matching numbers, such as 1289/1289, because of the old overwrite.
- **Not tested:** no test covers s1_run's gate path.
