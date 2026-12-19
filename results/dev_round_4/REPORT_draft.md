## Summary
(DRAFT - written after R_s1 finishes)

## Range
start cefed81 (main, round 3 merged) .. head TBD

## Do4: runs
All at 558f1de (thresholds 68bbfee20869, WMTM 007ca489), DeepSeek deepseek-v4-flash-0731 on the hive endpoint, pilot topic, bge, max_output_tokens 512 (flags.json), 3 at once (queue.sh -P3), 200 rounds. Output in work/dev4_runs/do3/<run>. No OpenAI calls and no results/s1_oa*.

| run | rounds | wall | s/round | peak RSS | LLM calls | prompt / completion tokens | length_cut (share) |
|---|---|---|---|---|---|---|---|
| D2_s0 | 200 | 5:07:47 | 92.3 | 1417 MB | 1220 | 5120134 / 311718 | 225 (0.184) |
| R_s0 | 200 | 5:12:12 | 93.7 | 1297 MB | 1224 | 5182078 / 302438 | 173 (0.141) |
| D2_s1 | 200 | 5:24:51 | 97.5 | 1437 MB | 1252 | 5338629 / 336972 | 311 (0.248) |
| R_s1 | 200 | 3:54:33 | 70.4 | 1412 MB | 1322 | 5771096 / 343771 | 255 (0.193) |

Peak RSS is from the GNU time line in each run log (kB/1024). All finished runs: exit 0, 0 retries, 0 empty replies, no tracebacks, start=end commit 558f1de. Cost $0 (S1-DS endpoint, s1_run.py:35). Tokens incl. extractor: D2_s0 6.39M, R_s0 6.45M, D2_s1 6.68M (do3/cap_tokens_3runs.json).
Cap-hit (finish_reason=length) is a run total only: hive_endpoint.py:66 counts it in aggregate, no per-call record, so no split by round band. Round 3 at 200 tokens was ~49%; at 512 it is 14-25% (R_s1 19%).

## Do5: 6 rows
Health table at 68bbfee20869 vs B replay (B row 6: 137/2725 = .0503; B replay md5-identical to round 3).

| row | D2_s0 | R_s0 | D2_s1 | R_s1 |
|---|---|---|---|---|
| 1 fire share 20-80% | PASS (.50 on B, trivial) | PASS | PASS | PASS |
| 2 pegged <=30 rounds | PASS (3) | PASS (1) | PASS (1) | PASS (1) |
| 3 kind entropy >=1.5 bits | PASS 2.005 | PASS 2.530 | PASS 2.215 | PASS 2.533 |
| 4 top target share <=10% | PASS .013 | PASS .013 | PASS .010 | PASS .013 |
| 5 predicted vs realised r>0 | PASS .037 (n=2384) | FAIL -.031 | FAIL -.021 | FAIL -.009 (n=2384) |
| 6 off-topic <= B (.050) | FAIL .075 (n=610) | FAIL .060 (612) | FAIL .051 (626) | PASS .044 (n=661) |

### Absolute sensor levels (info only, beside rows 1-2; live controller_log, no refit)
p10/p50/p90, then share >= old abs threshold vs share fired live:
| run | novelty | coherence | uptake | closure |
|---|---|---|---|---|
| D2_s0 | .58/.65/.73 .49v.49 | .58/.69/.79 .53v.52 | .54/.65/.77 .53v.50 | .45/.57/.73 .85v.51 |
| R_s0 | .58/.64/.71 .44v.44 | .59/.69/.79 .54v.52 | .54/.66/.77 .57v.53 | .46/.57/.73 .87v.50 |
| D2_s1 | .59/.64/.70 .42v.42 | .61/.69/.78 .55v.54 | .53/.63/.74 .48v.43 | .45/.56/.74 .84v.49 |
| R_s1 | .58/.64/.71 .42v.42 | .60/.69/.78 .55v.52 | .53/.63/.73 .43v.39 | .45/.57/.75 .81v.52 |
Threshold shift live B-only minus old abs (abs/threshold_shift.json): closure +.098, uptake +.009, coherence +.004, novelty .000.


Dispositions: D2_s0 propose 361 / escalate 238 / blocked 1; D2_s1 propose 338 / escalate 261 / blocked 1; R_s0 uniform 599 / blocked 1. Each blocked move is the round-1 move (nothing admissible).
Kinds, whole run (controller_log, mk_summary; equal to health row-3 whole_run_counts; row 3 itself scores rounds 101-200 only, 300 moves): D2_s0 objection 199, develop_neglected 154, connect_clusters 106, far_recall 64, predict 43, revive_stale 33. D2_s1 develop_neglected 208, connect_clusters 123, predict 102, far_recall 76, objection 52, revive_stale 38. R_s0 far_recall 136, objection 111, connect_clusters 111, develop_neglected 109, predict 102, revive_stale 30.
Latency: D2 decide_s p50/p95/max 1.65/2.71/8.60 s (s0), 1.64/2.76/8.31 s (s1); R has no decide_s (drive_controller only). s/round 92-98 with 3 at once.

TODO: row 5 cause (runtime running mean, ANSWER 1 wording); Self-check A1-A6 U1-U3.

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
