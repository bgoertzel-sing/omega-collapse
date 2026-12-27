# Direct test plan: does our mechanism collapse less than the same agents without it?

Nothing here has been run. Every rule below is fixed before any run.

## For andy: the half page

**Questions.** Q1 (main): do agents with our mechanism (memory plus varied moves, arm R) stay more diverse late in a run than the same agents without it (arm B)? Q2: does letting GoalChainer pick the move (arm D2g) beat picking it at random (arm R)?

**Read this first.** Our baseline B already has Ben's "say something new" sentence and the paper's anti-repetition text. Bare agents were not tested. Every report on this test says so near the top.

**Test.** Four arms, 6 new runs each in two batches of 3, 200 rounds, one topic, DeepSeek on the hive endpoint, no paid call.

**What the arms really are.** In the code all four arms get the same prompt: the topic, Ben's "say something new" sentence and the paper's strict anti-repetition text. So B is "plain" only in having no mechanism of ours; it is not a bare agent. P has no extra prompt: it is B with the paper's diversity-oriented choice of which memories to show. R and D2g replace the paper's memory with ours and add moves. "Plain agents" below always means B in this sense.

**Rule, the same for both questions.** Using the same number of utterances from every run, the arm-mean difference must be at least 0.03 AND shown above 0 (one-sided t test, 5%). The better arm must also stay on the thread: at most 8% jumps, and continuity no more than 0.05 below B. Diverse but over a guard is called "diverse, but by jumping" and is not a pass.

**Stop rule.** After the first 3 runs per arm, only jumps and continuity are computed. If R jumps in more than 16% of late utterances, the test stops: Q1 is "not a pass: too much jumping", Q2 "no answer". Otherwise the second batch runs, whatever the numbers. The first batch can never give an early pass.

**Chance to detect.** Three runs per arm would be too few unless the effect is large. If runs of one arm differ by about 0.03 (standard deviation), a true difference of 0.058 passes 61% of the time and one of 0.03 passes 25%. With 6 runs per arm: 92% and 43%. These chances ignore the guards, so the real ones are lower.

**Main risk.** In the 12-21 look R jumped in 17% and 27% of late utterances (figures from the 12-21 scope work; no committed file holds them). If that repeats, Q1 cannot pass however diverse R is.

**Machine time.** 24 runs are about 133 run-hours; batch 1 alone is about 66, about a day with three at once.

**What a pass would mean.** Support for "memory plus varied moves" on one topic, in development. It would not be a result about goals, and not a confirmed one.

**Settled.** B as described is the baseline; a bare arm (topic only, arm A in the code) is not part of this test. Six runs per arm in two batches, with the stop rule above.

## 1. What is already known, and what I have seen

I have seen the per-run scores of the 12-21 look (results/prefreeze), and I wrote this plan knowing them. Look, difference of arm means:

| | full view | equal-utterance view |
|---|---|---|
| R - B | +0.058 | +0.020 |
| R - P | +0.039 | +0.008 |

So the choice of view may decide Q1, and all of us know which way: the full view favours R. The look had two runs per arm. Spread between the two runs (standard deviation, equal view): B 0.003, P 0.017, R 0.018, D2g 0.041; pooled 0.024. Two runs per arm make these very uncertain. No new score was computed from old transcripts for this plan.

## 2. Primary score and deciding view (Q1 and Q2)

Score: `within_late_reanchored` of omega_collapse/eval/pipeline.py: one minus the similarity of the late windows (rounds 101-200) to the second 10-round interval, per run. Higher means the talk moved further from where it was early on.

**The equal-utterance view decides.** The score pools the text in a window, and arms produce different amounts: in the look B had about 1,160 utterances per run and R about 660. In the full view a difference can come from the amount of text as well as from what is said. The equal view takes the same number of utterances from every run in each 10-round interval, which removes most of that (utterance length can still differ). Its cost is that it discards text from the longer runs. It is also the view less kind to R.

If the views disagree: equal passes and full does not, the answer is a pass, reported with "not seen in all text". Full passes and equal does not, the answer is NOT a pass, reported as "difference may come from the amount of text".

## 3. The two comparisons

Statistic: difference of arm means over runs; one-sided pooled t test, run as the unit, alpha 0.05 for each question. The test is unpaired because a seed number does not give two arms the same conversation: runs with the same seed share only the topic and the machine. Q1 is the main question; Q2 is separate and cannot rescue Q1.

**Q1 = R - B.**

| mean difference | shown above 0 | R within guards | conclusion |
|---|---|---|---|
| >= 0.03 | yes | yes | PASS: R more diverse than B (wording: section 4) |
| >= 0.03 | yes | no | "diverse, but by jumping"; not a pass |
| >= 0.03 | no | any | not shown: too much spread for this many runs |
| between 0 and 0.03 | yes | any | a difference, smaller than the margin; not a pass |
| between 0 and 0.03 | no | any | no answer |
| <= 0 | - | any | no sign that R helps; not a pass |

A pass shows a difference above 0 whose estimate is at least 0.03. It does not show that the true difference is above 0.03; the report says whether that stricter test also holds.

**Q2 = D2g - R.** The same table with D2g in R's place. "Random clearly better" means R - D2g >= 0.03 and shown above 0 by the same test. Anything else that is not a pass is "goals not shown to add anything", which is not "goals shown to add nothing".

Everything else is secondary and cannot change an answer: every comparison with P, D2g - B, the full view, Vendi, lexical measures, the judge.

## 4. Does B collapse at all?

Fixed measure: rarefied normalized Vendi (omega_collapse/metrics/vendi.py) in B, per run, mean of windows 2-5 (rounds 11-50) minus mean of windows 17-20 (rounds 161-200), equal-utterance view. B "declines" if the mean over B runs is above 0 by a one-sided one-sample t test over runs (5%).

- B declines and Q1 passes: "R stayed more diverse than B, the same agents without our mechanism, which did lose diversity."
- B does not decline and Q1 passes: only "R was more diverse". The words "avoids collapse" and "less collapse" are then not used.

DeepSeek failed the earlier S1 plateau gate (results/s1/RESULT_s1_pilots_v2.md). That gate was measured on arm A0, agents with no topic and no added prompt, not on B: the late slope was 0.036 and 0.037 per 100 rounds against a limit of 0.02, so the scores were still moving. B may behave the same way. So rounds 101-200 may not be a finished state, and any answer here is about 200 rounds, not about where the runs would end up.

## 5. Guards

Definitions as committed in omega_collapse/metrics/continuity.py; equal-utterance view decides; reported for all four arms.

- **Jumps:** arm mean of J_run at most 8%. A late utterance is a jump when it is no closer to the 9 utterances before it than to the same place in the arm's other runs.
- **Continuity:** arm mean of C_run at least C of B minus 0.05 (0.05 is a chosen tolerance).

For Q1 the guards apply to R, for Q2 to D2g. Failing either blocks the pass and gives the name "diverse, but by jumping". B and P over a guard are reported and block nothing.

## 6. Chance to detect

`python -m tools.direct_test.power`, seed 20261226, 200,000 draws; all cells in tools/direct_test/power_table.md. "Pass" is the section 3 rule without the guards. Percent, for 3 / 5 / 6 / 8 / 10 runs per arm:

| run sd | true diff | mean >= 0.03 | shown above 0 | shown above 0.03 | pass |
|---|---|---|---|---|---|
| 0.02 | 0 | 3/1/0/0/0 | 5/5/5/5/5 | 0/0/0/0/0 | 2/1/0/0/0 |
| 0.02 | 0.03 | 50/50/50/50/50 | 45/70/78/89/94 | 5/5/5/5/5 | 38/49/50/50/50 |
| 0.02 | 0.058 | 96/99/99/100/100 | 89/99/100/100/100 | 41/65/73/85/91 | 88/99/99/100/100 |
| 0.03 | 0 | 11/6/4/2/1 | 5/5/5/5/5 | 0/0/0/0/0 | 4/4/3/2/1 |
| 0.03 | 0.03 | 50/50/50/50/50 | 27/42/49/60/69 | 5/5/5/5/5 | 25/39/43/49/50 |
| 0.03 | 0.058 | 87/93/95/97/98 | 62/87/93/98/99 | 25/38/44/55/64 | 61/86/92/96/98 |
| 0.04 | 0.058 | 80/87/89/92/94 | 43/67/76/87/93 | 18/26/30/38/44 | 43/67/75/86/92 |

Three is too few. If the true difference is only 0.02, about what the look showed in the deciding view, no number of runs here gives a good chance to pass. Machine time for all four arms: 3 runs per arm 66 run-hours, 5: 111, 6: 133, 8: 177, 10: 222.

## 7. What differs from the look

**wmtm: use main 8bfbef9 with `wm_turnover` on, not a backport.** It is the merged, reviewed version. From reading the diff 007ca489..8bfbef9, its other changes either sit behind settings that are off by default or are in parser, reasoner and goal code that these arms should not reach (the harness runs wmtm with its reasoner off). This was read, not tested by a replay. With the flag on, conversations change through: which new messages enter memory, how recall searches and what it shows, what is protected from removal, multi-line notes kept whole.

**Harness, dd41be2 to 3ae9eda.** Can reach a conversation: a topic check on far-recall moves in D2g (b48851b; R already had it in the look); a wait after HTTP 429; one shared embedding model per process; GoalChainer child processes replaced after 200 requests and started with one worker; the parsed journal dropped after each memory call. The last three are meant to save memory only. No effect without their options: planted facts, reply length, number of agents. Scoring only: continuity code, judge fix.

R and D2g use the same code and differ only in how the move kind is chosen. **No comparison with the look's runs counts as evidence for or against the memory fix.**

**Known unevenness.** Replies are cut at 512 tokens, as in the look. There the cut hit 43-47% of B and P calls but 11-26% of R and D2g calls. This can affect the score, and the report must give the shares.

## 8. Memory check (every R and D2g run, no scores involved)

Mark, for every agent: (a) WMTM itself reports `wm_turnover` on; (b) at the end, at least 25 of the up to 60 held items come from messages after round 100, and at least 10 from the last 10 rounds. Four 200-round mock runs, two per setting, show what the two numbers separate:

| mock run | after round 100, off | on | last 10 rounds, off | on |
|---|---|---|---|---|
| OmegaRunner's | 16-20 | 38-40 | 2-3 | 30-31 |
| the reviewer's | 24-28 | 42-45 | 1-2 | 30-33 |

The second count separates off from on clearly. The first does so only just: an agent with the flag off reached 28, above the mark of 25, so the first count alone would not catch every such run. A memory without the fix still takes in some late items; it does not give 0. Before launch the checker must fail a mock run with the flag off and pass one with it on; if not, stop and ask.

Checked as each run ends. A failure stops new launches and goes to cos. The failed run is kept and not repeated, and every question that uses its arm (R: Q1 and Q2; D2g: Q2) gets "no answer: memory did not work as intended".

## 9. Runs

**Topic:** the pilot topic (results/s2_ready/pilot_topic.txt), because the look, its hours and its spread are on it. That also makes this a **development result, to be confirmed on new topics**. The S2 topics are not used.

**Seeds:** 11 to 16; not found in any committed run's flags.json. **Settings:** as results/prefreeze/run_logs/run1.sh, 200 rounds, `--max-tokens 512`.

**Order and machine.** Each seed runs all four arms on one machine, so machine differences fall on all arms alike.

| seed | machine | order |
|---|---|---|
| 11 | vm3 | R, B, D2g, P |
| 12 | vm3 | P, D2g, B, R |
| 13 | vm2 | R, B, P, D2g |
| 14 | vm3 | P, D2g, R, B |
| 15 | vm3 | B, P, D2g, R |
| 16 | vm2 | D2g, R, B, P |

Batch 1 is seeds 11-13, batch 2 seeds 14-16. The two seeds on vm3 take turns down their lists. Seed 11 starts with R and seed 12 with P so that the first R run is measured alone among the memory arms: no second R or D2g run starts beside another until a finished R run has given the peak memory with the memory fix on, and then only if two such peaks and 3 GB fit. A B or P run may go beside it.

**vm2** runs one at a time, only with 3 GB free inside its 10 GB container; its live bots come first. If the first run of a seed has not started after 60 minutes of waiting for 3 GB, the seed does not fit: nothing of it has run, and cos moves the whole seed to vm3. A seed is never split.

**Load.** Hours per run in the look: B 6.8, 6.5; P 5.1, 3.4; R 5.7, 6.2; D2g 6.3, 4.3. Memory: a 200-round run peaked at 1.8 GB after the harness fixes (results/harness_memory/final_tables.md); wm_turnover's own use is not measured there. At most two at once on vm3 (15 GB) and one on vm2 (10 GB container), start only with 3 GB free, `MALLOC_ARENA_MAX=1`, and `MALLOC_TRIM_THRESHOLD_` and `MALLOC_MMAP_THRESHOLD_` both 131072, for every arm, as the harness fix was measured. Free memory is memory.max - memory.current + inactive_file of the container, since the kernel can reclaim that file cache. After a 429 the run waits, longer each time; if 429s persist, vm3 drops to one at a time.

**Restart allowed** only for: process killed, machine or container down, endpoint outage or error exit before round 200. Same seed, from round 0, old folder kept, at most two restarts. **No run is dropped or repeated because of its content or score.** A finished run that is invalid or cannot be scored stays, and its comparison gets "no answer".

## 10. Analysis, fixed

**Guard step, once, after batch 1 has finished and passed the memory check:** `python -m tools.direct_test.guard` computes jumps and continuity for all four arms in the equal-utterance view and nothing else. It applies the gate, the 2% rule on failed controller turns and the memory check; the Vendi quality check comes only in the final step. It needs three valid R and three valid B runs; otherwise it refuses, and that goes to cos. It leaves out invalid D2g and P runs, names them, and reports what the others give (a jump rate needs two valid runs of the arm). A D2g or P run may be missing only if a failed memory check had stopped the launches.

- Mean jump rate of R above 16%: stop. Q1 is "not a pass: too much jumping", Q2 is "no answer". The batch-1 scores are then computed once and are descriptive only.
- Otherwise batch 2 runs, whatever the numbers. No early pass is possible.

The 16% is a fixed rule, not a proof that R would fail: a jump is measured against the arm's other runs, and those change when there are six.

No primary score, Vendi, lexical score or judge result is computed or read before that decision. If batch 2 runs, none is computed before all 24 runs have finished, or, if an invalid run has stopped the launches, before the runs already going have finished. Until then only status, round, memory, 429 counts, faults and the section 8 mark are read, plus the guard step's output.

**Final step, once:** `python -m tools.direct_test.decide` computes the primary score, Vendi and lexical measures in both views, the guards over all six runs, the section 4 decline and the length check, and applies sections 2 to 5. It refuses to run a second time. omega_harness.s2_eval's own D2-based verdict is not used.

**Length check (secondary, changes no pass or fail).** The primary score again in the equal-utterance view, with every utterance cut to its first **250 words**. Rule for the number: the lower quartile of the utterance lengths of the R and D2g runs in the 12-21 look, rounded to the nearest 10 (it is 249 over 2,940 utterances). It was chosen without computing any score. If the trimmed R - B is below 0.03, a Q1 pass is reported with "may partly come from reply length".

**What an invalid run does.** A question is answered only if both its arms have six valid runs; otherwise "no answer".

- R or B: the test ends, since Q1 can no longer be answered. Nothing new starts on either machine, runs already going finish, and cos is told.
- D2g: Q2 gets "no answer"; the rest goes on.
- P: only the secondary comparisons are affected; they use the valid P runs. The rest goes on.
- A failed memory check in R or D2g always stops new launches and goes to cos (section 8).

If B is short of runs, Q2's continuity guard uses the valid B runs. If no B run is valid, that guard cannot be applied and Q2 gets "no answer" too.

**A run that dies before its last round**, in any arm, stops new starts while a restart is still allowed, so that someone looks at the cause. After two restarts it counts as invalid: a dead R or B run ends the test; a dead D2g or P run no longer stops the others. The two memory counts are not applied to such a run, because it did not reach the rounds they count; if WMTM reported `wm_turnover` off, that is still a failed memory check.

**Valid runs.** The gate, the existing 2% limit on failed controller turns, for R and D2g the memory check (section 8) and, in the final step only, the Vendi quality check. For D2g the failed moves are read from its own log (d2/controller_log.jsonl), where a failed move is marked by its disposition; the older evaluation code did not count those. The limit is unchanged. A question that uses the arm of an invalid run gets "no answer".

**Judge step:** write the equal-utterance folders with `omega_harness.s2_eval --write-equalized DIR`, after the final step because that command also computes scores, then `python -m omega_collapse.eval.judge_runs` on them, arguments as in results/prefreeze/final/eval_final.sh plus `--model minimax/minimax-m3`.

**Judge.** Secondary only. minimax-m3 because the agents are DeepSeek, and it judged the S1-DeepSeek runs. The truncation fix (reasoning effort none) stays on. If more than 2% of judge calls end cut off, or the endpoint no longer serves minimax-m3, there is no judge result; DeepSeek is not used instead.

**Code:** tools/direct_test (guard, decide, rules, memcheck, launch, versions). Commands: docs/DIRECT_TEST_RUNBOOK.md.

## 11. What I expect

Q2 will probably fail: the need sensors do not respond reliably to moves, so GoalChainer has little to choose by. Q1 is uncertain: the look's equal-view difference was below the margin and R was far over the jump guard. "Diverse, but by jumping" or "not shown" would not surprise me.

A pass on Q1 supports "memory plus varied moves" against arm B. It says nothing about goals, does not separate memory from moves, and is not confirmed until repeated on new topics. If R does not also beat P (secondary), the report says that the paper's diversity-oriented memory selection may do as well. Nothing here compares with bare agents.
