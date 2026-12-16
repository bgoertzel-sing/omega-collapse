# D2 controller (drive-led arm): report

## Summary

The task was to build the D2 arm's move controller. In it, GoalChainer v2 picks which kind of move each agent makes next, and Python supplies the need sensors and picks the targets. The controller is built and wired into the harness as `--arm D2`. The real v2 engine makes every decision, running as one long-lived `gc_runner.GCRunner` per agent stream.

I ran a 200-round, 3-agent mock-LLM test twice with seed 7 on the v2 engine. The two runs made the same 600 decisions and produced the same transcript. There were 2398 v2 calls per run with 0 failures. The outcomes were: proposed 73.3%, escalated 26.5%, held 0%, blocked 0.2%. Exploration produced 9.8% of the moves. The D-thin arm's output is byte-identical to main, and a test checks that. Open items:
- **The sensors are a stub.** `sensors.py` is not on any branch yet, so `StubSensors` stands in for it.
- **The runners grow.** Each went from about 115–130 MB at round 10 to about 355 MB at round 200.
- **Placeholders.** andy still needs to set the band, drive, prior and cooldown values.
- **Escalate becomes a move.** On an escalate, the agent still moves, using a seeded tie-break among the contested kinds. This is logged, not silent (see U2). If the order meant that escalate should produce no move at all, that needs a decision.

## Self-check

Code: branch hive/t-2026-12-16-omega-collapse-d2-controller, base c48162f, head = the commit carrying this report. All numbers come from the final runs `run200a` and `run200b` (code 643c029, seed 7, v2_native), whose files are in evidence/d2-controller/.

| Item | Status | Evidence |
|---|---|---|
| A1: a 200-round, 3-agent D2 mock run completes twice with the same seed and the same dispositions | done | Both runs: 600 turns, 600 logged decisions, rc 0. Decision digest 27ff8f4c…adac in both. `cmp run200a_decisions.jsonl run200b_decisions.jsonl` reports them identical. Transcript sha256 equal (analysis_200x3_seed7.txt: `same_digest: true`, `same_transcript: true`). |
| A2: the v2 native core decides through gc_runner, with log lines shown; not the reference core | done | progress.log: `core v2_native`, then `gc_runner.GCRunner started stream=ada pid=… protocol=gc-runner-v1 goalchainer=0.1.0 pymetta=0.9.4+goalchainer.native.2 …` for ada, bo and cy. Each decision row has `core`, and all 600 rows read `v2_native`. 2398 v2 calls (800/800/798 per stream). |
| A3: the per-run log has shares (proposed, explored, held, escalated), per-kind samples, latency and peak RSS, and reports the failure share | done | flags.json: `d2_dispositions` proposed .733, escalated .265, held 0, blocked .0017, explored .098. `d2_share` v2 .662, tie .238, explore .098, blocked .0017. `d2_status.*.samples` per kind × need. `d2_decide_s` mean 0.81 s, max 12.8 s. v2 call mean 0.20 s. `d2_runner_peak_rss_mb` 354–357. `d2_v2_failures` 0, `d2_v2_failure_share` 0.0. |
| A4: D-thin output byte-identical to main (a test shows it); frozen files unchanged | done | `tests/test_dthin_unchanged.py::test_dthin_output_byte_identical_to_main` passes on the branch and on main c48162f. `git diff c48162f -- omega_harness/gc_runner.py omega_harness/dthin.py omega_collapse/memgoal/{moves,dthin,controller,scores}.py s2_eval.py sensors.py` is empty. |
| A5: everything committed; the result gives code and base refs | done | Tree clean. Range c48162f..HEAD: 2886cd3, ddd7d10, bbca76b, 643c029 and the report commit. Local only, because hive repos are commit-only. |
| U1: not useless by passing only through the reference core or a stateless core | holds | Every decision row has `core: v2_native`. One warm runner per stream keeps state across the run: per-kind outcome samples accumulate (for example ada develop_neglected 97), and runner RSS grows. The reference core is used only in unit tests. |
| U2: not useless by silently turning hold or escalate into a move | holds, see note | hold and blocked give no move: `kind` is None and the transcript `move` is None, asserted in `test_every_turn_has_a_logged_decision` and `test_hold_when_all_in_band`. The run had 0 holds and 1 blocked turn (cy, round 1, no move). An escalate is logged as `disposition: escalate`, with `chosen_by: tie` (143) or `explore` (16), and is never counted as proposed. It does still produce a move, as the summary says. |
| Tests | done | tests/test_drive.py 31/31. Full suite on the branch: 167 passed / 35 failed / 1 skipped. On base c48162f: 160 / 35 / 1. The sets of failing tests are identical, and all fail with `No module named 'azure'` (vendored llm_clients). The 7 extra passes are the 6 tests in test_drive_controller.py and test_dthin_unchanged. |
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
  - `StubSensors`, which gives deficits in [0,1] for novelty, coherence, uptake and closure, computed from the Scorer and the agenda.
  - `LazyD2`, the harness adapter for s2 and s3.
  - `mock_run`, the 3-agent mock driver.
  - `decision_digest`, a sha256 over each decision's fields, with timings left out.
- D2 arm registration is in `config.arm_config` and in `s1_run --arm D2`, with the label "D2 (GoalChainer v2)".
- `tests/test_dthin_unchanged.py` (643c029) runs D-thin on fixed input and compares the output files' sha256 with values pinned from main c48162f.
- `V2NativeCore` writes one log line per runner start (stream, pid, protocol, goalchainer and pymetta versions, start time) to progress.log, and `run_flags` reports disposition shares, v2 call count, failure share, decide() latency and peak RSS per runner (643c029).
- `tests/test_drive_controller.py` has 6 tests:
  - same seed gives the same decisions and text
  - one logged decision per turn, consistent with the transcript
  - the reported shares add up to 1
  - D2 never redoes
  - explore rate 0 never explores
  - the D2 arm is registered

## Tests

Full suite: `python3 -m pytest -q -p no:cacheprovider tests`, with `WMTM_PATH` set to the pinned WMTM checkout.
- This branch: 167 passed, 35 failed, 1 skipped.
- Base c48162f, same command: 160 passed, 35 failed, 1 skipped.
- The sorted FAILED lines of the two runs are identical. All 35 fail with `No module named 'azure'`.

## Code and data used by the runs

- Code: commit 643c029.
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
| elapsed | 541.9 s | 538.1 s |
| decide() mean / max | 0.81 s / 12.8 s | 0.80 s / 12.1 s |
| v2 call mean | 0.20 s | 0.20 s |
| RSS per runner, round 10 → 200 | 114–130 → 354–357 MB | about the same, peak 354–357 MB |

- Seconds per round rose from about 2.0 (rounds 10 to 20) to about 2.8 (rounds 190 to 200).
- revive_stale was never chosen.
- Per agent, the move kinds are lopsided: ada mostly develop_neglected, bo connect_clusters, cy develop_neglected. This comes from v2 learning each stream separately with stub sensors, so these shares should not be read as meaningful until the real sensors are in.

## Open

1. Replace `StubSensors` with `sensors.py` when it lands. The interface it needs is `levels(agent) -> {novelty, coherence, uptake, closure}`.
2. Watch memory and latency growth in longer runs. A per-stream history cap may be needed.
3. andy needs to set the band, drive, prior and cooldown placeholders.
4. Escalate currently leads to a tie-break move, and it is logged as escalate. If an escalate should produce no move at all, that is a one-line change in `DriveD2.choose_move`.
