# Direct test: what changed since the approved plan

Compared with docs/DIRECT_TEST_PLAN.md at d9a8a2c. See it with `git diff d9a8a2c -- docs/DIRECT_TEST_PLAN.md`.

**Not changed:** the two questions, the four arms, the baseline B, the primary score and its deciding view, the 0.03 margin, the t test and its 5% level, the table of conclusions, the decline measure for B, both guards (8% jumps, 0.05 continuity), the topic, 200 rounds, 512 tokens, the 2% limit on failed controller turns, which runs may be restarted and how often. In short: no question, arm, margin, guard or topic changed.

| section | change |
|---|---|
| top | B already has Ben's sentence and the anti-repetition text; bare agents were not tested |
| top, 9 | 6 runs per arm in two batches of 3 (seeds 11-13, then 14-16) instead of 3 |
| top, 10 | stop rule after batch 1: mean jump rate of R above 16%; no early pass |
| top | the 17% and 27% jump figures have no committed file |
| 3 | one line on why the test is unpaired |
| 7 | cut share 43-47% (was 44-47%) |
| 9 | seed 11 starts with R, seed 12 with P; the first R run is measured before a second memory arm runs beside it |
| 9 | seeds 13 and 16 on vm2, one run at a time; a seed whose first run has not started after 60 minutes of waiting for 3 GB moves whole to vm3, by cos |
| 9 | MALLOC_ARENA_MAX=1 added; how free memory is counted |
| 10 | the guard step and the final step are their own commands; s2_eval's score run is no longer the route to the answer |
| 10 | length check: utterances cut to 250 words, secondary, changes no pass or fail |
| 10 | failed D2g moves are now counted, under the existing 2% limit |
| 8 | memory mark raised to 25 items after round 100 and 10 from the last 10 rounds (was 10 and 1); in four mock runs the second count separates off from on clearly, the first only just |
| 10 | new: an invalid R or B run ends the test; an invalid D2g run costs Q2, an invalid P run only secondary comparisons; a question needs six valid runs in both its arms |
| 10 | new: a run that dies before its last round stops new starts while it may be restarted; after two restarts it is invalid. The memory counts are not applied to it |
| 10 | new: with no valid B run, Q2 also gets "no answer", because its continuity guard needs B |
| 10 | the guard step needs three valid R and three valid B runs, leaves out invalid D2g and P runs and names them; it applies the gate, the 2% rule and the memory check, and the Vendi quality check comes only in the final step |
| 10 | judge folders are written after the final step |

**Code since d9a8a2c**

| file | change |
|---|---|
| omega_collapse/memgoal/wmtm_memory.py, docs/PINS.md | WMTM pin moved to 8bfbef9; `wm_turnover` setting, reported per agent |
| omega_collapse/memgoal/drive_controller.py, omega_harness/dthin.py | `wm_turnover` on in D2g and R |
| omega_harness/s1_run.py | a real R or D2g run fails if WMTM does not report `wm_turnover` on; the setting and WMTM commit are recorded; a mock-only switch turns it off |
| tools/direct_test/ (new) | launcher, memory check, guard step, decision rules, final step, version check |
| results/direct_test/ (new) | manifest and package versions both machines must match |
| docs/DIRECT_TEST_RUNBOOK.md (new) | the commands, step by step, and how vm2's runs reach vm3 |
| tests/ | tests for all of the above |
