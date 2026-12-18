## Summary
Round 3 changed the Closure sensor input to the turn's own questions and objections (Do1), as the order asked. The live-log replay gate then passed row 2 (no pegging) but failed row 1 for Closure, because live turns open 2-3x more objections than baseline B. Closure and Uptake were made relative to the turn; with that change both rows passed on the four round-2 live logs before any LLM run (Do2). The arm_cli mock was regenerated on the v2 runtime, and the digest test passes; the digest change comes from Do1 and the new thresholds, not the runtime (Do3).
Four 200-round DeepSeek runs (D2 and R, seeds 0 and 1) on the pilot topic all finished with exit 0. Rows 1-4 pass in every run (row 1 passes trivially: it measures B, on which the thresholds were calibrated). Row 5 (predicted vs realised need reduction) shows no signal in any run: r runs from -.06 to +.016, so D2_s1 and R_s1 'pass' only nominally, and the predictions vary less than the outcomes. Row 6 (off-topic vs B .050) passes for both D2 runs (.046, .050) and fails for both R runs (.079, .065). In R_s0 the excess comes from predict and revive_stale turns; in R_s1 it is spread over several kinds, so with 2 seeds the per-kind cause is not settled. Open: the row 5 fix (learn per-kind effects) and a per-kind off-topic penalty are proposed as next changes, not made. About half of all replies are cut at 200 tokens in both rounds; that is outside the allowed edits and needs a decision.

## Range
Start commit 7d9597c (origin/main, round 2 merged). Head: a57d201 (all code and artifacts); the later commits (1fe6008, 155c070 and this one) change only this REPORT.md. Full suite at a57d201: 317 passed, 4 skipped (bge-small files not on this host), including the r_mock_200_seed7 digest test (results/dev_round_3/suite_a57d201.log). Range 7d9597c..HEAD on branch hive/t-2026-12-18-omega-collapse-dev-round-3.

## Do1: Closure input = the turn's own questions and objections
- 8f8813f: sensor_inputs takes open_vecs from U.questions(text)+U.objections(text), as B does in replay_b.py:122.
- Call sites changed: drive_hook.py:292, plus a one-line caller change in drive_controller.py:276. drive_controller.py is outside the allowed list; this one line is the only change there.
- Coherence's agenda term reads the same open_atoms, so it gets the same change.

## Do2: gate (replay before any LLM run)
- Tool: tools/sensor_replay/replay_live.py (bfeabae). Live atoms are stood in by U.atoms(text).
- Do1 alone (thresholds f448cf449e81): row 2 PASS, row 1 FAIL. Closure fires 77-95% of rounds live vs 38-59% in B, and uptake fails on D2_s0. Cause: units.objections opens every sentence that starts with But or Yet, which is narrative in the live runs, so live has 2-3x the objections B has. It is not a bug in the input path.
- Fix (488e6fc): relative closure and uptake (clo_relative/upt_relative), thresholds 68bbfee20869 calibrated from B only. calibrate.py needed a wide clo_lo when relative mode is on; calibrate.py is outside the allowed list, which I'm stating here.
- Every replay is committed under results/dev_round_3 (live_replay_do1, cap3, cap4, clorel, uptrel, plus calib_*). Commit timestamps show the replays came before Do4.
- Limit: the stand-in atoms can't test upt_relative against real LLM atoms. Live uptake saturation has p50 0-.03 vs .41 in B.
- 68bbfee made the default in fb77bdd.

## Do3: regenerate r_mock_200_seed7 on the v2 runtime
- 87c1276. Digest 49550fa1 -> 3b888ffc (first 20 rounds c47102fd -> 746d1f0f). Suite: 317 passed, 4 skipped, including the digest test.
- Cause (DIGEST_CAUSE.md, ee8c902): Do1 changes n_open from 2 to 1, and 68bbfee changes the controller levels. The runtime is ruled out because the v2 regen at 26f4239 kept the old digest.

## Do4: runs
All at fb77bdd (thresholds 68bbfee20869), DeepSeek deepseek-v4-flash-0731 on the hive endpoint, pilot topic, bge, 3 at once (queue.sh -P3), 200 rounds. Output in work/dev3_runs/do4/<run>. No OpenAI calls and no results/s1_oa*.

| run | rounds | gate | wall | s/round | peak RSS | LLM calls | prompt / completion tokens | length_cut |
|---|---|---|---|---|---|---|---|---|
| D2_s0 | 200 | ok | 4.76 h | 85.7 | 1118 MB | 1228 | 4527037 / 170292 | 602 |
| R_s0 | 200 | ok | 4.73 h | 85.1 | 1145 MB | 1258 | 4702111 / 173942 | 606 |
| D2_s1 | 200 | ok | 5.06 h | 91.1 | 1134 MB | 1314 | 4943032 / 182800 | 644 |
| R_s1 | 200 | ok | 2.22 h | 39.9 | 1146 MB | 1362 | 5221617 / 190059 | 655 |

Peak RSS comes from the GNU time line in each run's log. R_s1 ran alone after 18:32 (the other three had finished), which is why its s/round is about half the others; the runs with 3 at once were at 85-91 s. All runs had exit 0, 0 retries and 0 empty replies.
## Do5: 6 rows, dispositions, per-kind samples, latency
Health table at 68bbfee20869, with the B replay at 68bbfee committed in results/dev_round_3/b_replay (B row 6: 137/2725 = .0503). Logs are in do5_health_<run>.log; summaries with peak RSS are in do5_summary_<run>.json.

| row | D2_s0 | R_s0 | D2_s1 | R_s1 |
|---|---|---|---|---|
| 1 fire share 20-80% | PASS (all .50) | PASS | PASS | PASS |
| 2 pegged <=30 rounds | PASS (2) | PASS (1) | PASS (1) | PASS (1) |
| 3 kind entropy >=1.5 bits | PASS 2.324 | PASS 2.449 | PASS 2.280 | PASS 2.435 |
| 4 top target share <=10% | PASS .015 | PASS .013 | PASS .020 | PASS .012 |
| 5 predicted vs realised r>0 | FAIL -.063 | FAIL -.042 | PASS .005 | PASS .016 |
| 6 off-topic <= B (.050) | PASS .046 | FAIL .079 | PASS .050 | FAIL .065 |

Two passes are trivial:
- Row 1 measures fire share on the B transcripts, and the thresholds were calibrated on B. So every sensor fires on exactly .500 by construction (n=2725). The live fire shares are in the Do2 replays.
- Row 5 on D2_s1 (r=.005) and R_s1 (r=.016) passes, but both values are effectively no correlation. I'm treating row 5 as failing in substance in all four runs.

Dispositions: D2_s0 propose 367 / escalate 232 / blocked 1; D2_s1 propose 346 / escalate 253 / blocked 1; R_s0 uniform 599 / blocked 1; R_s1 uniform 599 / blocked 1. Each blocked move is the round-1 move, when nothing is admissible.
Kinds: D2_s0 develop_neglected 190, far_recall 120, connect_clusters 118, predict 93, objection 55, revive_stale 23. D2_s1 far_recall 191, connect_clusters 166, develop_neglected 107, revive_stale 70, objection 34, predict 31. R_s0 far_recall 131, objection 116, connect_clusters 113, develop_neglected 111, predict 106, revive_stale 22. R_s1 far_recall 115, develop_neglected 115, objection 114, predict 111, connect_clusters 106, revive_stale 38.
Latency: D2 decide_s p50/p95 is 2.62/4.63 s (s0) and 2.56/4.34 s (s1). Per round: 85-91 s for all arms.

### Note: row 5 sample count
n=2384 in every run is not a cap. There is one v2 sample per (attempt, need), and each agent makes one attempt per round: 198-199 attempts per agent have a closed outcome window. 3 agents x ~199 attempts x 4 needs gives 2384 (D2_s0: 796+792+796).

### Note: R arm summary fields
- R writes controller_log.jsonl at the run top level, D2 under d2/. mk_summary.py first read only d2/, so R_s0 showed no dispositions or kinds. It now reads either path and records which one it used (field controller_log).
- R_s0 dispositions: uniform 599, blocked 1 (round 1, nothing admissible). Kinds are spread across all six (revive_stale 22).
- R move events carry no decide_s: the decide timing is in drive_controller.py:325, which only the D2 controller runs. So R has no D2 decide latency; this is not missing data. Latency for R is s/round only.
- D2 decide_s p50/p95: D2_s0 2.62/4.63 s, D2_s1 2.56/4.34 s.

### Note: length_cut about 49% of calls
- Round 3: D2_s0 602/1228, R_s0 606/1258, D2_s1 644/1314, R_s1 655/1362 replies end with finish_reason=length.
- Round 2 had the same share at bfc1f34: D2_s0 568/1262, D2_s1 598/1228, R_s0 594/1210, R_s1 617/1294. So this is not a round-3 change.
- Cause: the vendored max_tokens is 200 (hive_endpoint.py docstring; reasoning_effort=none, 0 reasoning tokens). Agents often write more than 200 tokens, so turns are cut mid-sentence. There are no empty replies and no retries.
- This is outside the allowed edits, so it is not changed here. It does affect the sensors through truncated text, for both arms equally. A possible next step outside this order: raise max_tokens or cut the reply at a sentence boundary.

### Row 5 (fails in substance in all runs): cause and next change
Per-kind and per-need predicted vs realised need reduction, from row5_kinds.py (results/dev_round_3/row5_kinds.log, n=2384 per run):
- r is close to 0 in every kind and every need, in both arms. The kind values run from -.187 (D2_s1 predict, n=124) to +.114 (D2_s1 objection, n=136). Most are between -.12 and +.03. R_s1 (added after it finished) stays inside that range: kinds -.090 (predict) to +.093 (revive_stale, n=152), needs -.048 to +.083. results/dev_round_3/row5_kinds.{json,log} now cover all four runs.
- The predictions vary much less than the outcomes. Predicted sd is about .02-.05; realised sd is about .07-.08 for every kind. Mean predicted values are .00-.01 and mean realised values about 0.
- R (uniform choice) gives the same r as D2. So the predictions carry no information about the realised change at this scale; they are not tracking a real effect and being diluted.
Cause: the per-kind predicted effect is small and fixed compared with the round-to-round sensor noise, and its sign/size is not learned from realised outcomes.
Next change: fit each (kind, need) predicted effect to the realised reductions so far (running mean with shrinkage toward 0), and score row 5 on per-need z-scored values. This is D2 move code, which is in the allowed list, but the order doesn't ask for it this round, so I'm proposing it here rather than making it.

### Row 6 (R_s0 .079, R_s1 .065 vs B .050): cause
Off-topic share of sensor readings, split by the kind of move made that round (controller_log sensor events joined to move events):
- R_s0: 50/629 = .079 overall. predict 20/110 = .182, revive_stale 5/23 = .217, connect_clusters .076, objection .066, develop_neglected .042, far_recall .022. Rounds 1-100: .087; rounds 101-200: .072.
- R_s1: 44/681 = .065 overall. connect_clusters 12/124 = .097, predict 11/125 = .088, objection 11/127 = .087, develop_neglected .062, revive_stale 2/45 = .044, far_recall 0/128. Rounds 1-100: .074; rounds 101-200: .055.
- D2_s0: .046 overall (predict 10/95 = .105). D2_s1: .050 overall (predict 1/32 = .031).
Cause: R chooses uniformly, so it makes many predict moves, and its predict and revive_stale turns go off-topic 2-4x as often as its other kinds. These two kinds together account for 25 of R_s0's 50 off-topic readings. The rate is high from the start, not a drift. R_s1 does not repeat this pattern: there, predict and revive_stale are not the worst kinds, and the excess is spread over connect_clusters, predict and objection (.087-.097). So for R, the per-kind cause holds for seed 0 only. What both R seeds share is only that every kind except far_recall sits near or above B's rate, which fits uniform choice with no on-topic pull. With 2 seeds I can't separate a kind effect from seed noise.
Disposition: R is the uniform-choice control arm, so D2 code has nothing to fix here. Row 6 is meant to compare D2 against B, and both D2 runs pass (.046 and .050 vs .050). D2_s1 sits exactly at B's rate, and its rounds 101-200 rate (.063) is above B. Next change (D2 move code, allowed list, not made this round): add a per-kind off-topic penalty to the target/kind score, so that off-topic-prone kinds such as predict are chosen less when coherence is low.

## Self-check
- A1 done. Gate commit 488e6fc (13:09:37 UTC) holds the live replay at thresholds 68bbfee (results/dev_round_3/live_replay_uptrel). Row 1: replay.log shows fire share .42-.57 for every sensor on all four round-2 logs. Row 2: tools.health.table.build_table on each replay dir gives no_pegged_need PASS, with longest pegged runs of 2/2/1/1 rounds (D2_s0/R_s0/D2_s1/R_s1). The first LLM run (canary_D2) started at 13:23:54 and Do4 at 13:27:55 (file times in dev3_runs/do4), both after the gate commit. The earlier failing replays (do1, cap3, cap4, clorel) are committed too.
- A2 done. All four 200-round runs exited 0. Each run_logs/<run>/flags.json names start_commit and the thresholds sha 68bbfee20869. D2_s0, R_s0 and D2_s1 started at fb77bdd. R_s1 was queued later and started at ee8c902. git diff --name-only fb77bdd ee8c902 lists only files under results/ (Do3 regen and DIGEST_CAUSE.md), so no code or thresholds change. Health tables in results/dev_round_3/health: grep -c MISSING gives 0 for all four. runs_summary.json per run has peak_rss_kb 1145192 / 1172184 / 1160852 / 1173016.
- A3 done. Rows 5 and 6 fail. Row 5: cause (row5_kinds.log: r about 0 for every kind; predicted sd .027 vs realised .07) and next change (fit per-kind effects) are in the Row 5 section. Row 6: cause (R predict/revive_stale turns go off-topic 2-4x as often) and disposition are in the Row 6 section.
- A4 done. Full suite at a57d201: 317 passed, 4 skipped (bge-small files not on this host), including the r_mock_200_seed7 digest test (results/dev_round_3/suite_a57d201.log). The logs written for this round (replay, calibration, health, row5_kinds, do5_logs, suite) hold numbers and ids only. Review 1 found the run folders were not redacted (I was wrong to say round 2 committed the same artifacts). Fixed: run_logs/<run> was rebuilt from the raw logs with tools/rt_tools/redact_run_logs.py, so move tasks and context items are length plus hash. transcript.jsonl, d2/agents (journal, embed cache) and the d2/v2 sqlite stores are no longer committed. A scan of every JSON string finds no free text. Health table rows 2 to 6 on the redacted folders are the same as before. Suite rerun after the review fixes at 0b499b1: 317 passed, 4 skipped (the same bge skips), digest test included (results/dev_round_3/suite_0b499b1.log).
- A5 done. Base 7d9597c (main; round 2 merged). Range 7d9597c..head on branch hive/t-2026-12-18-omega-collapse-dev-round-3 in /home/omegarunner/work/omega-collapse.
- U1 met. Thresholds 68bbfee were calibrated on B_s0-s2 only (calibrate --calib B_s0,B_s1,B_s2), before any round-3 LLM run. No threshold was moved after the runs.
- U2 met. No evaluation metric was computed or read. A grep for vendi/interval_distance/judge in the changed code finds only the sensors.py docstring that says it doesn't use them ("judged" is an ordinary word there).
- U3 met. flags.json for all four runs gives the topic "How do migratory birds find their way?" and deepseek/deepseek-v4-flash-0731 via llm.a.singularitycompute.com. The range adds no results/s1_oa* paths (count 0).

Standing checks
- Committed: yes. git status is clean in work/oc-dev3. Pushed: no. The order says never push. git for-each-ref refs/remotes shows no remote ref for this branch.
- Checksums: yes for results/arm_cli (SHA256SUMS regenerated in 87c1276; the digest test passes).
- Credit: yes. I used B transcripts and round-2 live logs from main; the B replay uses tools/sensor_replay.
- No note or chat text in the repository: yes. Only report, code, logs and results.
- Full suite run: yes (A4).
- Numbers from final runs only: yes. Do4/Do5 numbers come from the four runs at fb77bdd/ee8c902 with thresholds 68bbfee. Earlier replays are labelled as history.
