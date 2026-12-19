## Summary
Round 4 asked for three things: per-kind need-reduction effects for row 5, less off-topic output from R and D2 for row 6, and 4x200-round DeepSeek runs with a health table. All are done, plus two gated D2 reruns. Rows 1-4 pass on all 6 runs.

Row 6 (off-topic): passes once the topic gate actually runs. The first D2 runs were ungated, which was my miss; fixed in a278eef. The gated reruns score .035 and .040 against the B level of .050. R passes on seed 1 (.044) and fails on seed 0 (.060), driven by objection moves, which the gate does not cover. Next change: tie objection targets to the topic.

Row 5 (predicted vs realised need reduction): fails on 5 of 6 runs; the one pass (D2_s0, r=.037) is about 0, so live r is about 0 everywhere. Cause: the runtime (motivation.metta) replaces the declared prior with a running mean after the first sample, so a level-aware model cannot be expressed in the repo. In replay on the held-out half, a level-aware model reaches r=.51. Making it live needs a runtime change or the stateless core. That is a decision for the goal owner before S2.

As the COS note asked, I added absolute sensor levels, cap-hit share and tokens; there was no refit. DeepSeek cost was $0. Everything is committed and not pushed.

## Range
Base: cefed81 (main, PR #30 merge, round 3 merged). The base 7d9597c that I posted on the task was wrong: it is the start of round 3 (review 1, A6). Range cefed81..HEAD, where HEAD is the commit that adds review-1 fixes to this report (hash given in the hive result).

## Files edited outside the allowed list (order: name each with its reason)
- 0354cbb: omega_harness/config.py, omega_harness/patch.py, omega_harness/s1_run.py. These set the 512 max-output-token cap for all D2 and R runs and write it to flags.json, as the COS note (andy 1442) asks. None of the allowed files reach the LLM call.
- a278eef: omega_collapse/memgoal/drive_controller.py. The topic gate from e3138ff was wired only into drive_hook.py (the R path), so D2 (DriveD2) ran without it. This commit sets the gate in DriveD2 and adds a test. Without it the gated D2 reruns D2g_s0/s1 would not use the gate.
- Frozen controller.py and scores.py are unchanged in the range, and so is thresholds.json (no refit).

## Limits of the gate and the tests (disclosure)
- The topic gate (TargetChooser.topic_sim) switches on only when the embedder is bge-small. Mock runs and the R-mock 200-round digest test never exercise it, so the digest holds by construction and does not test the gate. The gate itself is covered by the two new gate tests and by the bge implementation replay (row6_impl_replay.json, 0 mismatches).
- The R-mock digest test (tests/test_s1_run_arms.py:220) needs the GoalChainer v2 runtime. It ran and passed on vm3, where the runtime is installed. A host without the runtime skips it (the reviewer saw 333 passed and 7 skipped).

## Do4: runs
All at 558f1de (thresholds 68bbfee20869, WMTM 007ca489), DeepSeek deepseek-v4-flash-0731 on the hive endpoint, pilot topic, bge, max_output_tokens 512 (flags.json), 3 at once (queue.sh -P3), 200 rounds. Output in work/dev4_runs/do3/<run>. No OpenAI calls and no results/s1_oa*.

| run | rounds | wall | s/round | peak RSS | LLM calls | prompt / completion tokens | length_cut (share) |
|---|---|---|---|---|---|---|---|---|---|
| D2_s0 | 200 | 5:07:47 | 92.3 | 1417 MB | 1220 | 5120134 / 311718 | 225 (0.184) |
| R_s0 | 200 | 5:12:12 | 93.7 | 1297 MB | 1224 | 5182078 / 302438 | 173 (0.141) |
| D2_s1 | 200 | 5:24:51 | 97.5 | 1437 MB | 1252 | 5338629 / 336972 | 311 (0.248) |
| R_s1 | 200 | 3:54:33 | 70.4 | 1412 MB | 1322 | 5771096 / 343771 | 255 (0.193) |
| D2g_s0 (gated, a278eef) | 200 | 5:07:40 | 92.3 | 1375 MB | 1374 | 6088732 / 334286 | 156 (0.114) |
| D2g_s1 (gated, a278eef) | 200 | 5:16:38 | 95.0 | 2036 MB | 1384 | 6298809 / 366819 | 335 (0.242) |

D2g_s0/s1 are the gated D2 reruns: flags.json start_commit a278eef, end_commit 45390ee. The commits between them change only results/ (git diff a278eef 45390ee outside results/ is empty), so the code is the same. Both runs: exit 0, 0 retries, 0 empty replies.

Peak RSS is from the GNU time line in each run log (kB/1024). The four 558f1de runs: exit 0, 0 retries, 0 empty replies, no tracebacks, start=end commit 558f1de (for D2g, see the note under the table). Cost $0 (S1-DS endpoint, s1_run.py:35). Tokens incl. extractor: D2_s0 6.39M, R_s0 6.45M, D2_s1 6.68M (do3/cap_tokens_3runs.json).
Cap-hit (finish_reason=length) is a run total only: hive_endpoint.py:66 counts it in aggregate, no per-call record, so no split by round band. Round 3 at 200 tokens was ~49%; at 512 it is 14-25% (R_s1 19%).

## Do5: 6 rows
Health table at 68bbfee20869 vs B replay (B row 6: 137/2725 = .0503; B replay md5-identical to round 3).

| row | D2_s0 | R_s0 | D2_s1 | R_s1 | D2g_s0 | D2g_s1 |
|---|---|---|---|---|---|---|
| 1 fire share 20-80% | PASS (.50 on B, trivial) | PASS | PASS | PASS | PASS | PASS |
| 2 pegged <=30 rounds | PASS (3) | PASS (1) | PASS (1) | PASS (1) | PASS (1) | PASS (1) |
| 3 kind entropy >=1.5 bits | PASS 2.005 | PASS 2.530 | PASS 2.215 | PASS 2.533 | PASS 2.175 | PASS 2.108 |
| 4 top target share <=10% | PASS .013 | PASS .013 | PASS .010 | PASS .013 | PASS .011 | PASS .010 |
| 5 predicted vs realised r>0 | PASS .037 (n=2384) | FAIL -.031 | FAIL -.021 | FAIL -.009 (n=2384) | FAIL -.071 (n=2384) | FAIL -.012 (n=2384) |
| 6 off-topic <= B (.050) | FAIL .075 (n=610) | FAIL .060 (612) | FAIL .051 (626) | PASS .044 (n=661) | PASS .035 (n=687) | PASS .040 (n=692) |

### Absolute sensor levels (info only, beside rows 1-2; live controller_log, no refit)
p10/p50/p90, then share >= old abs threshold vs share fired live:
| run | novelty | coherence | uptake | closure |
|---|---|---|---|---|
| D2_s0 | .58/.65/.73 .49v.49 | .58/.69/.79 .53v.52 | .54/.65/.77 .53v.50 | .45/.57/.73 .85v.51 |
| R_s0 | .58/.64/.71 .44v.44 | .59/.69/.79 .54v.52 | .54/.66/.77 .57v.53 | .46/.57/.73 .87v.50 |
| D2_s1 | .59/.64/.70 .42v.42 | .61/.69/.78 .55v.54 | .53/.63/.74 .48v.43 | .45/.56/.74 .84v.49 |
| R_s1 | .58/.64/.71 .42v.42 | .60/.69/.78 .55v.52 | .53/.63/.73 .43v.39 | .45/.57/.75 .81v.52 |
| D2g_s0 | .58/.64/.71 .42v.42 | .59/.68/.77 .48v.46 | .54/.65/.76 .55v.52 | .46/.56/.73 .87v.47 |
| D2g_s1 | .58/.64/.70 .38v.38 | .59/.69/.78 .53v.51 | .53/.64/.75 .48v.45 | .44/.57/.75 .78v.52 |
D2g rows from abs/abs_6runs.json (the 4 older runs are identical there to abs_4runs.json). Threshold shift live B-only minus old abs (abs/threshold_shift.json): closure +.098, uptake +.009, coherence +.004, novelty .000.


Dispositions: D2_s0 propose 361 / escalate 238 / blocked 1; D2_s1 propose 338 / escalate 261 / blocked 1; R_s0 uniform 599 / blocked 1. Each blocked move is the round-1 move (nothing admissible).
Kinds, whole run (controller_log, mk_summary; equal to health row-3 whole_run_counts; row 3 itself scores rounds 101-200 only, 300 moves): D2_s0 objection 199, develop_neglected 154, connect_clusters 106, far_recall 64, predict 43, revive_stale 33. D2_s1 develop_neglected 208, connect_clusters 123, predict 102, far_recall 76, objection 52, revive_stale 38. R_s0 far_recall 136, objection 111, connect_clusters 111, develop_neglected 109, predict 102, revive_stale 30.
D2g (gated reruns, mk_summary): D2g_s0 propose 301 / escalate 298 / blocked 1; kinds develop_neglected 182, connect_clusters 176, objection 129, far_recall 46, predict 38, revive_stale 28. D2g_s1 propose 336 / escalate 263 / blocked 1; kinds develop_neglected 222, connect_clusters 107, revive_stale 107, objection 89, predict 47, far_recall 27. Each blocked move is the round-1 move.
Latency: D2 decide_s p50/p95/max 1.65/2.71/8.60 s (s0), 1.64/2.76/8.31 s (s1); D2g 1.77/3.30/8.69 s (s0), 1.73/3.26/8.63 s (s1); R has no decide_s (drive_controller only). s/round 92-98 with 3 at once.

### Row 5: predicted vs realised need reduction
(a) Live r per run (health row 5, n=2384 each): D2_s0 +.037 PASS, R_s0 -.031, D2_s1 -.021, R_s1 -.009 FAIL. All four are close to 0.
(b) Replays, all reported (held-out half; the fit used only the learning half, committed before fitting):
- Replay 1 (9f56b2a, run split db88844): per-(kind,need) mean table, held-out r .0026 vs round-3 predictor .0106 (n=4768). No gain.
- Replay 2 (f1449ce, same split): per-(kind,need) linear on need level at move time, r .4955; level alone .4758.
- Replay 3 (401d8a6, split v2 e0be12b = rounds 1-100 learn / 101-200 held out in EACH log, per the order's wording; supersedes db88844): round-3 r .0014, kind mean .0425, kind-linear-on-level .5118, level alone .4755 (n=4752; per run .494-.525).
Disclosure: almost all the replay gain comes from the need level at move time, not from the move kind (level alone .4755 of .5118). The kind-only mean table adds little (.0425). Replays 1-2 used the superseded per-run split; I list them because every replay is reported.
(c) Cause of the live failure: D2 runs on the v2_native core. In the runtime's motivation.metta the per-need expectation becomes a running mean of samples after the first sample, replacing the declared prior (omega_d2.metta gc-need-expectation, lines 57-80). So a level-aware model cannot be carried in the priors, and the live prediction stays a level-blind mean (r ~0). The runtime sits outside this repo and is not editable under this order; cos ANSWER 1 (23:47) kept D2 on v2_native (no v2_stateless).
Next change: a level-aware expectation needs a runtime change (outside the repo) or the stateless core; decision for the goal owner before S2.

## Self-check
- A1 done: split committed db88844 (23:23), superseded by split v2 e0be12b (23:42) per the order's 'learning half of each log'; fits 9f56b2a/f1449ce/401d8a6 come after their split; held-out replay 3 401d8a6 (23:43) is before the first LLM run (pilot_R_s9, 00:52).
- A2 done: R per-kind off-topic on all 4 round-3 logs e1c1336 (23:49), tercile 8619770, change ff04580/e3138ff (gate cut .45), impl replay 558f1de (00:49, 0 mismatches), all before 00:52.
- A3 done: 4x200 at 558f1de (D2_s0, R_s0, D2_s1, R_s1) plus the gated D2 reruns D2g_s0/s1 at a278eef (200 rounds each). Every flags.json has start_commit, sensor_thresholds_sha256 68bbfee20869 and max_output_tokens 512. Health tables for all 6 runs (6 rows each, 0 MISSING) are committed as results/dev_round_4/<run>.health_table.json. D2_s0, R_s0 and D2_s1 were missing in review 1; they were added in 261681b. runs_summary.json covers 6 runs with peak RSS (9f865fd + 4f7462a). The ungated D2_s0/s1 runs are kept and disclosed.
- A4 done: rows 1-4 pass on all 6 runs. Row 5 fails on 5 of 6 (only D2_s0 is +.037, which is about 0). Cause: in v2_native, runtime motivation.metta replaces the prior with a running mean. Evidence: replay 3 (level-linear .51 held-out). Next: a runtime change or the stateless core; the goal owner decides. Row 6: ungated D2 FAIL .075/.051 and R_s0 FAIL .060; cause: the gate was not wired into DriveD2 (drive_controller.py:242). Fix a278eef; the gated D2g_s0/s1 PASS .035/.040 (gate check 66/66 and 154/154, 0 below). R_s1 PASS .044. R_s0 fails at .060, driven by objection (ungated, 16/113). Next change: topic-tie objection targets.
- A5 done: full suite at 8f18e43, the review-1 fix head before this log commit (suite_review1_8f18e43.log): 338 passed, 4 skipped, 390.96s. Skips are bge-small only on vm3. The R-mock digest test runs here because the runtime is installed; see the disclosure above. Committed files carry only numbers, ids and hashes. Run_logs are redacted. The text column of row6_targets.json is now hashed in the redact_run_logs.py format <text len sha256> (c7e992e; review 1 finding 2). No other column changed. The scripts keep the full text outside the repo, in work/dev4_runs/row6_targets_fulltext.json. The secret scan found nothing.
- A6 done: every cited artifact is committed. Base cefed81 (corrected from the posted 7d9597c). Range cefed81..HEAD. Branch hive/t-2026-12-18-omega-collapse-dev-round-4, NOT pushed.
- U1 done: no threshold or effect fit on round-4 runs (B-only thresholds; fits on round-3 learn half only).
- U2 done: no Vendi/interval/judge metrics computed.
- U3 done: pilot topic only (flags.json topic), DeepSeek only, no OpenAI, no s1_oa*.

### Row 6 by move kind (do5_row6_by_kind.json; same attribution as round-3 row6_offtopic_by_kind.py: a reading goes to that agent's latest move)
Totals equal health row 6: D2_s0 46/610, D2_s1 32/626, R_s0 37/612.
| kind | D2_s0 r4 (r3) | D2_s1 r4 (r3) | R_s0 r4 (r3) |
|---|---|---|---|
| predict | 7/45 .156 (10/94 .106) | 12/107 .112 (1/33 .030) | 7/104 .067 (20/110 .182) |
| revive_stale | 5/33 .152 (0/23) | 4/41 .098 (0/78) | 1/30 .033 (5/24 .208) |
| objection | 17/200 .085 (4/56 .071) | 5/57 .088 (1/39 .026) | 16/113 .142 (8/120 .067) |
| connect_clusters | 9/109 .083 | 3/126 .024 | 5/113 .044 |
| develop_neglected | 4/156 .026 | 6/214 .028 | 5/110 .045 |
| far_recall | 4/66 .061 | 2/80 .025 | 3/139 .022 |
Reading so far: in R_s0 the topic gate cut predict (.182 to .067) and revive_stale (.208 to .033), as the replay said it would. But objection doubled (.067 to .142), and objection is not gated. In D2, predict and revive_stale got worse, even though their targets are gated. So the gate on the target alone doesn't keep the reply on topic. The text the agent writes drifts no matter what target it was given. Per-kind counts are small (n 30-110), so these rates are noisy. TODO: check the gate actually fired live (context_items replay), then the R_s1 column.

### Row 6 gate check (do5_gate_check.json; bge replay of predict/revive_stale context_items vs run topic, cut .45)
R_s0: 132/132 at or above the cut (min .4516), so the gate fired live. D2_s0: 38/76 below the cut. D2_s1: 65/140 below (min ~.31).
Cause: the gate from e3138ff is set only in omega_harness/drive_hook.py:265-280, the DriveHook path that R uses. D2 runs through omega_collapse/memgoal/drive_controller.DriveD2, which builds DR.Drive directly (drive_controller.py:242) and never sets targets.topic_sim. So both D2 runs ran with no gate. My Do2 implementation replay did not cover the D2 path. This is my miss and I am disclosing it here. Row 6 for D2 is therefore a run without the change, not a test of it.
Fix: a278eef wires the topic gate into DriveD2 (sets targets.topic_sim, same cut .45 as DriveHook), adds a test, and the full suite passes (338 pass/4 skip, dev4_runs/do5_fix_fullsuite.log). Gated pilot pilot_D2_s9 (3 rounds, a278eef): 3/3 predict context_items at or above the cut, 0 below (dev4_runs/do3/pilot_D2_gate_check.log). After that, D2g_s0 and D2g_s1 (200 rounds, a278eef) were started at 07:54 as reruns. Row 6 for D2 will be reported on D2g_s*. The ungated D2_s0/D2_s1 are kept and reported next to them, labelled ungated, not dropped.
Gated reruns (a278eef, 200 rounds, gate_check_D2g.log, do3/pilot_gate_check2.py): D2g_s0 66/66 predict/revive_stale moves at or above the cut, 0 below; D2g_s1 154/154, 0 below. So the gate now fires live on the D2 path too. Row 6 with the gate: D2g_s0 .035 (24/687) PASS, D2g_s1 .040 (28/692) PASS, against the ungated D2_s0 .075 and D2_s1 .051 (both FAIL).

Row 6 by kind, gated reruns (do5_row6_by_kind.json, re-run on 6 runs, log do5_row6_by_kind_6runs.log; the 4 older runs come out identical). Totals equal health row 6: D2g_s0 24/687, D2g_s1 28/692.
| kind | D2g_s0 | D2g_s1 |
|---|---|---|
| predict | 1/45 .022 | 2/58 .035 |
| revive_stale | 2/30 .067 | 2/131 .015 |
| objection | 6/139 .043 | 5/106 .047 |
| connect_clusters | 9/207 .043 | 1/117 .009 |
| develop_neglected | 2/211 .009 | 15/239 .063 |
| far_recall | 1/50 .020 | 3/38 .079 |
| none | 1/2 .500 | 0/1 .000 |
| pre | 2/3 .667 | 0/2 .000 |
Reading: with the gate on the D2 path, predict falls to .022/.035 (ungated D2 .156/.112) and revive_stale to .067/.015 (ungated .152/.098). objection is ungated by design and stays at .043/.047. In D2g_s1 develop_neglected (15/239 .063) is now the largest source.
