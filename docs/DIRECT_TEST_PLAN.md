# Direct test plan: does our mechanism collapse less than the same agents without it?

PLAN ONLY. Nothing here has been run. andy approves or refuses the runs. Every rule below is fixed before any run.

## For andy: the half page

**Questions.** Q1 (main): do agents with our mechanism (memory plus varied moves, arm R) stay more diverse late in a run than the same agents without it (arm B)? Q2: does letting GoalChainer pick the move (arm D2g) beat picking it at random (arm R)?

**Test.** Four arms, 3 new runs each, 200 rounds, one topic, DeepSeek on the hive endpoint, no paid call.

**What the arms really are.** In the code all four arms get the same prompt: the topic, Ben's "say something new" sentence and the paper's strict anti-repetition text. So B is "plain" only in having no mechanism of ours; it is not a bare agent. P has no extra prompt: it is B with the paper's diversity-oriented choice of which memories to show. R and D2g replace the paper's memory with ours and add moves. "Plain agents" below always means B in this sense.

**Rule, the same for both questions.** Using the same number of utterances from every run, the arm-mean difference must be at least 0.03 AND shown above 0 (one-sided t test, 5%). The better arm must also stay on the thread: at most 8% jumps, and continuity no more than 0.05 below B. Diverse but over a guard is called "diverse, but by jumping" and is not a pass.

**Chance to detect.** Three runs per arm are too few unless the effect is large. If runs of one arm differ by about 0.03 (standard deviation), a true difference of 0.058 passes 61% of the time and one of 0.03 passes 25%. With 6 runs per arm: 92% and 43%. These chances ignore the guards, so the real ones are lower.

**Main risk.** In the 12-21 look R jumped in 17% and 27% of late utterances. If that repeats, Q1 cannot pass however diverse R is.

**Machine time.** 12 runs are about 66 run-hours, about a day with three at once. Each further run per arm adds about 22 run-hours.

**What a pass would mean.** Support for "memory plus varied moves" on one topic, in development. It would not be a result about goals, and not a confirmed one.

**Your choices.** (0) Is B, as described, the baseline you want? I recommend yes: it is the look's B and the harder comparison. A bare arm (topic only, arm A in the code) would be a fifth arm and is not planned here. (1) Runs per arm: 3 as you fixed, or 6, which I recommend (about 133 run-hours, about two days). It must be settled before the first run. (2) Approve the small code list in section 10. (3) Approve the runs.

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

Statistic: difference of arm means over runs; one-sided pooled t test, run as the unit, alpha 0.05 for each question. Q1 is the main question; Q2 is separate and cannot rescue Q1.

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

**Known unevenness.** Replies are cut at 512 tokens, as in the look. There the cut hit 44-47% of B and P calls but 11-26% of R and D2g calls. This can affect the score, and the report must give the shares.

## 8. Memory check (every R and D2g run, no scores involved)

Mark, for every agent: (a) WMTM itself reports `wm_turnover` on; (b) at the end, at least 10 of the up to 60 held items come from messages after round 100, and at least one from the last 10 rounds. A memory that fills early and freezes gives 0. The 10 is a chosen low bar. Before launch the checker must fail a mock run with the flag off and pass one with it on; if not, stop and ask.

Checked as each run ends. A failure stops new launches and goes to cos. The failed run is kept and not repeated, and every question that uses its arm (R: Q1 and Q2; D2g: Q2) gets "no answer: memory did not work as intended".

## 9. Runs

**Topic:** the pilot topic (results/s2_ready/pilot_topic.txt), because the look, its hours and its spread are on it. That also makes this a **development result, to be confirmed on new topics**. The S2 topics are not used.

**Seeds:** 11, 12, 13 (14, 15, 16 if 6 per arm); not found in any committed run's flags.json. **Settings:** as results/prefreeze/run_logs/run1.sh, 200 rounds, `--max-tokens 512`.

**Order and machine.** Each seed runs all four arms on one machine, so machine differences fall on all arms alike.

| seed | machine | order |
|---|---|---|
| 11 | vm3 | B, R, D2g, P |
| 12 | vm3 | D2g, P, B, R |
| 13 | vm2 | R, B, P, D2g |
| 14, 15 / 16 (if 6) | vm3 / vm2 | P, D2g, R, B / B, P, D2g, R / D2g, R, B, P |

**Load.** Hours per run in the look: B 6.8, 6.5; P 5.1, 3.4; R 5.7, 6.2; D2g 6.3, 4.3. Memory: a 200-round run peaked at 1.8 GB after the harness fixes (results/harness_memory/final_tables.md); wm_turnover's own use is not measured there. At most two at once on vm3 (15 GB) and one on vm2 (10 GB container), start only with 3 GB free, `MALLOC_TRIM_THRESHOLD_` and `MALLOC_MMAP_THRESHOLD_` both 131072 for every arm. After a 429 the run waits, longer each time; if 429s persist, vm3 drops to one at a time.

**Restart allowed** only for: process killed, machine or container down, endpoint outage or error exit before round 200. Same seed, from round 0, old folder kept, at most two restarts. **No run is dropped or repeated because of its content or score.** A finished run that is invalid or cannot be scored stays, and its comparison gets "no answer".

## 10. Analysis, fixed

Scores are computed **once, after all runs have finished** and the memory check is done. Until then only status, round, memory, 429 counts and the section 8 mark are read.

1. Primary, Vendi, lexical, both views: `python -m omega_harness.s2_eval` with the arguments in results/prefreeze/final/eval_step3b.sh and the new run folders. Its built-in D2-based verdict is not used.
2. Guards: `python -m omega_collapse.eval.continuity_eval --validity s2` with the embedding arguments in results/continuity_ref/README.md.
3. Judge: first write the equal-utterance folders with `omega_harness.s2_eval --write-equalized DIR`, then `python -m omega_collapse.eval.judge_runs` on them, arguments as in results/prefreeze/final/eval_final.sh plus `--model minimax/minimax-m3`.

**Judge.** Secondary only. minimax-m3 because the agents are DeepSeek, and it judged the S1-DeepSeek runs. The truncation fix (reasoning effort none) stays on. If more than 2% of judge calls end cut off, or the endpoint no longer serves minimax-m3, there is no judge result; DeepSeek is not used instead.

**Code to write after approval, reviewed before launch:** (a) new wmtm pin, and `wm_turnover` on in the memory flags, logged in flags.json; (b) the memory check; (c) a small script for the section 3 rules and the section 4 decline, tested on made-up numbers for every table row; (d) the run list, and a check that vm2 has the same code, models and package versions. Then one short mock run per arm.

## 11. What I expect

Q2 will probably fail: the need sensors do not respond reliably to moves, so GoalChainer has little to choose by. Q1 is uncertain: the look's equal-view difference was below the margin and R was far over the jump guard. "Diverse, but by jumping" or "not shown" would not surprise me.

A pass on Q1 supports "memory plus varied moves" against arm B. It says nothing about goals, does not separate memory from moves, and is not confirmed until repeated on new topics. If R does not also beat P (secondary), the report says that the paper's diversity-oriented memory selection may do as well. Nothing here compares with bare agents.
