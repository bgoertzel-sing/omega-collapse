## Summary
Round 6 asked for the bge topic gate (cut .45), which round 5 put on objection targets, to be extended to connect_clusters, far_recall and develop_neglected. The change had to be replayed on the round-5 targets before any LLM run, and then R and D2g had to run for 200 rounds each on seeds 0 and 1. Result: row 6 (off-topic share not above arm B's .050) now PASSES in all four runs: R_s0 .041, R_s1 .035, D2g_s0 .042, D2g_s1 .022. In round 5, D2g_s1 failed this row at .060. Every target in every run was on-topic (2872/2872 above the cut). Correction after review 2: in the D2g runs, far_recall was not actually gated, because D2 picks recall text in its own DriveD2._recall_text. Its texts happened to be on-topic anyway. b48851b adds the gate there, with production-path tests for both arms. The runs were not repeated, so their numbers are unchanged. The remaining off-topic replies come mostly from predict moves: the target is on-topic, but the reply text drifts (D2g_s0 predict 14/206 off; every other kind in that run is at .00-.04).

Open: row 5 (prediction_correlation > 0) FAILS in all four runs (r -.032, -.026, -.027, -.007). In round 5 it failed in R only, and D2g passed (.0035, .0506). I have no evidence that the gate causes this; the change is small and could be noise. I did not run anything to test it, because a cause test is outside this order. Whether to work on predict-reply drift or on row 5 next is the goal owner's decision. Everything is committed on branch hive/t-2026-12-20-omega-collapse-dev-round-6 and NOT pushed. Cost is $0 (S1-DS endpoint).

Supersedes: t-2026-12-19-omega-collapse-dev-round-5 (this branch is built on its head aa70c9a. Correction after review 2: main does contain it. PR #32 merged it at 2026-12-20 03:55Z, and main dd80a8f has a tree byte-identical to aa70c9a, so nothing changes. The review range is aa70c9a..HEAD.)

## Range
Base: aa70c9a (head of hive/t-2026-12-19-omega-collapse-dev-round-5; main dd80a8f has the identical tree). Range aa70c9a..HEAD, NOT pushed.
Commits: b907405 Do1 gate+tests, dd41be2 Do2 replay before any LLM run, then the Do3/Do4 artifacts and this report (listed in the final commit message).

## Files edited outside the allowed list
Code: omega_harness/drive.py and omega_harness/drive_hook.py are both on the allowed list (D2/R move+target code, drive_hook.py). tests/test_drive.py is outside the list; I edited it because the order asks for a test per kind. controller.py and scores.py are unchanged (git diff aa70c9a..HEAD is empty for both). Everything else is under results/dev_round_6/: replay, gate-check and summary scripts, redacted run logs and tables.

## Do1: gate extended (b907405)
- develop_neglected and connect_clusters: TargetChooser.eligible keeps a proposal only if on_topic(p) holds (bge cosine to the topic >= .45, the same cut as predict/revive_stale/objection).
- far_recall: memory items have no agenda atom id, so the new DriveTargets.on_topic_text(text) gates the memory texts. In b907405 this was only in DriveHook.choose_move (drive_hook.py), which is arm R's path. **Correction (review 2):** arm D2 picks its recall text in its own DriveD2._recall_text (omega_collapse/memgoal/drive_controller.py), and that path was ungated. b48851b adds the same filter there. The four 200-round runs ran at dd41be2, so in the D2g runs far_recall was NOT gated. In those runs every D2 far_recall text happened to score >= .45 anyway (gate_check: D2g_s0 and D2g_s1 far_recall all OK, see gate_summary.json), so row 6 and the gate counts are unaffected. The earlier claim that far_recall was gated in all runs was wrong for D2.
- Side effect (drive.py dead_kinds, ~L511): far_recall is marked dead whenever develop_neglected has no eligible proposal. Gating develop_neglected therefore also dead-ends far_recall, in both arms, in rounds with no on-topic proposal. This was not stated in result 1.
- Behaviour when nothing is on-topic: the kind gets an empty target list and is dead-ended, like every other gated kind (no fallback to off-topic targets). connect_clusters needs two on-topic proposals; with only one it is dead-ended (tested). For far_recall, recall is unavailable that round (dead_kinds recall_available=False).
- With no topic_sim (no bge), the gate is open (returns True), as before.
- Tests: test_topic_gate_develop_neglected, test_topic_gate_connect_clusters, test_topic_gate_far_recall_text in tests/test_drive.py (open gate by default; off-topic dropped; choose() picks only on-topic; nothing on-topic -> dead-ended; far_recall text sims cached per text). The existing gate test was updated: develop_neglected/connect_clusters were ungated before.
- Production-path tests (b48851b, review 2): tests/test_drive_controller.py::test_d2_far_recall_topic_gate_production_path drives DriveD2._recall_text, and tests/test_arm_r.py::test_r_far_recall_topic_gate_production_path drives DriveHook.choose_move. Each checks that off-topic memory items are never recalled and that recall is unavailable when no item is on topic. Each fails with its arm's gate line removed (checked) and passes with it. The test_drive.py tests above call on_topic_text plus a hand-written filter, so they could not catch the missing D2 gate.

## Do2: replay of round-5 targets before any LLM run (dd41be2; row6_r5_replay.json/.log, scripts/row6_r5_replay.py)
I sent the round-5 targets of R_s0, R_s1, D2g_s0 and D2g_s1 through the changed gate path with bge, before any LLM run. There were 0 mismatches against the logged sims (max |diff| 0.0). This only checks determinism, not correctness: those sims were produced minutes earlier by row6_r5_targets.py with the same embedder and formula. The reviewer recomputed the replay rows and per-kind rates from r5_targets.json and they matched. Row 6 is recomputed over the moves the gate keeps, with each move paired to the mover's next sensor reading. Because of that pairing, the "before" values differ slightly from the round-5 health-table values (.0186/.0319/.0419/.0602).
| run | row6 before | row6 after | vs B .0503 |
|---|---|---|---|
| R_s0 | 10/599=.0167 | 8/513=.0156 | PASS |
| R_s1 | 19/599=.0317 | 15/502=.0299 | PASS |
| D2g_s0 | 18/599=.0301 | 9/507=.0178 | PASS |
| D2g_s1 | 40/599=.0668 | 26/452=.0575 | FAIL |
Per-kind target loss rates (share of round-5 moves the gate would have removed): connect_clusters .52-.62, develop_neglected .27-.46, far_recall 0-.03; the already-gated kinds are 0. The replay predicted that D2g_s1 would still fail. The live run passed (.022), so the replay is only a guide: live runs choose new targets and produce new text.

## Do3: runs (dd41be2; DeepSeek S1-DS, pilot topic, bge sensor)
- Sanity gate: pilot_R_s9 and pilot_D2_s9 (3 rounds, dd41be2) both exited 0 at 04:35. gate_check found every target OK across all 6 kinds (measured sims; D2 far_recall was ungated at dd41be2, see Do1) (the pilot D2 run had no far_recall moves, so that kind passed vacuously). The queue of 4x200 started at 04:39:15 (scripts/queue.sh, at most 3 runs at once). All four exited 0 and ran 200 rounds, with 0 retries and 0 empty replies.
- B replay: the round-6 B_s0-s2 output is md5-identical to round 5, so the B baseline is unchanged (row 6 B = .0503).
- Gate check (gate_summary.json, cut .45): R_s0 710/710, R_s1 692/692, D2g_s0 717/717, D2g_s1 753/753 targets on-topic. These counts are measured sims, not proof of the gate: D2g far_recall (D2g_s0 and D2g_s1, all OK) was ungated at dd41be2 and was on-topic by chance. connect_clusters counts 2 targets per move.
- Disclosed: my post_run.sh had a bug. It looked for the D2 log in RUN/ instead of RUN/d2/, so the first D2g_s0 gate check did not run. I fixed it, reran the D2g_s0 gate check (717/717 OK) and restarted post_run for D2g_s1. No run data was affected.

## Do4: 6 rows per run (<run>.health_table.json; round-5 value in brackets)
| run | sensors_fire | no_pegged_need (longest) | kind_entropy bits | target_share | prediction_correlation r | off_topic_vs_b (B .0503) |
|---|---|---|---|---|---|---|
| R_s0 | PASS  [PASS ] | PASS 1 [PASS 1] | PASS 2.527 [PASS 2.374] | PASS 0.0126 [PASS 0.0124] | FAIL -0.0321 [FAIL -0.0626] | PASS 0.0415 [PASS 0.0186] |
| R_s1 | PASS  [PASS ] | PASS 2 [PASS 1] | PASS 2.584 [PASS 2.584] | PASS 0.0122 [PASS 0.0161] | FAIL -0.0262 [FAIL -0.028] | PASS 0.0349 [PASS 0.0319] |
| D2g_s0 | PASS  [PASS ] | PASS 3 [PASS 1] | PASS 2.15 [PASS 2.106] | PASS 0.0121 [PASS 0.0126] | FAIL -0.0269 [PASS 0.0035] | PASS 0.042 [PASS 0.0419] |
| D2g_s1 | PASS  [PASS ] | PASS 2 [PASS 1] | PASS 2.39 [PASS 2.264] | PASS 0.0167 [PASS 0.0091] | FAIL -0.0073 [PASS 0.0506] | PASS 0.0225 [FAIL 0.0602] |

## Failures with cause
- prediction_correlation (row 5) FAILS in all 4 runs (r -.032/-.026/-.027/-.007, n 2384). In round 5 it failed in R_s0/R_s1 and passed in D2g (.0035/.0506). Cause not established. All |r| < .07 at n=2384, so the values are close to zero in both rounds. Round 6 changed only target eligibility, not the predictor, so I list this as unexplained and do not attribute it to the gate. No extra runs were made to test it (outside this order).
- off_topic_vs_b passes everywhere, but R_s0 rose from .019 (r5) to .041, still below B .050. Every target was on-topic (gate check), so the off-topic share comes from reply text, not from the choice of target. In row6_by_kind.json, predict is the most off-topic kind in R_s0/R_s1/D2g_s0 (.069/.076/.068; the other kinds are .00-.05). Examples from D2g_s0 rounds 24, 40 and 99: the target was on-topic, but the reply drifted. With round-6 pairing, the round-5 predict off-topic counts were R_s0 3/101, R_s1 4/106, D2g_s0 3/108 (r5_row6_by_kind_r6logic in scripts/row6_by_kind_r5.py). D2g_s1 predict is 0/82 off, so the drift varies by run.

## Move-kind mix vs round 5 (kind_mix_r6_vs_r5.json; share of kinded moves, r6 [r5])
| run | predict | objection | develop_neglected | connect_clusters | far_recall | revive_stale |
|---|---|---|---|---|---|---|
| R_s0 | 0.170 [0.169] | 0.187 [0.185] | 0.180 [0.182] | 0.185 [0.182] | 0.204 [0.192] | 0.073 [0.090] |
| R_s1 | 0.177 [0.177] | 0.172 [0.172] | 0.170 [0.172] | 0.155 [0.159] | 0.179 [0.172] | 0.147 [0.149] |
| D2g_s0 | 0.344 [0.180] | 0.132 [0.304] | 0.042 [0.275] | 0.197 [0.110] | 0.170 [0.075] | 0.115 [0.055] |
| D2g_s1 | 0.137 [0.214] | 0.254 [0.129] | 0.100 [0.065] | 0.257 [0.349] | 0.098 [0.085] | 0.154 [0.159] |

## Self-check
- A1 done: gate+tests b907405 (committed 2026-12-20T04:14:43Z), replay dd41be2 (04:26:11Z). The first LLM run (pilots, dev6_runs/do3/pilot.nohup) started at 04:30:20Z, so both commits come before it.
- A1 (review 2): the far_recall gate for D2 (b48851b) and its tests come after the runs. The runs were not repeated, so in the four 200-round runs D2g far_recall was ungated but measured on-topic (gate_summary.json). The order asked for the gate in both arms; it now exists in both with tests, and that part was missing in result 1.
- A2 done: 4x200-round runs finished (R_s0, R_s1, D2g_s0, D2g_s1). In every run_logs/<run>/flags.json: start_commit dd41be2, sensor_thresholds_sha256 68bbfee2... (the same as round 5 run_logs/R_s0/flags.json), max_output_tokens 512. Each <run>.health_table.json has missing_fields [].
- A3 done: row 6 passes in all four runs (.0415, .0349, .042, .0225 vs B .0503). Row 5 fails in all four; the cause is not established (see Failures).
- A4 done: suite at dd41be2: "342 passed, 4 skipped, 63 warnings in 409.04s". Skips: tests/test_bge_smoke.py:27 (bge-small not installed in the project venv), tests/test_sensor_wiring.py:264 x2 and :288 (local bge-small files not on this host). A scan of run_logs for free-text strings found only flags.json "builder" (a module path).
- A4 (review 2): suite at b48851b plus this report: "344 passed, 4 skipped, 63 warnings in 430.41s" (the 2 new production-path tests added, same 4 skips). Suite count vs the reviewer's 337 passed + 7 skipped = 344 collected at c4da499: here 346 were collected at c4da499. Three of the reviewer's extra skips are the GoalChainer v2 runtime tests, which run on this host (GC_V2_PYTHON set). The remaining 2-test difference in collection is not explained; it may be an environment-dependent parametrisation. There are no failures in either environment.
- A5 done: all artifacts are committed on hive/t-2026-12-20-omega-collapse-dev-round-6, NOT pushed (the order says no push). Range aa70c9a..HEAD.
- U1 not triggered: the .45 cut comes from round 5 (644ea5c), and the thresholds sha is unchanged (68bbfee2).
- U2 not triggered: no Vendi, interval distance or judge was computed or looked at. Only the health table rows and row6_by_kind were computed.
- U3 not triggered: every flags.json has topic "How do migratory birds find their way?", and all agent and referee models are deepseek/deepseek-v4-flash-0731. No OpenAI was used.
Standing checks:
- Committed: yes (git status clean after the final commit). Pushed: no, by order.
- Checksums: yes. The B replay is md5-identical to round 5, and the thresholds sha matches.
- Credit: n/a (no outside code or data; the runtime and WMTM pins are the same as in round 5).
- No notes or chat text in the repo: yes (run_logs scan above). Result 1 had two content words from an LLM reply in REPORT.md; they are removed in result 2.
- Full suite run: yes (A4).
- Numbers from the final runs only: yes. Rows come from the dd41be2 runs; round-5 values are shown only in brackets for comparison.
