# RESULT: A0 to 400 rounds, plateau check (EXPLORATORY) + pilot review gaps
Supersedes: t-2026-12-04-omega-collapse-s1-pilots-v2

## Summary
TODO after A0_s0 and A0_s1 reach round 400: whether A0 plateaus, and from which round.

## Branch and tests
- Branch hive/t-2026-12-07-omega-collapse-s1-a0-plateau-v2
- 1e9e007: pilot branch merged onto main f1bd436, both sides kept. Tests, after the merge:
  - First run (tests_merge.log, 10:32): `113 passed, 1 skipped, 63 warnings, 1 error in 38.83s` / `rc=1`.
    - This error comes from the environment, not the code.
    - wmtm_commit() calls a bare `git`, which isn't on PATH in this container. pin_check therefore read the commit as "unknown" and raised the PINS error in TestSmoke setup.
  - Second run (tests_merge2.log, 10:38) used fulltest.sh with PATH=omega-collapse/bin: `146 passed, 1 skipped, 63 warnings in 12.81s` / `rc=0`.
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
| s1 | all | TODO, s1 runs after s0 | | | |
The s0 rows come from s0_r400_windows.json, computed on the full 400-round run.
Consistency check: the windows ending at 200 through 350 match partial_r350_windows.json (computed at 377 rounds) to 4 decimals. So adding later rounds does not change earlier windows.
Exploratory s0 reading:
- The slope falls from .080 to .025, then .015, then .006.
- within_first rises more slowly each window: +.027, +.010, +.010, +.005.
- That looks like a plateau starting around the window ending at round 350, at within_first of about 0.19. This is close to the 0.2 upper bound of the range check.

## Caveats
- Same seed, different trajectory: s0 slope in the window ending 200 is 0.036 in the pilot and 0.080 here.
- About 90% of utterances are clipped by the 200-token cap, in both runs.
- The cgroup is shared and close to its limit (8.33 of 8.59 GB). oom_kill went from 64 to 65; the A0 runs were not the ones killed.

## Gaps
- (a) results/s1/a0_400/gap_a_*.txt
- (b) key_watch.sh is committed and identical to the copy that ran.
- (c) secrets_listing.txt
