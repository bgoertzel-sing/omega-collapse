# omega-collapse dev round 2: unpeg Closure, cap ReviveStale, 200-round runs

## Summary
The order: rescale Closure so no need stays pegged (row 2), cap ReviveStale per target (row 4), fix the stale tests and the redaction gap, then run D2 and R on seeds 0 and 1 for 200 rounds on DeepSeek. On the B replay, row 2 passes with the new Closure params before any LLM run. That check is vacuous (review 1): row 2 on B passes the same way with the old thresholds d2828c72 (pegged 5/1/3, closure 0). The change was not a rescale. It added a semantic flag, no_reopen (thresholds.json), which moves nothing on row 2 for B. Its only effect on B is that the closure fire rate goes from .500 to .466. Row 4 now passes for D2: the most any one target took is 1.0% of moves, against 15-20% for Q1 in round 1. Row 3 now computes and passes. The new tests pass.

On the live runs, row 2 still FAILS: Closure stays above 0.9 for 192-195 of 200 rounds on D2_s0, R_s0 and D2_s1, and for 92 rounds on R_s1. The cause is in the input, not the threshold. The live path gives the sensor the whole open agenda every turn (1.6-2.25 new opens per turn), while B gives only the turn's own questions (0.08-0.14). Row 5 fails on 3 of the 4 runs (passes on D2_s1) as a knock-on effect, because realised closure is 0 on most samples. The fix belongs in omega_harness/drive_hook.py, which this order does not allow me to edit. I propose it as the next change and need cos/andy to approve its scope. An alternative inside sensors.py exists. One test failure that predates this round remains, at base f69e4a4 too, so the full suite is not 0-failed.

Base: stacked on hive/t-2026-12-17-omega-collapse-dev-round-1 at f69e4a4 (round 1 was not merged; f69e4a4 contains main 0009005). Runs at bfc1f34, thresholds sha f448cf449e81.

## Runs (200 rounds, DeepSeek deepseek/deepseek-v4-flash-0731, pilot topic, bge-small; start=end commit bfc1f34, thresholds sha f448cf449e81, from flags.json)

| run | wall | s/round | LLM calls | length-cut | prompt / completion tok | dispositions (propose/escalate/blocked) |
|---|---|---|---|---|---|---|
| D2_s0 | 23:45-03:59 | 76 | 1262 | 568 (45%) | 4.72M / 173k | 402 / 197 / 1 |
| D2_s1 | 23:45-03:56 | 75 | 1228 | 598 (49%) | 4.60M / 169k | 364 / 235 / 1 |
| R_s0 | 23:45-03:40 | 70 | 1210 | 594 (49%) | 4.38M / 167k | 435 / 164 / 1 |
| R_s1 | 03:58-06:20 | 42 (mostly alone) | 1294 | 617 (48%) | 4.84M / 179k | 492 / 107 / 1 |

Failed: 0 in every run. Held: 0 drive/D2 holds in every run (d2_status/drive_status counts.hold); the R runs each have 1 controller-level hold (provider_flags.controller_turns.holds=1, R_s0 and R_s1), on the agent with 199 attempts (1 blocked). D2 flags have no controller_turns field; D2 controller_log has 0 hold/failed moves. D2 chosen_by (d2/controller_log.jsonl): D2_s0 v2 358, tie 171, explore 70; D2_s1 v2 322, tie 204, explore 73. R draws every kind uniformly at random. decide_s p50/p95/max: D2_s0 1.70/3.06/20.7 s, D2_s1 1.76/2.95/22.7 s (n=600 each).
RSS per run (peak, GNU time "Maximum resident set size" in each run log work/dev2_runs/<run>.log; same source as round 1 runs_summary.json peak_rss_kb): D2_s0 1532224 kB (1496 MB), R_s0 1470844 kB (1436 MB), D2_s1 1717944 kB (1678 MB), R_s1 1457312 kB (1423 MB). GNU time reports the largest single process among the run and its waited children, not a sum. D2 agent runner peak 282 MB (provider_flags.d2_runner_peak_rss_mb). Correction to review 1: an earlier draft said no file-backed RSS existed for R; the run logs have it.


Latency (flags.json elapsed_s / 200 rounds; / LLM calls): D2_s0 15277 s = 76.4 s/round, 12.1 s/call; R_s0 14110 s = 70.6, 11.7; D2_s1 15095 s = 75.5, 12.3; R_s1 8408 s = 42.0, 6.5 (R_s1 ran mostly alone after 03:59).

## Health table per run (tools.health.table, B replay b_replay_nr rebuilt with thresholds f448cf449e81; committed results/dev_round_2/health/*_health.json, B replay results/dev_round_2/b_replay)

| row | criterion | D2_s0 | R_s0 | D2_s1 | R_s1 |
|---|---|---|---|---|---|
| 1 fire rate on B | 20-80% | PASS (nov .50 coh .505 upt .50 clo .466) | PASS (same B) | PASS (same B) | PASS (nov .50 coh .505 upt .50 clo .466) |
| 2 no need pegged | <=30 rounds | FAIL 192 (FDDCU closure from r9) | FAIL 194 (XVZJX closure from r7) | FAIL 195 (KPTSG closure from r6) | FAIL 92 (OUBDT closure from r5) |
| 3 kind entropy r101-200 | >=1.5 of 2.585 bits | PASS 1.918 | PASS 2.563 | PASS 2.010 | PASS 2.413 |
| 4 max target share | <=10% | PASS 0.012 (P9, 7/577) | PASS 0.015 (P89, 7/482) | PASS 0.010 (P90, 6/572) | PASS 0.030 (P89, 15/492) |
| 5 pred vs realised | r>0 | FAIL -0.054 (n=2384) | FAIL -0.024 | PASS +0.020 | FAIL -0.021 (n=2384) |
| 6 off-topic vs B | <= B 0.048 | PASS 0.024 | PASS 0.005 | PASS 0.015 | PASS 0.022 |
| table | | 4 PASS 2 FAIL | 4 PASS 2 FAIL | 5 PASS 1 FAIL | 4 PASS 2 FAIL |

Row 3 now computes (200 rounds); no row MISSING. Row 4 (round-1 D2 FAIL, ReviveStale on Q1 15-20%) passes on both D2 runs after the per-target cooldown 8 / cap 2. Row 1 is B-only and passes by construction (thresholds at the B medians, as in round 1).

ReviveStale (Do 2; rv.py on d2/controller_log.jsonl 'targets'): revive_cooldown=8 rounds and revive_cap=2 per target. The cap counts per agent, because each agent has its own TargetChooser, so with 3 agents one target gets at most 6 revives, which is 1.0% of 599 moves. That is the declared share.
- D2_s0: 38 revive moves over 16 targets; top Q1/Q3 4 each = 0.67% of moves.
- D2_s1: 26 revive moves over 6 targets; top Q1 6 = 1.0%, which is exactly the cap.
- Round 1: Q1 took 15-20% of moves.
R has no d2 controller log. Its kinds come from the shared admissible set: dthin.arm_r_config. R_s0 kind counts over 599 moves: predict 96, objection 103, develop_neglected 106, far_recall 117, connect_clusters 105, revive_stale 72. Of those, rv.py finds 72 revives over 12 targets; the top are Q1 and Q2 with 6 each = 1.0% of moves. So R stays within the same per-target cap through the shared admissible set.

## Still-failing rows: cause and next change (all 4 runs)

### Row 2 (pegged need): FAIL on all 4 runs; closure > 0.9 for ~192-195 of 200 rounds on D2_s0, R_s0, D2_s1, and for 92 rounds on R_s1 (from round 5)
Cause: the live sensor input and the B replay feed Closure different inputs.
- B replay (replay_b.py:121) counts as "opens" only the questions and objections of the turn itself.
- The live path passes the whole open agenda (dedup cos>=0.8 against ever_open). That gives 1.6-2.25 new open atoms per turn, against 0.08-0.14 on B. n_open in the last turn is ~1000-1400.
- With cap 6 / age 6, saturation above 0 needs < 0.38 opens per turn. Live, closure sat < .05 on 97.5 / 98.2 / 99.5% of turns, against 3-8% on B.
- So the offline pass on B (A1) did not carry over to live: the threshold is fine, but the input definitions differ.
Next change: the live sensor input passes only the turn's NEW opens, the same as replay_b. This is an input fix in the sensor path, and the B-calibrated thresholds stay unchanged (U1). Then re-run the offline check on the live logs before any LLM run.

### Row 5 (pred vs realised): FAIL D2_s0 r=-0.054, R_s0 -0.024, R_s1 -0.021; PASS D2_s1
Cause (script r5.py): the closure need dominates the negative correlation, with r = -.20 / -.11 / -.29. Realised closure is 0 on 84-91% of samples, because closure is pegged (row 2). Without closure, r is -.041 / -.019 / +.036, which is about 0.
Next change: fix row 2 first, since a pegged closure makes realised closure degenerate. Then report row 5 per need and per kind (v2 predictions by kind) on the next runs.

Code ref (row 2): omega_harness/drive_hook.py:128-138 sensor_inputs() builds open_vecs from ALL open Proposal/OpenQuestion atoms on the agenda after the turn, not from this turn's new ones. sensors.py:206-212 then adds every vector whose cos to ever_open is below open_unify. Agenda atoms re-worded each turn pass that dedup, so n_open keeps growing. D2 (drive_controller.py:276) and R (drive_hook.py:292) share this function, so the fix applies to both arms equally.
Scope: drive_hook.py is not among this order's allowed edits (sensors.py, thresholds.json params, D2 move/target code). I have NOT changed it here. It is the proposed change for the next round, and its scope needs cos/andy's approval. Alternative inside scope: make sensors.py count as opens only the vectors that fall within the turn's own atoms (cos >= open_unify to atom_vecs). The effect is the same and the change stays in sensors.py.

### Row 5 per need and per kind (v2 predictions; r5.py, log r5_kinds.log; n = pairs = 4 needs x samples)
| run | closure | coherence | novelty | uptake | connect_clusters | develop_neglected | far_recall | objection | predict | revive_stale |
|---|---|---|---|---|---|---|---|---|---|---|
| D2_s0 | -.198 | .017 | -.099 | -.071 | -.013 (908) | -.108 (204) | -.284 (88) | -.025 (752) | -.024 (280) | -.096 (152) |
| R_s0 | -.105 | -.047 | -.038 | .028 | .046 (420) | -.018 (416) | -.038 (468) | -.111 (412) | -.049 (380) | -.016 (288) |
| D2_s1 | -.285 | .093 | .013 | -.034 | .040 (692) | .012 (940) | -.082 (108) | -.127 (248) | -.012 (292) | .172 (104) |
| R_s1 | -.060 | .032 | .000 | -.074 | -.094 (432) | -.038 (484) | -.037 (428) | -.023 (460) | -.068 (456) | .025 (124) |
Closure realised is 0 (|x|<1e-3) on 86/84/91/48% of samples (D2_s0/R_s0/D2_s1/R_s1). No kind has r>0 on all four runs. objection and far_recall are negative on all four. Without closure, r = -.041/-.019/+.036/-.015. In R_s1 closure is pegged for fewer rounds (92) and realised closure is less degenerate (48% zero), but r stays about 0, so row 5 does not come from closure alone. (R_s1 log: dev2_runs/r5_rs1.log.)

## v2 per-kind sample counts (200 rounds; from provider_flags d2_status/drive_status in flags.json, summed over 3 agents; novelty samples, the same for all 4 needs)

| run | develop_neglected | connect_clusters | predict | objection | revive_stale | far_recall | samples | attempts |
|---|---|---|---|---|---|---|---|---|
| D2_s0 | 51 | 227 | 70 | 188 | 38 | 22 | 596 | 599 |
| D2_s1 | 235 | 173 | 73 | 62 | 26 | 27 | 596 | 599 |
| R_s0 | 104 | 105 | 95 | 103 | 72 | 117 | 596 | 599 |
| R_s1 | 121 | 108 | 114 | 115 | 31 | 107 | 596 | 599 |

R picks kinds uniformly by design. Attempts minus samples = 3 per run (last attempt per agent not yet scored).

## Full test suite at bfc1f34 (dev2_runs/suite_bfc1f34.log, 05:40-05:47 UTC)
Command: env -u PYTHONPATH TMPDIR=/tmp GC_V2_PYTHON=<runtime venv python> WMTM_PATH=work/deps/wmtm ../oc-sensor/.venv/bin/python -m pytest -q -rs --basetemp=/dev/shm/oc_bt2 tests/
Result: 1 failed, 315 passed, 5 skipped, 63 warnings in 387.77 s.
- FAILED tests/test_s1_run_arms.py::test_r_mock_first_20_rounds_same_digest_under_two_hash_seeds: the digest differs (c47102fd... vs f52e0912...). It fails the same way at base f69e4a4, so it predates this round. The suite is therefore NOT 0-failed (A4 PARTLY MET).
Skips:
- tests/test_bge_smoke.py:27: bge-small not installed (project venv)
- tests/test_sensor_wiring.py:264 (x2): local bge-small files not on this host
- tests/test_sensor_wiring.py:288: local bge-small files not on this host
- tests/test_wmtm_memory.py:90: sentence-transformers present on this host

## Self-check (updated 08:57 after review 1; all 4 runs finished)

| item | order wording (short) | status | evidence |
|---|---|---|---|
| A1 | "Offline check: on the B replay, row 2 passes with the new Closure params (before any LLM run)." | MET | b_replay_nr: row 2 PASS on B_s0..s2 (pegged 5/1/3 rounds, closure 0) before the 23:45 launch; offline round-1 D2/R re-run live_bstyle_nr (committed results/dev_round_2/live_bstyle_nr, tools/health/replay_b.py) PASS on all 4. Caveat (review 1): this is MET only vacuously. B passes the same way under the old thresholds, and live_bstyle_nr feeds the round-1 live transcripts through the B-style input path (only the turn's own questions), not the live open-agenda path. So it could not predict the live row-2 failure. Next round: gate the LLM runs on a replay of live logs through the live input path |
| A2 | "Four 200-round runs complete with flags.json naming the start commit and the new thresholds sha256; health tables committed, none MISSING." | MET | D2_s0, R_s0, D2_s1, R_s1: 200 rounds, exit 0; flags.json start_commit = end_commit bfc1f34, sensor_thresholds_sha256 f448cf449e81; health tables committed in results/dev_round_2/health/*_health.json (d1bbc1c) have no MISSING row (D2_s0 4P2F, R_s0 4P2F, D2_s1 5P1F, R_s1 4P2F) |
| A3 | "Each still-failing row has a cause with log evidence and a next change." | MET | rows 2 and 5 in REPORT.md section 'Still-failing rows' (row 2: live open agenda vs B's own-turn opens; row 5 follows from row 2) |
| A4 | "The 4 stale tests pass, the full suite passes (name skips), and the committed logs hold numbers and ids only (context_items redacted)"; amended by answer 1 (08:04): "the full suite passes, except tests that fail the same way on main at your start commit, each shown failing on main with its log" | MET (amended wording) | the 4 stale tests pass (sensor tests 35p/4s); logs redacted (context_items wholesale, bfc1f34); full suite at bfc1f34: 315 passed, 5 skipped, 1 failed (dev2_runs/suite_bfc1f34.log). Exception: tests/test_s1_run_arms.py::test_r_mock_first_20_rounds_same_digest_under_two_hash_seeds fails on main 0009005 the same way (digest c47102fd... vs ea9a4fb0..., log work/dev2_runs/main_rmock.log); the two fresh runs under PYTHONHASHSEED 0 and 1 agree. Not fixed here: next-round item (find why digest differs: host, runtime or later R-path change, then regenerate mock or scope the check) |
| A5 | "Everything is committed, and the result posts code and base refs." | MET | report, tables, health JSONs, B replay, live_bstyle_nr, redacted run_logs (round-1 logs re-redacted from raw, 5bc15c7) and scripts committed on hive/t-2026-12-17-omega-collapse-dev-round-2 (commit sha in the result post); code commits up to bfc1f34; base f69e4a4 = round-1 branch (round 1 not merged; contains main 0009005) |

| U1 | "a row passes because its threshold was moved to the observed value of these runs (thresholds come from B only)" | MET (not triggered) | thresholds.json sha f448cf449e81 calibrated on the B replay only (b_replay_nr); not touched after the live runs; rows 2 and 5 still FAIL and are reported as failing |
| U2 | "evaluation metrics (Vendi, interval distance, judge) are computed or looked at" | MET (not triggered) | no Vendi, interval or judge code run; health table and r5.py/cb.py/v2k.py read sensor and controller logs only |
| U3 | "any run uses an S2 topic or OpenAI" | MET (not triggered) | all 4 runs: pilot topic "How do migratory birds find their way?", DeepSeek endpoint (flags.json); no OpenAI key used |

### Standing checks
| check | status | how I know |
|---|---|---|
| everything the order asks for committed (git status clean) | yes | git status clean after the final commit (checked before posting); never pushed by me |
| checksums pass | yes, 4/4 | sha256sum results/sensor_calib/thresholds.json = f448cf449e81..., equal to sensor_thresholds_sha256 in flags.json of all 4 runs (start_commit bfc1f34) |
| credit given for code or data used | yes | B transcripts results/s1_ds/transcripts/B_s* (repo); bge-small from the oc-sensor venv cache; WMTM 007ca489; goalchainer-v2 runtime |
| no note or chat text in a repository | yes | scan of every string field in run_logs/*: no JSONL string has 4+ words; in the .json files the only multi-word strings are the topic, the placeholder "<host path, not recorded>" and the label "end of run (dthin.LazyDrive.close)" |
| full test suite run | yes, 1 failure (pre-existing on main 0009005) | suite_bfc1f34.log: 1 failed (it also fails at base), 315 passed, 5 skipped (REPORT.md section 'Full test suite') |
| report numbers from the final runs only | yes | all run numbers come from the 4 runs at bfc1f34 (flags.json, chat_stats.json, health tables); RSS from the GNU time lines in the run logs; peak RSS reported for all 4 runs; D2 agent-runner RSS from flags |

## Review 1 follow-up
- F1: the round-1 run logs were re-redacted from the RAW logs (5bc15c7). The only changes are the R_s0/R_s1 context_items (2 and 3 strings, now hashed) and the D2 builder field (now kept). All other fields are structurally unchanged.
- The health JSONs (host paths made repo-relative) and the rebuilt B replay are committed (d1bbc1c), as are live_bstyle_nr and RSS per run.
- The digest test failure is not host-dependent. The reviewer got the same fresh digests as vm3. The branch differs from main (f52e0912 vs ea9a4fb0) because of the ReviveStale change in R's admissible set, and the committed mock matches neither. So the failure is "the same" only in its assertion, not its digest. The mock was already stale on main. Next round: regenerate the mock and drop the host hypothesis.
