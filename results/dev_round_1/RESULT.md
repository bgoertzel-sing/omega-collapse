# dev-round-1 result 2 (after review 1)

## Summary

Four 100-round runs on DeepSeek (deepseek/deepseek-v4-flash-0731 via the hive endpoint): D2 seeds 0/1 and R seeds 0/1, pilot topic "How do migratory birds find their way?", real bge-small embeddings. All four finished 100/100 rounds with the gate ok, 0 retries and 0 empty replies. The runs ran at commit 5c33229 with thresholds results/sensor_calib/thresholds.json sha256 d2828c72… (the same for all four runs and the three B replays). D2 used core v2_native. R ran through `s1_run.py --arm R`, whose builder is `dthin.arm_r_config`.

Health rows: row 1 PASS everywhere, but by construction (see below). Row 2 FAIL in all runs: closure is pegged above 0.9 for all three agents in every run. Row 3 MISSING (100-round runs). Row 4 FAIL for D2 (one open question, Q1, gets 15-20% of moves) and PASS for R. Row 5 is about zero everywhere (D2_s0 +0.013 PASS; the rest about -0.04 FAIL). Row 6 PASS everywhere. Open decision for round 2: the closure sensor's saturation rule (sensors.py:151-158) and D2's ReviveStale re-targeting of a never-answered question. Both are in frozen files that I did not edit.

## Runs (all at 5c33229; logs in run_logs/, redacted)

| run | s/round | peak RSS MB | LLM calls | length-cut | dispositions | decide_s p50/p95/max |
|---|---|---|---|---|---|---|
| D2_s0 | 78.1 | 1128 | 640 | 306 | 174 propose / 125 escalate / 1 blocked | 1.88 / 3.15 / 7.17 |
| D2_s1 | 77.5 | 1125 | 652 | 315 | 190 / 109 / 1 | 1.87 / 3.07 / 7.38 |
| R_s0 | 78.8 | 1163 | 644 | 289 | 202 / 97 / 1 (all 299 uniform draws) | - |
| R_s1 | 37.9 | 1141 | 692 | 328 | 206 / 93 / 1 (all 299 uniform) | - |

R_s1 ran alone after the other three finished (launch.sh), so it has a lower s/round. Peak RSS is the whole process tree, from runs_summary.json.

## Health table

| row | D2_s0 | D2_s1 | R_s0 | R_s1 |
|---|---|---|---|---|
| 1 sensor fire rate | P 0.50 | P 0.50 | P 0.50 | P 0.50 |
| 2 pegged need | F 96 | F 93 | F 95 | F 97 |
| 3 entropy r101-200 | M (2.208 whole run) | M (2.428) | M (2.582) | M (2.567) |
| 4 top target share | F 0.148 Q1 | F 0.197 Q1 | P 0.028 | P 0.046 |
| 5 pred vs realised | P r=0.013 | F -0.043 | F -0.043 | F -0.045 |
| 6 off-topic vs B 0.050 | P 0.044 | P 0.021 | P 0.031 | P 0.035 |

Row 1 is 0.50 by construction: the B-only calibration puts each threshold at the median of B levels, so on these thresholds row 1 tells us nothing.

## v2 per-kind sample counts

D2 (v2_native, from d2_status.samples in flags.json; 296 per run):

| run | develop_neglected | connect_clusters | predict | objection | revive_stale | far_recall |
|---|---|---|---|---|---|---|
| D2_s0 | 99 | 31 | 16 | 12 | 95 | 43 |
| D2_s1 | 45 | 89 | 60 | 27 | 55 | 20 |

R (uniform draw by design; attempts_by_kind summed over the three agents, v2_samples/*.json):

| run | develop_neglected | connect_clusters | predict | objection | revive_stale | far_recall |
|---|---|---|---|---|---|---|
| R_s0 | 50 | 51 | 45 | 55 | 52 | 46 |
| R_s1 | 52 | 41 | 56 | 53 | 38 | 59 |

## Causes of failing rows (corrected after review 1)

- **Row 2 (all runs): closure pegged for all three agents in every run** (per_stream D2_s0 95/95/96, D2_s1 92/93/91, R_s0 95/95/95, R_s1 96/97/97). In omega_collapse sensors.py:151-158, closure satisfaction falls below 0.05 on 97-99% of turns once the open-question mass reaches clo_hi (1.33), so the closure need goes to level 1 and stays there. My guess (not tested) is that open questions build up faster than they get answered in a 3-agent DeepSeek dialogue, which would make this a problem with how the sensor is scaled rather than a controller fault. It is the same for D2 and R, so the controller arm does not drive it.
- **Row 4 (D2 only): Q1 is an open question that is never answered** (answer_cos best 0.80, below the answer threshold). D2's ReviveStale keeps re-targeting it: s0 38/38 moves on Q1 in rounds 9-54, s1 55/56 in rounds 65-98. R draws kinds uniformly, so it does not concentrate (P).
- **Row 5: r is about 0 in all four runs** (D2_s0 +0.013 passes only barely). Hypothesis, not tested: with closure pegged at level 1, a need that no move lowers dominates the realised need reduction, so predicted and realised changes do not track each other. R is uniform by design (drive_hook.py:179-185, dthin.py:98-104), so `uniform 299 / v2 0` is expected, not a fault.
- My earlier claims are withdrawn: "D2 logs no v2 snapshot" (the reader missed s1_run's d2_status; fixed in 1a2d8ae), "one agent's closure saturates" (it is all agents), and "check why R stays uniform" (that is by design).

## Review 1 notes answered

- Sensor records 320-346 against 300 controller decisions: one sensor record per transcript turn. Each transcript has 299 move turns (300 decisions minus 1 blocked, which makes no turn) plus turns with move=None: D2_s0 299+21=320, D2_s1 299+27=326, R_s0 299+23=322, R_s1 299+47=346. The move=None turns are the scaffold's reactions: when the referee rules an utterance an interaction, each target replies outside the controller (vendor/semantic-collapse-replication/simulation/environment.py:59-85). Checked: 20/21, 26/27, 20/23 and 44/47 of them come straight after another speaker's move turn in the same round. I have not classified the other 1-3 per run (they may be a second target's reply). This is vendored behaviour, not a harness fault.
- same_thresholds now covers the run thresholds too: all four runs log path results/sensor_calib/thresholds.json, sha256 d2828c72…, the same as the B replays.
- Mock canary logs moved from tools/rt_tools/canary*/ to results/dev_round_1/rt_canary/.

## Round-2 changes, ranked (none made in this task; the files are frozen or out of scope)

1. **Row 2 (and through it row 5): rescale the closure sensor.** Raise clo_hi above 1.33 or lower closure_cap/max_age, so the open-question mass stops sitting at the top of the band (sensors.py:151-158, the `_closure` mass to `_unit(clo_lo, clo_hi)` step). First check: re-run the health table on these logs with the new parameters before any new LLM run.
2. **Row 4 (D2): cap ReviveStale re-targeting of one atom.** Add a per-target cooldown or a retry limit for a question that is never answered, so Q1 cannot take 15-20% of moves (s0 38/38 moves on Q1 in rounds 9-54, s1 55/56 in rounds 65-98).
3. **Row 5: re-measure after change 1.** If r stays about 0 once closure is unpegged, look at how D2 predicts need reduction per kind (the v2 status samples) rather than at the sensors.
4. **Row 1 (uninformative, not failing): calibrate on B and D2/R together, or on a held-out B seed,** so row 1 is no longer 0.50 by construction.

## Self-check
| Row | State | Evidence |
|---|---|---|
| A1 | done | 4 runs (D2/R x s0/s1), 100 rounds, DeepSeek `deepseek/deepseek-v4-flash-0731` at llm.a.singularitycompute.com. `run_logs/*/flags.json`: rounds 100, start_commit and end_commit 5c33229, `sensor_thresholds` sha256 d2828c72…ebd6 (grep on all 4); D2 core `v2_native`. |
| A2 | done | `health/{D2_s0,D2_s1,R_s0,R_s1}_health.{json,log}`, shown in "Health table". B side = `b_replay/B_s0..s2`. Only row 3 is MISSING: it needs rounds 101-200 and these are 100-round runs. |
| A3 | done | "Causes of failing rows" (r2 closure, r4 D2 Q1 revive, r5 relevance, each with log lines/counts) and "Round-2 changes, ranked", each change tied to a row. |
| A4 | done | 1fff338 (ancestor of HEAD): RUNTIME_VM3.md digest suffix `…a516`; capacity column `d2_runner_peak_rss_mb`; `git ls-files tools/rt_tools` lists 6 files; doc paths point to tools/rt_tools. |
| A5 | done (committed); push not possible | Branch hive/t-2026-12-17-omega-collapse-dev-round-1. Code ref = this commit; run/base ref 5c33229; main at 666d024. vm3 has no GitHub credentials, so the branch is handed over through the hive result. |
| U1 | not triggered | No Vendi, interval-distance or judge metric was computed or read. `grep -rli "vendi\|judge" results/dev_round_1` finds nothing. |
| U2 | not triggered | All 4 flags.json have topic "How do migratory birds find their way?" and endpoint singularitycompute. A grep for openai and for the S2 topics in results/dev_round_1 finds nothing. `results/s1_oa*` was not read. |

Standing checks:
- Committed: yes (git status clean after the commit). Pushed: no (no credentials on vm3; see A5).
- Checksums: n/a. There are no checksum files. The thresholds sha256 d2828c72 is the same in all 4 flags.json and matches the current file.
- Credit: yes. Code and data used: `vendor/semantic-collapse-replication` (simulation), dthin's `arm_r_config` (R arm via `s1_run --arm R`), the S1-DS B transcripts `results/s1_ds/transcripts/B_s0-2` (B replay), and WMTM 007ca489.
- No note or chat text in the repository: yes. Only results, redacted logs, docs and tools are committed.
- Full test suite: yes, at 92606cd: 306 passed, 4 failed, 7 skipped. The 4 failures are in tests/test_sensor_wiring.py (file params equal the SensorParams defaults). They fail the same way at base 5c33229 (4 failed, 10 passed, 3 skipped), so the branch did not cause them. The skips are the v2 runtime and bge-small being absent from the test venv.
- Numbers come from the final runs only: yes, the 4 runs at 5c33229 and the health re-run after the reader fix (1a2d8ae).
