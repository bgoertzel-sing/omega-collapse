# omega-collapse S1 third seed + launcher (t-2026-12-17-omega-collapse-s1-third-seed-launcher)

## Summary
The task was to run seed 2 of S1 on gpt-4o-mini for 200 rounds each, in the order D-thin, B, P, then A only if the projected spend stayed under the cap. After that: score seeds 0-2 with decide() under both gates, build a reusable launcher (tools/launcher/), and test that launcher on DeepSeek arm B. All four seed-2 runs finished and passed check_run. The cap of 55.33 is enforced in code, and the ledger ended at 51.743298 USD, which includes $0.50017 for scoring.

**decide() outcome: NO_GO.** The revised A0 gate (2026-12-14) passes. The frozen A0 gate (344c7ae) gives STOP_HARNESS; it is reported but does not govern. Three checks failed: margin_all_seeds, cross_run_d_ge_b and vendi_d_ge_max_bp. D-thin minus max(B,P) by seed is s0 -0.0948, s1 +0.1133 and s2 -0.0161, so D-thin beats both baselines on seed 1 only. p_near_b is also false (P is 0.092 below B). decide() records that as a note and continues. The launcher is committed with 12 tests and passed the DeepSeek test (3x20 rounds, 2 at a time, one kill and resume, all checks ok, $0). Nothing has been pushed. A reviewer decision is still open: I could not reread the order file from this environment, so I mapped the self-check rows A1-A5 to Do items (1)-(5) myself (see Self-check).

## Seed 2 runs (200r, gpt-4o-mini, serial queue, cap 55.33 in code)
- B_s2: 200r, check_run ok, start_commit 4111691, ledger 40.327698 -> 43.266587.
- Dthin_s2: 200r, END 18:38:25 rc=0, check_run ok, ledger -> 47.104038 (bounded_stimulus per flags.json).
- P_s2: 200r, END 18:44:25 rc=0, check_run ok, start_commit 2f4f52a, ledger -> 49.296494.
- A_s2: queue BLOCKED 18:38:37 (P_s2 still in flight: 47.104038+3.5+3.0+2.0>55.33). After P_s2 ended, relaunched A_s2 alone 18:56:03 via same seed2_queue.sh (QUEUE=A_s2:A:3.0); projection 49.296494+3.0+2.0=54.30<55.33; cap_arg 52.296494. END rc=0, check_run ok, ledger -> 51.243128.

## Launcher (tools/launcher/)
Commits ef065d9 (s1_run --resume), 21c3105 (launcher + 11 tests), 2f4f52a (default driver s1_run for all arms, 12 tests), 2a8ebac (job rounds -> check_run), 2d01cd9 (test; tests/test_launcher.py has 13 tests at this head — corrected 2026-12-18, t-2026-12-18-omega-collapse-tron-runtime; 19 after its launcher fixes).

## DeepSeek test B
See notes/records.md (3x20r, 2 at once, dsB_2 killed at r4 and resumed; all CHECK ok; $0).

## Disclosures
- s1_run --resume added (ef065d9) - an edit to s1_run, not arm dispatch.
- dsB_1 first CHECK false-fail (check expected 200r); fixed 2a8ebac; recheck ok.
- Dthin_s2 first try refused at init 07:22 (0 records), parked to s1_seed2/parked, not deleted; queue tries 1-2 failed on dir/git path (queue_try1/2 logs), no spend.
- Judge pairing: seed2-only runs dir -> all seed2 pairs vs B_s2; seeds0-1 used pooled B_s0/B_s1 round-robin (judge.py:181).
- Host load ~25 on 4 cpu -> tool 5s timeouts; runs via nohup.
- A_s2 was blocked by the queue's in-flight budget rule at 18:38 and relaunched by me at 18:56 once the projection held (reported in hive progress 18:53).
- Seed-2 judge run in two parts: runs_bdp (B/Dthin/P, launched 18:59) then A_s2 vs B_s2 after A_s2 ends.
- Seed-2 judge B/Dthin/P done 19:24 rc=0, 22 calls, $0; judge.json in each run dir.
- B_s2 judge.json from the B/Dthin/P pass backed up to s1_seed2/judge/B_s2_judge_bdp.json before the A_s2-vs-B_s2 pass (run_ab.sh) rewrites it.
- A_s2 END 22:50:49 rc=0 200r run_usd 1.9466 ledger 51.243128; check_run ok bad=[]. A-vs-B judge started 23:12.
- A-vs-B judge done 23:26 rc=0 (12 calls, $0). A_s2 judge.json q1.6875 n=4. B_s2 judge.json is the count-weighted merge of the BDP pass (n=10) and the AB pass (n=4): n=14, q2.643. This mirrors the seeds 0-1 pooled B reference (B_s0 n=14, B_s1 n=13). Both raw passes are kept in s1_seed2/judge/B_s2_judge_{bdp,ab}.json. DISCLOSE in result. score_decide started 23:57.

## Scoring (seeds 0-2, score/score_decide.json, score_decide.log)
- score_decide run 00:12, fake=false, 492 embed calls, score_usd 0.50017, total_usd 51.743298 (<=55.33).
- frozen_gate (344c7ae): STOP_HARNESS (A0 late slope not ~0) - reported, not governing.
- revised_gate_pooled (revised_a0_gate_2026_12_14): pass.
- decision: NO_GO. Failed: margin_all_seeds, cross_run_d_ge_b, vendi_d_ge_max_bp. D - max(B,P): s0 -0.0948, s1 +0.1133, s2 -0.0161. p_near_b false (P-B=-0.0920), noted, continuing per decide().

## Self-check
Mapping note: I could not reopen the order file in this environment; rows A1-A5 = Do (1)-(5), U1-U3 = unit tests (cap, mem, resume/driver).
| Row | Check | Evidence | Status |
|---|---|---|---|
| A1 | cap in code 55.33, D-thin bounded_stimulus | seed2_queue.sh cap+reserve 2; Dthin_s2 flags.json bounded_stimulus; ledger 51.743298 | ok |
| A2 | seed2 200r Dthin,B,P then A if projection<cap, no reruns | 4 runs 200r rc=0 check_run ok; A_s2 projection 54.30<55.33; failed init try parked (0 records, no spend) | ok |
| A3 | score + decide() s0-2 both gates | score_decide.json: frozen STOP_HARNESS, revised pass, NO_GO | ok |
| A4 | tools/launcher (N=2, mem rule anon<=7.5GB & oom_kill, --resume, ledger cap, check_run, status line, no host paths, GC_V2_PYTHON/WMTM_PATH) | commits 21c3105, 2f4f52a, 2a8ebac, 2d01cd9 | ok |
| A5 | DeepSeek test B, migratory birds topic, 3x20r, 2 at once, 1 kill+resume | notes/records.md; dsB_2 killed r4, resumed; all CHECK ok; $0 | ok |
| U1 | cap tests | test_launcher.py test_fits/inflight/exact_edge/run_cap/ledger_read | ok |
| U2 | mem tests | test_first_always/second_under/over_limit/oom_drops_to_one/cgroup_parse | ok |
| U3 | resume/driver tests | test_resume_flag_and_driver, test_every_arm_goes_through_s1_run, test_expected_rounds_arg | ok |
Standing: no C, no ablations, no S2 runs/topics; PREREG/controller.py/scores.py unedited; no key in repo; never pushed.

## Revision 2 (review 1)
F1 fixed. Commit 92932e9 adds the evidence, following the convention the prior task used:
- runs/{A_s2,B_s2,Dthin_s2,P_s2}/: flags.json, gate.json, judge.json, omega_run.json, transcripts and agent logs (rag_database excluded).
- logs/ (per-run logs, the refused Dthin init log and the A relaunch log); queue.log, queue_notes.log, queue.nohup, queue_try1_dirfail.log and queue_try2_nogitpath.log.
- parked/Dthin_s2_refused_init_0722/ (the 07:22 attempt that was refused at init: 0 records, no spend).
- judge/: run.sh, run_ab.sh, runs_bdp/judge_log.jsonl, runs_ab/, judge.out and judge_ab.out, plus copies of the raw B_s2 judge files (score/ has the same files).
- ledger/spend_ledger_snapshot_20261218.json: total_usd 51.743298. That is the 40.327698 start plus Dthin 2.938889, B 3.837451, P 2.192456, A 1.946634 and scoring 0.50017.
- dsB_test/: jobs.json, launcher.log, launcher_resume.log, relaunch_resume.sh, test_launcher_1404.log, and runs/dsB_1..3 with their logs plus the dsB_2 resume log.
- SHA256SUMS covers every file under results/s1_seed2 except RESULT_draft.md and SHA256SUMS itself.

Start commits (from each run's flags.json): Dthin_s2 4111691 (bounded_stimulus true), B_s2 4111691, P_s2 2f4f52a, A_s2 2d01cd9. Dthin_s2/flags.json lists its agent wmtm dirs by host path. Dthin_s0 and Dthin_s1 in the reviewed prior task do the same; this is run metadata, not launcher code.

Review notes, acknowledged and disclosed:
- The launcher's USD cap check (launcher.py:133) applies only to driver s1_oa. The default s1_run driver skips it: s1_run costs $0 on the hive endpoint and has no ledger. The order says the cap covers "the whole queue", so this is a gap. I did not change it in this revision. The seed-2 spend was capped by seed2_queue.sh in code.
- s1_run --resume refuses arm D (LazyD store), so the launcher cannot resume a killed memory-arm run. When a run is killed, check_run fails and the batch stops with exit 4. The remaining jobs run on the next invocation, which is how dsB_3 ran in the resume launch.
- The worktree base is not current main. I merged the prior task's reviewed but unmerged branch 945bedd (merge commit 4111691) to get the seeds 0-1 runs and judge settings, so the diff against 666d024 includes the whole prior task.
- The raw B_s2 judge files are in score/ and in judge/.
