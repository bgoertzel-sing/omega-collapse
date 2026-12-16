# D2 controller (drive-led arm): report

## Summary

The task was to build the D2 arm's move controller: GoalChainer v2 picks which kind of move each agent makes next, and Python supplies the need sensors and picks the targets. That is now built and wired into the harness as `--arm D2`. The real v2 engine runs as one long-lived runner per agent stream (`gc_runner.GCRunner`).

I ran a 200-round, 3-agent mock-LLM test twice with the same seed (7) on the real v2 engine. The two runs made exactly the same 600 decisions and produced exactly the same transcript text. The v2 engine chose the move 66% of the time, a seeded tie-break 24%, exploration 10%, and 0.2% of turns were blocked. Open items:
- **The sensors are a stub.** `sensors.py` is not merged on any branch yet, so `StubSensors` stands in for it.
- **The runners grow.** Each one went from about 155 MB at round 10 to about 330 MB at round 200, and rounds slowed from about 3.6 s to about 6.5 s each.
- **Placeholders.** The band, drive, prior and cooldown placeholders still need andy's values.

## Self-check

| Item | Status | Evidence |
|---|---|---|
| Swap drive.py's stub runner for gc_runner.GCRunner, one runner per agent stream, fresh per run | done | 2886cd3; `V2NativeCore.open()` starts a GCRunner per stream, `close()` kills it; tests/test_drive.py 24/24 incl. v2_native sample counts on the real v2 runtime |
| memgoal/drive_controller.py: MoveHook (choose_move / check / after_utterance) on Drive.decide | done | ddd7d10; `DriveD2`, `LazyD2`; tests/test_drive_controller.py |
| Sensors (four needs per agent before every review) | done as a disclosed stub | `sensors.py` is on no branch; `StubSensors.levels(agent)` stands in, flags.json `d2_sensors: "stub"`; swap via `sensors=` |
| Register the D2 arm | done | `config.arm_config("D2")`, `s1_run --arm D2`; `test_d2_arm_registered` |
| Tests | done | 6 new tests in tests/test_drive_controller.py, all pass |
| 200 rounds × 3 agents, mock LLM, twice with the same seed | done | evidence/d2-controller/: decision digests equal (27ff8f4c…adac), `cmp` of the two decision files identical, transcript sha256 equal |
| Frozen files untouched (gc_runner.py, sensors.py, moves.py, dthin.py, s2_eval.py, controller.py, scores.py) | done | `git diff c48162f` over them is empty; changed files: drive.py, drive_controller.py, config.py, s1_run.py, tests/test_drive.py, tests/test_drive_controller.py, docs, evidence |
| Full test suite | done | branch 166 passed / 35 failed / 1 skipped; base c48162f 160 / 35 / 1; identical failure set, all `No module named 'azure'` (vendored llm_clients), none caused by this branch |
| Numbers from the final runs only | done | every number above comes from run200a/run200b (seed 7, code ddd7d10) |
| No note or chat text in the repository; no transcript text | done | evidence holds decisions, flags, progress logs, analysis only; `"text"` occurs 0 times in them; the earlier transcript-bearing evidence directory was removed by amending the unpushed commit |
| Code and data used are credited | done | GoalChainer v2 (pymetta-native.2) runtime, installed separately, called only via its public request API through gc_runner; WMTM pinned 007ca489991dc2ef4f18c72dd803383178a177cb; mock LLM, mock extractor and HashEmbedder from this repo; no external data |
| Checksums | done | evidence/d2-controller/SHA256SUMS covers every evidence file |
| Committed, tree clean, not pushed | done | range c48162f..HEAD on hive/t-2026-12-16-omega-collapse-d2-controller; hive repos are commit-only and never pushed |

## What was built (branch hive/t-2026-12-16-omega-collapse-d2-controller, base c48162f)

- `omega_harness/drive.py`: `V2NativeCore` now runs on `gc_runner.GCRunner`, with one warm runner per agent stream (commit 2886cd3). Call timings are given below, from the final runs only.
- `omega_collapse/memgoal/drive_controller.py` (ddd7d10) contains:
  - `DriveD2`, a MoveHook.
    - `after_utterance` runs extraction and scoring.
    - `choose_move` does sensors, then Drive.decide, then TargetChooser, then Drive.attempt.
    - `check` always returns None, because D2 doesn't redo.
  - `StubSensors`, which gives deficits in [0,1] for novelty, coherence, uptake and closure, computed from the Scorer and the agenda.
  - `LazyD2`, the harness adapter for s2 and s3.
  - `mock_run`, the 3-agent mock driver.
  - `decision_digest`, a sha256 over each decision's fields, with timings left out.
- D2 arm registration is in `config.arm_config` and in `s1_run --arm D2`, with the label "D2 (GoalChainer v2)".
- `tests/test_drive_controller.py` has 6 tests:
  - same seed gives the same decisions and text
  - one logged decision per turn, consistent with the transcript
  - the reported shares add up to 1
  - D2 never redoes
  - explore rate 0 never explores
  - the D2 arm is registered

## Tests

Full suite, `python3 -m pytest -q tests` with `WMTM_PATH` at the pinned WMTM checkout (commit 007ca489991dc2ef4f18c72dd803383178a177cb):
- This branch: 166 passed, 35 failed, 1 skipped.
- Base c48162f, the same command: 160 passed, 35 failed, 1 skipped.
- The two sets of failing tests are identical (diff of sorted FAILED lines is empty). All 35 fail with `No module named 'azure'` (the vendored llm_clients). The 6 extra passes are the new `test_drive_controller.py`.

## Code and data used by the runs

- Code: commit ddd7d10 (same tree as the pre-rewrite fabab84 that ran; only the author was reset; `drive_controller.py` last modified 14:54, runs started 14:55; later edits to `config.py`/`s1_run.py` are not on the mock path).
- WMTM: pinned checkout 007ca489991dc2ef4f18c72dd803383178a177cb via `WMTM_PATH`.
- Command: `python3 -m omega_collapse.memgoal.drive_controller --rounds 200 --seed 7 --out <dir> --core v2_native`. Mock agent LLM, mock extractor and HashEmbedder are in the repo; no external data.

## 200 rounds × 3 agents, mock LLM, v2_native, seed 7, two runs in parallel

| | run a | run b |
|---|---|---|
| turns | 600 | 600 |
| decision digest | 27ff8f4c…adac | 27ff8f4c…adac |
| transcript sha | identical | identical |
| moves | ConnectClusters 188, DevelopNeglected 243, FarRecall 27, Objection 51, Predict 90 | same |
| share v2 / tie / explore / hold / blocked | .662 / .238 / .098 / 0 / .002 | same |
| elapsed | 1112 s | 1114 s |
| decide() mean / max | 1.65 s / 15.4 s | 1.65 s / 15.5 s |
| v2 call mean (last 50) | about 0.41 s (0.47 to 0.50 s) | about 0.41 s (0.44 to 0.48 s) |
| RSS per runner, round 10 → 200 | 155 → 330 MB | 154 → 328 MB |

- The `cmp` of the two decision files reports them identical.
- Seconds per round rose from about 3.6 (rounds 10 to 20) to about 6.5 (rounds 190 to 200). The load average was about 13 throughout, because the two runs shared the host.
- Each agent recorded about 800 v2 calls. Every recorded attempt has an outcome sample for all four needs.
- revive_stale was never chosen in either run.
- Per agent, the move kinds are lopsided: ada mostly develop_neglected, bo connect_clusters, cy develop_neglected. This comes from v2 learning on each stream separately with stub sensors. Real sensors should be checked before anyone reads meaning into these shares.

Evidence is in `evidence/d2-controller/`: the decisions only (no transcript text), plus flags, progress logs and the analysis output.

## Open

1. Replace `StubSensors` with `sensors.py` when that lands. The interface it needs is `levels(agent) -> {novelty, coherence, uptake, closure}`.
2. The memory and latency growth should be watched in longer runs. A per-stream history cap may be needed.
3. andy needs to set the band, drive, prior and cooldown placeholders.
