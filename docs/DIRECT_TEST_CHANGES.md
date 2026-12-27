# Direct test: what changed since the approved plan

Compared with docs/DIRECT_TEST_PLAN.md at d9a8a2c. See it with `git diff d9a8a2c -- docs/DIRECT_TEST_PLAN.md`.

**Not changed:** the two questions, the four arms, the baseline B, the primary score and its deciding view, the 0.03 margin, the t test and its 5% level, the table of conclusions, the decline measure for B, both guards (8% jumps, 0.05 continuity), the topic, 200 rounds, 512 tokens, the memory mark, the 2% limit on failed controller turns, the restart rules.

| section | change |
|---|---|
| top | B already has Ben's sentence and the anti-repetition text; bare agents were not tested |
| top, 9 | 6 runs per arm in two batches of 3 (seeds 11-13, then 14-16) instead of 3 |
| top, 10 | stop rule after batch 1: mean jump rate of R above 16%; no early pass |
| top | the 17% and 27% jump figures have no committed file |
| 3 | one line on why the test is unpaired |
| 7 | cut share 43-47% (was 44-47%) |
| 9 | seed 11 starts with R, seed 12 with P; the first R run is measured before a second memory arm runs beside it |
| 9 | seeds 13 and 16 on vm2, one run at a time; a seed that does not fit moves whole to vm3 |
| 9 | MALLOC_ARENA_MAX=1 added; how free memory is counted |
| 10 | the guard step and the final step are their own commands; s2_eval's score run is no longer the route to the answer |
| 10 | length check: utterances cut to 250 words, secondary, changes no pass or fail |
| 10 | failed D2g moves are now counted, under the existing 2% limit |
| 8 | memory mark raised to 25 items after round 100 and 10 from the last 10 rounds (was 10 and 1), from two mock runs |
| 10 | new: an invalid R or B run ends the test; an invalid D2g run costs Q2, an invalid P run only secondary comparisons; a question needs six valid runs in both its arms |
| 10 | judge folders are written after the final step |
