# t-2026-12-17-omega-collapse-sensor-fix: sensor fixes, B-only calibration

## Summary
The order asked for fixes to the four need sensors (Novelty, Coherence, Uptake, Closure). The goal was that thresholds calibrated on the B runs alone still fire inside the 20-80% band on the out-of-sample A runs, and that no need stays pegged for more than 30 rounds. Calibrating on B alone with the old sensors fails: A_s1 Closure fires 85.7%, A_s2 Coherence fires 9.6%, and Closure stays pegged for 106 rounds on A_s0 and 69 on A_s1. Four switches together fix this: `novelty_atom="share"`, `rel_window=30`, `closure_cap=6` and the new `open_unify=0.80`. With all four on, all 24 need×run fire rates fall between 26.5% and 77.9%. The longest peg is 5 rounds (B_s0 Uptake), and the longest Closure peg on A is 2 rounds. These four values are now the defaults in `SensorParams`.

With all switches off, the code reproduces the committed results/sensor_calib exactly (canary diff 0.0). The full test suite has no regressions against base 117b839. Two things are still open. First, A_s1 Closure (77.9%) is close to the top of the band. Second, the A-run Uptake rates (26.5-27.6%) are close to the bottom. Both pass but leave little margin.

Review 1 fixes (commit after 8415b89): the default maps in `SensorParams` are now the B-only calibrated maps from thresholds.json, so the defaults are one consistent set. Before this fix the mock D2 run pegged Novelty and Coherence. The 200-round mock D2 rerun on the fixed defaults gives proposed 50.7% and escalated 49.2%; base 117b839 gave 73.3% and 26.5%. Novelty and Coherence no longer peg. Uptake still pegs in the mock run for up to 133 rounds, because the mock extractor yields no new atom on 365 of 600 turns. A real-LLM D2 run is needed to tell whether this happens outside the mock. The A runs were out of sample for the fit but were looked at while choosing the switch values, so they are not a blind test.

## Self-check
| item | status | evidence |
|---|---|---|
| A1 fire table 4x6 + LORO over B, all 20-80 or each miss named | done | results/sensor_calib/report.json `fire_rate` (§3): 24/24 in 26.5-77.9%, no miss; `loro` B_s0/B_s1/B_s2 (§3) all in band (32.4-66.9%); A runs are out of sample (`out_of_sample`=A_s0..2, `calib`=B_s0..2) |
| A2 peg table <= 30 rounds | done | report.json `health.*.max_pegged_rounds_hi/lo` (§3): max 5 (B_s0 Uptake), all `peg_test_pass_30` true; Closure on A max 2 |
| A3 thresholds + all params in one committed file, full precision, sha256, tables reproduce | done | results/sensor_calib/thresholds.json (thresholds unrounded, e.g. N 0.6510644955836223, plus every SensorParams field); `python -m tools.sensor_replay.reproduce CACHE results/sensor_calib` printed `REPRODUCE OK` (6/6 runs, fire and peg ==, no tolerance; output committed as results/sensor_calib/reproduce.out); `sha256sum -c SHA256SUMS` OK |
| A4 no sensor imports eval metrics; only s1_ds A/B transcripts read | done | `grep -nE "^\s*(import|from) " omega_collapse/memgoal/sensors.py` -> only `__future__`, `dataclasses`, `numpy`; grep for vendi/interval/eval/topics in sensors.py and tools/sensor_replay hits only the docstring saying none is used. Files opened (report.json `opened`): results/s1_ds/transcripts/{A_s0,A_s1,A_s2,B_s0,B_s1,B_s2}/{omega_run.json,transcript.jsonl}, 12 files, nothing else (units.load_run refuses any other run) |
| A5 mock-run dispositions reported, all committed with code and base refs | done (rerun after review 1) | 200-round mock D2 run (`drive_controller --rounds 200 --seed 7 --core v2_native`, controller unchanged from base 117b839, default NeedSensors = new defaults incl. the B-only calibrated maps): 600 decisions, proposed 50.7%, escalated 49.2%, held 0%, blocked 0.17%, failed 0, explored 9.8%; v2 calls 2398, failures 0. Base 117b839 (docs/D2_CONTROLLER_REPORT.md): proposed 73.3%, escalated 26.5%, held 0%, blocked 0.2%, explored 9.8%. Peg table §3b (`python -m tools.sensor_replay.mock_pegs`). Evidence results/sensor_fix_mock/{decisions.jsonl,flags.json,pegs.json} (text-free), the review-0 run with unit maps in r0_unit_maps/, SHA256SUMS OK |
| U1 (useless if one run decides a tight threshold) | done | threshold = median over all three B runs pooled; B LORO thresholds (drop one B run) N .6487-.6551, C .6799-.6841, U .6389-.6449, Clo .4693-.4820, and the held-out B run stays in band each time, so no single run sets it |
| U2 (useless if N+C summed, or Vendi/interval distance/S2 topics used) | done | Novelty and Coherence are separate entries of the 4-need level vector and are never added (sensors.py `sat = np.array([self._novelty(...), self._coherence(v), ...])`); per-run corr(N,C) level 0.29-0.39 (report.json `health.*.corr_nov_coh_level`); no Vendi, interval distance or S2 topic code imported or called (A4 grep) |
| Do 1-6 | done | Do 1 `--calib`; Do 2 `novelty_atom="share"`; Do 3 `rel_window=30` (window declared); Do 4 `closure_cap=6` + `open_unify=0.80` (declared); Do 5 full precision + reproduce.py; Do 6 = A5 |

Standing checks
| check | answer | how I know |
|---|---|---|
| everything committed, git status clean | yes | `git status --short` empty after the final commit; committed, not pushed (hive rule: never push, merge after review) |
| checksums pass | yes | `sha256sum -c SHA256SUMS` OK in results/sensor_calib and results/sensor_fix_mock |
| credit for code/data used | yes | builds on sensor-replay (PR #18) and D2 controller (PR #17), both in base 117b839; data = results/s1_ds transcripts already in the repo; no outside code |
| no note or chat text in a repository | yes | added files are code, numbers and this report; mock decisions.jsonl keeps no task/move/context/text fields (key check); grep of added lines for transcript phrases 0 hits |
| full test suite run | yes | full `pytest -q tests/` on the review-1 code: 219 passed / 50 failed / 6 errors / 2 skipped; FAILED/ERROR set identical to base 117b839 (56 = 56), none in test_sensors (§4) |
| report numbers from final runs only | yes | §3 = committed results/sensor_calib/report.json (final full-precision run, reproduced by reproduce.py); A5 numbers = committed results/sensor_fix_mock/flags.json; §2 is the labelled sweep history that led to the choice |

## Review 1 fixes
- The `SensorParams` default maps (nov/coh/upt/clo lo/hi) were unit maps while the switches were on; with `rel_window` on, raw N/C is centred on 0, so the mock run pegged N and C. The defaults now equal results/sensor_calib/thresholds.json `params` (one consistent set); `test_default_params_equal_committed_calibration` pins this, and `_LEGACY` in the tests sets the old unit maps explicitly.
- Mock D2 rerun with the fixed defaults; peg stats measured per need (§3b). N and C no longer peg. Uptake still pegs in the mock: the mock extractor yields a new atom on only 235 of 600 turns (`n_new_atoms` 0 on 365); `_uptake` returns 0 sat (level 1) whenever the speaker's previous move added no new atom or no respondent added a new atom (sensors.py `_uptake`), which covers most mock turns. That is a property of the mock path, not evidence about real runs; the replay on real transcripts (§3) has Uptake max peg 5.
- `open_unify` docstring: atoms past `closure_cap` still block re-opening until `max_age`.
- reproduce.py `--tol-turns K` (default 0 = exact): one B_s1 turn sits bit-exactly on a pooled-median threshold, so a cache rebuilt elsewhere may flip it; use `--tol-turns 1` off-machine.
- Caveat: the A runs were out of sample for the fit, but the switch values in §2 were chosen while looking at A fire rates and pegs, so A is not a blind test of the chosen setting.

## 1. What changed (branch hive/t-2026-12-17-omega-collapse-sensor-fix, base 117b839, committed, not pushed)
| file | change |
|---|---|
| `omega_collapse/memgoal/sensors.py` | 4 switches in `SensorParams` (0/"any" = old behaviour): `novelty_atom` (Do 2: fraction of a turn's atoms that are new, not "any new atom"), `rel_window` (Do 3: Novelty/Coherence raw minus the median of the run's previous N raw readings), `closure_cap` (Do 4: an open atom weighs nothing after N turns), `open_unify` (Do 4b: a new open atom at cos >= x to an already-open atom is a restatement and is not added again). |
| `tools/sensor_replay/calibrate.py` | `--calib R,..` fits mappings and thresholds on a subset and scores the rest out of sample. LORO runs only inside the calibration set. `--set field=value` overrides SensorParams. The report records `calib`, `out_of_sample` and `overrides`. |
| `tests/test_sensors.py` | 5 new switch tests, a defaults test and (review 1) a defaults = thresholds.json test. The older tests pin the pre-fix behaviour through `_LEGACY` (all switches off, unit maps). 22/22 pass. |
| `tools/sensor_replay/reproduce.py` | Do 5: rebuilds fire/peg tables from the committed thresholds.json and compares exactly. |
| `results/sensor_fix_mock/` | Do 6: text-free decisions and flags of the 200-round mock D2 run, SHA256SUMS. |
| `results/sensor_calib/` | thresholds now at full precision; reproduce.out added; regenerated with B-only calibration on the new defaults. SHA256SUMS regenerated. |

## 2. Path to the chosen setting (B-only fit, A = out of sample; fire % N/C/U/Clo, Closure max peg in rounds)
| variant | A_s0 | A_s1 | A_s2 | verdict |
|---|---|---|---|---|
| base 117b839, all-6 fit | 63/45/42/71, peg 68 | 68/39/37/76 | 79/21/39/40 | peg fails |
| share | 58/27/28/75, peg 106 | 76/20/26/86, peg 69 | 62/10/27/54 | C and Clo out of band, peg |
| share+rel30 | 47/49/28/75, peg 106 | 51/51/26/86, peg 69 | 49/52/27/54 | A/B shift fixed, peg |
| share+cap12 | 58/27/28/77, peg 106 | 76/20/26/85, peg 40 | 62/10/27/53 | cap alone is not enough |
| share+rel30+cap6 | 47/49/28/78, peg 84 | 51/51/26/83, peg 10 | 49/52/27/52 | A_s0 peg |
| +open_unify 0.85 | 47/49/28/69, peg 2 | 51/52/26/81, peg 6 | 49/53/27/53 | A_s1 Clo 81 |
| **+open_unify 0.80 (chosen)** | 47/49/28/64, peg 1 | 51/53/27/78, peg 2 | 49/52/27/54, peg 1 | all in band |

Why open_unify: in A_s0 rounds >= 100 there are 551 opens. 94% of them have cos >= 0.80 to an earlier open, and on inspection they restate an earlier open question in new words. The Closure peg came from these restatements piling up, not from real unresolved questions.

## 3. Final numbers (results/sensor_calib)
| run | N | C | U | Clo | max peg (hi) |
|---|---|---|---|---|---|
| A_s0 (OOS) | 46.8 | 49.1 | 27.6 | 63.6 | 1/1/0/1 |
| A_s1 (OOS) | 50.9 | 52.7 | 26.5 | 77.9 | 1/0/0/2 |
| A_s2 (OOS) | 48.8 | 52.3 | 26.7 | 53.7 | 1/3/0/1 |
| B_s0 | 48.9 | 49.2 | 58.2 | 47.6 | 1/0/5/0 |
| B_s1 | 49.6 | 52.9 | 54.0 | 41.1 | 1/1/1/0 |
| B_s2 | 51.5 | 47.8 | 37.7 | 61.8 | 2/4/2/1 |

B LORO (within B): B_s0 48.9/48.8/63.4/46.7, B_s1 49.1/54.3/55.7/34.1, B_s2 51.6/46.7/32.4/66.9. Thresholds: N .651, C .682, U .641, Clo .471.

## 3b. Mock D2 run pegs (results/sensor_fix_mock/pegs.json; share of observations with level > .9 / longest run of rounds with all obs > .9 / with any obs > .9)
| need | fixed defaults (calibrated maps) | review-0 (unit maps) |
|---|---|---|
| Novelty | 7.2% / 0 / 11 | 81.8% / 40 / 195 |
| Coherence | 0.5% / 0 / 2 | 95.0% / 185 / 194 |
| Uptake | 94.5% / 133 / 188 | 84.7% / 69 / 188 |
| Closure | 46.8% / 15 / 51 | 7.3% / 0 / 6 |

Uptake fails the 30-round limit in the mock only (mock extractor/embedder, see Review 1 fixes).

## 4. Checks
- Canary: with all switches off, the run (`--set novelty_atom=any --set rel_window=0 --set closure_cap=0 --set open_unify=0`, all 6 runs) reproduces 117b839 results/sensor_calib. Thresholds and fire rates differ by 0.0.
- The new defaults with no overrides reproduce the do6_cap6_ou80 sweep exactly (diff 0.0).
- Full pytest after review 1 (`pytest -q tests/` on the final code): 219 passed, 50 failed, 6 errors, 2 skipped; FAILED/ERROR set identical to base (56 = 56, `comm -3` empty); +1 = the new defaults test. Before review 1 (bb1c6ad): 218 passed, 50 failed, 6 errors, 2 skipped. Base 117b839: 213 passed, 50 failed, 6 errors, 2 skipped. The FAILED/ERROR sets are identical (56 = 56, `comm` diff empty) and none is in test_sensors (21/21 pass); they are ModuleNotFoundError/RuntimeError outside the sensor scope, i.e. environment. +5 passed = the new switch tests.
- Do 5 reproduce: `python -m tools.sensor_replay.reproduce CACHE results/sensor_calib` -> REPRODUCE OK (6/6 runs, fire and peg tables ==); rerun after review 1 on the new defaults: same output, REPRODUCE OK.
- Leak check of the added lines against seed strings: 0 hits.

## 5. Choices the order left open
- The switch values were picked by the order's criteria (20-80 band out of sample, peg <= 30), taking the mildest value that passes: cap 6 rather than 12, and ou 0.80 because 0.85 leaves A_s1 Clo at 81.
- `rel_window` uses the median over all speakers, so a single speaker's habits do not set the baseline.
- The controller interface is unchanged (same SensorParams/NeedSensors API), so the controller wiring was not touched.

## 6. Open
- Uptake pegs in the mock D2 run (133 rounds); a real-LLM D2 run is needed to say whether it pegs outside the mock.
- A was seen while choosing switch values; a fresh held-out run would be the blind test.
- A_s1 Closure at 77.9% and A Uptake at about 27% pass, but with little margin.
- Uptake is the only need that differs a lot between A and B (A about 27%, B 38-58%). That may be a real difference between the arms, not a sensor fault.
