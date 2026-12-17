# D2 controller (drive-led arm): report

## Summary

The task was to build the D2 arm's move controller. In it, GoalChainer v2 picks which kind of move each agent makes next, and Python supplies the need sensors and picks the targets. The controller is built and wired into the harness as `--arm D2`. The real v2 engine makes every decision, running as one long-lived `gc_runner.GCRunner` per agent stream.

I ran a 200-round, 3-agent mock-LLM test twice with seed 7 on the v2 engine. The two runs made the same 600 decisions and produced the same transcript. There were 2398 v2 calls per run with 0 failures. The outcomes were: proposed 73.3%, escalated 26.5%, held 0%, blocked 0.2%. Exploration produced 9.8% of the moves. The D-thin arm's output is byte-identical to main, and a test checks that. Open items:
- **Sensors: built against the interface, not the real file.** As cos's answer 2 asked, Do 3 was built and tested against the `NeedSensors` push interface taken from sensor-replay head c7686e4 (`observe_turn(speaker, vec, open_vecs, atom_vecs)`, `.levels[speaker]`). It was not built against the real `sensors.py`, which is still under review on that branch. The test stand-in lives only in `tests/_needsensors_standin.py`. This branch adds no `omega_collapse/memgoal/sensors.py`. When that module exists, it is imported automatically. Connecting to the real file after sensor-replay merges is a follow-up that cos will file.
- **The runners grow.** Each went from about 155 MB at round 10 to about 378 MB at round 200.
- **Placeholders.** andy still needs to set the band, drive, prior and cooldown values.
- **Escalate becomes a move.** On an escalate, the agent still moves, using a seeded tie-break among the contested kinds. This is logged, not silent (see U2). If the order meant that escalate should produce no move at all, that needs a decision.

## Self-check

Code: branch hive/t-2026-12-16-omega-collapse-d2-controller, base c48162f, head = the commit carrying this report. All numbers come from the final runs `run200a` and `run200b` (code a2ba7d5, seed 7, v2_native), whose files are in evidence/d2-controller/.

| Item | Status | Evidence |
|---|---|---|
| A1: a 200-round, 3-agent D2 mock run completes twice with the same seed and the same dispositions | done | Both runs: 600 turns, 600 logged decisions, rc 0. Decision digest 27ff8f4c…adac in both. `cmp run200a_decisions.jsonl run200b_decisions.jsonl` reports them identical. Transcript sha256 equal (analysis_200x3_seed7.txt: `same_digest: true`, `same_transcript: true`). |
| A2: the v2 native core decides through gc_runner, with log lines shown; not the reference core | done | progress.log: `core v2_native`, then `gc_runner.GCRunner started stream=ada pid=… protocol=gc-runner-v1 goalchainer=0.1.0 pymetta=0.9.4+goalchainer.native.2 …` for ada, bo and cy. Each decision row has `core`, and all 600 rows read `v2_native`. 2398 v2 calls (800/800/798 per stream). |
| A3: the per-run log has shares (proposed, explored, held, escalated), per-kind samples, latency and peak RSS, and reports the failure share | done | flags.json: `d2_dispositions` proposed .733, escalated .265, held 0, blocked .0017, explored .098. `d2_share` v2 .662, tie .238, explore .098, blocked .0017. `d2_status.*.samples` per kind × need. `d2_decide_s` median 0.72 s, p95 1.04 s, mean 0.79 s, max 10.5 s (n 600). `v2_call_s` per stream median 0.09 s, p95 0.58–0.60 s. `d2_runner_peak_rss_mb` 378.1–378.6. `d2_sensor_observations` 600 of 600 turns. Failure share = failed turns / turns: `d2_failed_turns` 0, `d2_failure_share` 0.0 (disposition `failed` 0 of 600); `d2_v2_failures` 0 of 2398 calls. |
| A4: D-thin output byte-identical to main (a test shows it); frozen files unchanged | done | `tests/test_dthin_unchanged.py::test_dthin_output_byte_identical_to_main` passes on the branch and on main c48162f. `git diff c48162f -- omega_harness/gc_runner.py omega_harness/dthin.py omega_collapse/memgoal/{moves,dthin,controller,scores}.py s2_eval.py sensors.py` is empty. |
| A5: everything committed; the result gives code and base refs | done | Tree clean. Range c48162f..HEAD: 2886cd3, ddd7d10, bbca76b, 643c029, 9ff3dc3, 071beeb, 1766c8d, a2ba7d5 and the report commit. Local only, because hive repos are commit-only. |
| U1: not useless by passing only through the reference core or a stateless core | holds | Every decision row has `core: v2_native`. One warm runner per stream keeps state across the run: per-kind outcome samples accumulate (for example ada develop_neglected 97), and runner RSS grows. The reference core is used only in unit tests. |
| U2: not useless by silently turning hold or escalate into a move | holds, see note | hold and blocked give no move: `kind` is None and the transcript `move` is None, asserted in `test_every_turn_has_a_logged_decision` and `test_hold_when_all_in_band`. The run had 0 holds and 1 blocked turn (cy, round 1, no move). An escalate is logged as `disposition: escalate`, with `chosen_by: tie` (143) or `explore` (16), and is never counted as proposed. It does still produce a move, as the summary says. |
| Do 3: sensors through the sensors.py interface (push), swappable with no code change | done (against c7686e4 interface) | `DriveD2.after_utterance` scores the turn and then calls `_observe`. That embeds the turn's new agenda atoms (`atom_vecs`, or None when the turn has none) and the open proposals and questions (`open_vecs`), then calls `sensors.observe_turn(speaker, vec, ...)` once per turn, in order. `choose_move` reads `sensors.levels[agent]` (np.array(4), order novelty, coherence, uptake, closure), which is the state that becomes that turn's `level_before`. Injection point: `LazyD2(..., sensors=, topic=)` and `DriveD2(..., sensors=, topic=)` take an object with `observe_turn` or a factory `topic_vec -> sensors`. `s1_run --arm D2` passes the topic. Default: `NeedSensors(topic_vec)` from `.sensors` when that module exists, else `StubSensors` (same push interface). Tests in `tests/test_drive_controller.py` use the stand-in: observed once per turn and in order (as an object and as a factory); move levels equal the next `level_before`; levels drift; atom and open vectors are passed; LazyD2 has the injection point; s1_run passes the topic; no sensors.py is added; bad level shapes give a counted failed turn. Each observation is logged (`event: observe`) and counted in `d2_sensor_observations`. |
| Do-4: an engine failure gives a counted no-move turn | done | `DriveD2.choose_move` catches a v2 call error; the turn is logged with disposition `failed`, kind None, transcript move None. `d2_failure_share` = failed turns / turns. `tests/test_drive_controller.py::test_engine_failure_gives_counted_no_move_turn` injects runner failures and asserts this. Final runs: 0 failed turns of 600. |
| Tests | done | Focused (test_drive.py, test_drive_controller.py, test_dthin_unchanged.py): 42 passed. Full suite on the branch (a2ba7d5): 178 passed / 35 failed / 1 skipped. On base c48162f: 160 / 35 / 1. The sets of failing tests are identical, and all fail with `No module named 'azure'` (vendored llm_clients). The 18 extra passes are the 17 test cases in test_drive_controller.py and test_dthin_unchanged. |
| No note or chat text in the repository; no transcript text | done | Evidence holds decisions, flags, progress logs and the analysis. `"text"` occurs 0 times in it. |
| Checksums | done | evidence/d2-controller/SHA256SUMS covers every evidence file, and `sha256sum -c` passes. |
| Credits | done | GoalChainer v2 (pymetta 0.9.4+goalchainer.native.2), installed separately and called only through gc_runner. WMTM pinned at 007ca489991dc2ef4f18c72dd803383178a177cb. The mock LLM, mock extractor and HashEmbedder come from this repo. No external data. |

## What was built (branch hive/t-2026-12-16-omega-collapse-d2-controller, base c48162f)

- `omega_harness/drive.py`: `V2NativeCore` now runs on `gc_runner.GCRunner`, with one warm runner per agent stream (commit 2886cd3). Call timings are given below, from the final runs only.
- `omega_collapse/memgoal/drive_controller.py` (ddd7d10) contains:
  - `DriveD2`, a MoveHook.
    - `after_utterance` runs extraction and scoring.
    - `choose_move` does sensors, then Drive.decide, then TargetChooser, then Drive.attempt.
    - `check` always returns None, because D2 doesn't redo.
  - The sensor wiring (a2ba7d5, rework 3): `make_sensors`, the `_observe` step in `after_utterance`, and `levels(agent)` read from `sensors.levels`. `StubSensors` is now the fallback with the same push interface. It gives deficits in [0,1] for novelty, coherence, uptake and closure, computed from the Scorer and the agenda.
  - `LazyD2`, the harness adapter for s2 and s3.
  - `mock_run`, the 3-agent mock driver.
  - `decision_digest`, a sha256 over each decision's fields, with timings left out.
- D2 arm registration is in `config.arm_config` and in `s1_run --arm D2`, with the label "D2 (GoalChainer v2)".
- `tests/test_dthin_unchanged.py` (643c029) runs D-thin on fixed input and compares the output files' sha256 with values pinned from main c48162f.
- `V2NativeCore` writes one log line per runner start (stream, pid, protocol, goalchainer and pymetta versions, start time) to progress.log, and `run_flags` reports disposition shares, v2 call count, failure share, decide() latency and peak RSS per runner (643c029).
- Engine failure (071beeb): if a v2 call raises, `choose_move` catches it and the turn becomes a logged no-move turn with disposition `failed` (kind None, transcript move None). `d2_failed_turns` counts them and `d2_failure_share` = failed turns / turns. `d2_decide_s` and `v2_call_s` report median and p95 besides mean and max.
- `tests/test_drive_controller.py` has 17 test cases (16 functions; one runs twice, for an object and a factory):
  - same seed gives the same decisions and text
  - one logged decision per turn, consistent with the transcript
  - the reported shares add up to 1
  - D2 never redoes
  - explore rate 0 never explores
  - the D2 arm is registered
  - an injected engine failure gives a counted no-move turn with disposition `failed`, and the failure share is failed turns / turns
  - latency fields have median and p95
  - (rework 3, using the test-only NeedSensors stand-in) the sensors are observed once per turn and in order, both as an object and as a factory
  - a move's levels equal the next observe_turn's level_before for that agent
  - levels change between an agent's turns
  - atom and open-agenda vectors reach the sensors
  - LazyD2 has the sensors= and topic= injection point
  - s1_run passes the topic to LazyD2
  - this branch adds no memgoal/sensors.py
  - sensor levels with the wrong shape give a counted failed turn

## Tests

Full suite: `python3 -m pytest -q -p no:cacheprovider tests`, with `WMTM_PATH` set to the pinned WMTM checkout.
- This branch (a2ba7d5): 178 passed, 35 failed, 1 skipped.
- Base c48162f, same command: 160 passed, 35 failed, 1 skipped.
- The sorted FAILED lines of the two runs are identical. All 35 fail with `No module named 'azure'`.

## Code and data used by the runs

- Code: commit a2ba7d5 (sensors: the default fallback `StubSensors` through the push interface, `d2_sensors: stub`, because no `memgoal/sensors.py` exists on this branch).
- WMTM: pinned checkout 007ca489991dc2ef4f18c72dd803383178a177cb.
- Command: `python3 -m omega_collapse.memgoal.drive_controller --rounds 200 --seed 7 --out <dir> --core v2_native`, run twice in parallel. Mock agent LLM, mock extractor, HashEmbedder.

## 200 rounds × 3 agents, mock LLM, v2_native, seed 7, two runs in parallel

| | run a | run b |
|---|---|---|
| turns / logged decisions | 600 / 600 | 600 / 600 |
| decision digest | 27ff8f4c…adac | 27ff8f4c…adac |
| transcript sha | identical | identical |
| moves | connect_clusters 188, develop_neglected 243, far_recall 27, objection 51, predict 90 | same |
| proposed / escalated / held / blocked | .733 / .265 / 0 / .0017 | same |
| chosen by v2 / tie / explore | .662 / .238 / .098 | same |
| v2 calls / failures | 2398 / 0 | 2398 / 0 |
| failed turns / failure share | 0 / 0.0 | 0 / 0.0 |
| elapsed | 532.2 s | 528.5 s |
| sensor observations | 600 | 600 |
| decide() median / p95 / max | 0.72 / 1.04 / 10.5 s | 0.72 / 1.02 / 9.9 s |
| v2 call median / p95 (per stream) | 0.09 / 0.58–0.60 s | 0.09 / 0.58–0.60 s |
| RSS per runner, round 10 → 200 | 154–155 → 378–379 MB | 154–155 → 378 MB |

- Seconds per round: about 1.9 (rounds 10 to 20) and 3.8 (rounds 190 to 200). The full test suite ran briefly (53 s) on the same machine near the start. The decision digest and the transcript are identical to the earlier 071beeb and 643c029 runs: with the stub fallback, the push wiring does not change any decision.
- revive_stale was never chosen.
- Per agent, the move kinds are lopsided: ada mostly develop_neglected, bo connect_clusters, cy develop_neglected. This comes from v2 learning each stream separately with stub sensors, so these shares should not be read as meaningful until the real sensors are in.

## Open

1. Once sensor-replay merges, check the wiring against the real `sensors.py`. It is built for the c7686e4 interface; if that interface changes, `_observe` will need adjusting. cos is filing this as a follow-up task.
2. Watch memory and latency growth in longer runs. A per-stream history cap may be needed.
3. andy needs to set the band, drive, prior and cooldown placeholders.
4. Escalate currently leads to a tie-break move, and it is logged as escalate. If an escalate should produce no move at all, that is a one-line change in `DriveD2.choose_move`.
