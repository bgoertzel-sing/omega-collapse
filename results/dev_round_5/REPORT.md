## Summary
Round 5 asked that R's objection moves be tied to the pilot topic, so that row 6 (off-topic share vs B) passes. I extended the topic gate in TargetChooser.eligible to objection targets (bge cut .45), with a test. D2 shares this code, so D2g gets the gate too. Before any LLM run, I replayed the round-4 R_s0 and R_s1 objection targets through the changed path. Row 6 would pass for both: R_s0 .062 -> .046, R_s1 .042 -> .038, vs B .050. There were 0 mismatches. I then ran R and D2g, seeds 0 and 1, 200 rounds each, on DeepSeek at the 512-token cap with B-only thresholds and no refit. Row 6 passed in R_s0 (.019; round 4 .060 FAIL), R_s1 (.032) and D2g_s0 (.042), vs B .050, but FAILED in D2g_s1 (.060, 45/747; round 4 D2g_s1 was .040 PASS). In all four runs 0 gated targets fell below the topic cut (D2g_s1: 300 checked). The D2g_s1 failure is not in the gated moves (predict/objection/revive_stale off-topic 17/361 = .047, below B) but in the ungated kinds connect_clusters, far_recall and develop_neglected (28/386 = .073), which this seed used far more often; evidence results/dev_round_5/row6_by_kind.json. Rows 1-4 passed in every run. Row 5 (prediction correlation) stays at r about 0, as in round 4: it fails in R_s0 (-.063) and R_s1 (-.028) and passes only near-vacuously in D2g_s0 (+.0035) and D2g_s1 (+.051). The order said not to touch it; the cause and the next change are unchanged from round 4 and are the goal owner's decision before S2.

Open: row 6 is not met in D2g_s1. A possible next change (not done; outside this order's objection-target scope) is to extend the topic gate to connect_clusters/far_recall/develop_neglected targets, with a replay before any LLM run. That is the goal owner's decision. Everything is committed on hive/t-2026-12-19-omega-collapse-dev-round-5 (base d8b7a7b) and not pushed.

## Range
Base: d8b7a7b (main, PR #31 merge = round 4 merged; the order's start commit). Range d8b7a7b..HEAD on branch hive/t-2026-12-19-omega-collapse-dev-round-5, NOT pushed.
Commits: 644ea5c gate+test, ed21070 Do2 replay, e27bc3a suite log, 08e8b8b gate_check/summary scripts, e2e02de R_s0+D2g_s0 logs/health, 2e84721 R_s1 logs/health, 7221652 D2g_s1 logs/health + row6_by_kind + runs_summary + REPORT, then this Range fix.

## Files edited outside the allowed list
Code: only omega_harness/drive.py (allowed: R/D2 move+target code; TargetChooser.eligible) and tests/test_drive.py (outside the list; reason: the order asks for the change 'with test'). Everything else is under results/dev_round_5/ (replay, gate check and summary scripts, logs, tables). controller.py, scores.py, drive_hook.py and sensors.py are unchanged.

## Do2: replay before any LLM run
Round-4 R_s0/R_s1 objection targets (r4_targets.json) replayed through the changed TargetChooser.eligible (cut TOPIC_CUT .45): row 6 R_s0 .0618 -> .0460, R_s1 .0417 -> .0378 vs B .0503; 0 mismatches (row6_obj_replay.*, ed21070). The first LLM run (pilot, 3 rounds) started after e27bc3a.

## Do3: gate check (gate_summary*.json; bge replay of predict/revive_stale/objection targets vs topic, cut .45)
R_s0: objection 111, predict 101, revive_stale 54, 0 below (min .4505). D2g_s0: objection 182, predict 108, revive_stale 33, 0 below (min .4505).

## Do4: 6 rows per run (health tables <run>.health_table.json)
R_s0: 1 sensors_fire PASS (all 4 .500, n=2725); 2 no_pegged_need PASS (longest 1 round); 3 kind_entropy PASS 2.374/2.585 bits; 4 target_share PASS .012; 5 prediction_correlation FAIL r=-.0626 (n=2384). Row 5 not touched per order. Round 4 had r of about 0 in all four runs (R_s0 -.0306, R_s1 -.0088, D2g_s0 -.0711, D2g_s1 -.0121; dev_round_4 health tables), so this is the known round-4 pattern. The round-4 cause (the runtime running mean replaces the prior) was shown for D2 only; for R it has not been checked here; 6 off_topic_vs_b PASS .019 vs B .050 (round 4 R_s0 was .060 FAIL).
D2g_s0: rows 1-4 PASS (entropy 2.106, target share .013); 5 PASS r=+.0035 (threshold is only 'positive correlation', so this pass is near-vacuous: r is about 0; in round 4 D2g_s0 failed at -.0711, so the sign is noise); 6 PASS .042 vs B .050.
R_s1: 1 sensors_fire PASS (all 4 .500, n=2725); 2 no_pegged_need PASS (longest 1 round); 3 kind_entropy PASS 2.584/2.585 bits; 4 target_share PASS .016; 5 prediction_correlation FAIL r=-.0280 (n=2384; same round-4 pattern as R_s0, row 5 not touched per order); 6 off_topic_vs_b PASS .032 vs B .050 (round 4 R_s1 was .042 PASS). Gate check: 298 predict/objection/revive_stale targets, 0 below the .45 topic cut.

D2g_s1: rows 1-4 PASS (entropy 2.264/2.585 bits, target share .009); 5 PASS r=+.0506 (n=2384; near-vacuous, threshold is only 'positive', r is about 0; row 5 not touched); 6 off_topic_vs_b FAIL .060 (45/747) vs B .050 (n=2725); round 4 D2g_s1 was .040 PASS. Cause (log evidence, results/dev_round_5/row6_by_kind.json from d2/controller_log.jsonl, script scripts/row6_by_kind.py): the gated kinds (predict, objection, revive_stale) are on topic at 17/361 = .047, below B; the excess is in the UNGATED kinds: connect_clusters 15/266, far_recall 9/66, develop_neglected 4/52, together 28/386 = .073. Gate check: 300 gated targets, 0 below the .45 cut. So the objection gate works; this seed used many more connect_clusters/far_recall moves (266+66 vs 74+54 in D2g_s0), whose targets the gate does not cover. Next change (not done, outside this order's row-6 scope of objection targets): extend the topic gate to connect_clusters / far_recall / develop_neglected targets, replay r5 logs before any LLM run; decision for the goal owner.

## Do4: runs_summary.json (mk_summary.py; peak RSS from the GNU time line; cost $0 S1-DS)
| run | rounds | peak RSS MB | s/round | LLM calls | cap-hit share (512) | tokens |
|---|---|---|---|---|---|---|
| R_s0 | 200 | 1325 | 98.2 | 1290 | .090 | 5.85M |
| D2g_s0 | 200 | 1463 | 104.3 | 1338 | .223 | 6.29M |
| R_s1 | 200 | 1822 | 126.7 | 1628 | .264 | 8.43M |
| D2g_s1 | 200 | 1719 | 70.2 | 1494 | .265 | 7.59M |

## Self-check
A1 (objection targets tied to topic, with test): 644ea5c adds the gate to TargetChooser.eligible plus a test. D2 shares the code, so D2g is covered too.
A2 (Do2 replay before any LLM run): ed21070 replay of round-4 R_s0/R_s1, 0 mismatches, committed before the first LLM run (pilots at e27bc3a).
A3 (Do3 R, D2g seeds 0,1 x200, DeepSeek pilot topic, bge): R_s0, D2g_s0 and R_s1 each ran 200 rounds, exit 0. D2g_s1 200 rounds, exit 0 (all four via queue, 'queue done 02:39'). B replay r5==r4 (md5).
A4 (Do4 runs_summary, redacted run_logs, health tables, 6 rows per run): R_s0, D2g_s0 (e2e02de) and R_s1 (2e84721) done. Each redaction scan found no dialogue text and no secrets. D2g_s1 (redacted, secret scan clean) and runs_summary.json (peak RSS, tokens, cap-hit share, all 4 runs) committed in the final commit. Row 6 FAIL in D2g_s1 with cause and log evidence (row6_by_kind.json) and next change, per Do4.
A5 (suite + standing checks): full suite at ed21070, log results/dev_round_5/suite_ed21070.log (committed e27bc3a): 339 passed, 4 skipped, 0 failed. The 4 skips: test_bge_smoke.py:27 (bge-small not in the project venv), test_sensor_wiring.py:264 x2 and :288 x1 (local bge-small files not on this host). The bge path itself is covered by the gate replays and pilots (oc-sensor venv). Commits only, no push.
U1 no refit: B-only thresholds unchanged (flags sensor_thresholds_sha256). U2 no eval metrics. U3 no OpenAI, no other topic: S1-DS endpoint only, cost $0.
Row 5 not touched (order). 512 token cap, relative Clo/Upt.
