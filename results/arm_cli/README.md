# Every S2 arm through one CLI (t-2026-12-17-omega-collapse-arm-cli)

Code: branch hive/t-2026-12-17-omega-collapse-arm-cli, code commit 86a8319 on base origin/main 8fcdfe2 (includes
PR 23, sensor wiring). $0, no LLM, no network: every run here is an offline mock (`omega_harness.s1_run --mock`).
Sensor arms use NeedSensors with the calibrated params of results/sensor_calib/thresholds.json (sha256
e0d09d8f13bcaa8f4e3db2fe4b96953e28ada9a945ce650723bd504b73749aa5) on hash embeddings.

## Reproduce the R mock (any host)

    PYTHONPATH=. python -m omega_harness.s1_run --mock v2_native --arm R --seed 7 --rounds 200 \
        --topic "How do migratory birds find their way?" --out <dir>/run
    PYTHONPATH=. python tests/s1_mock.py digest <dir>/run

Expected (results/arm_cli/r_mock_200_seed7/run, PYTHONHASHSEED=0; the same run under PYTHONHASHSEED=1 gave the same):

| | sha256 |
|---|---|
| transcript.jsonl | d8551f4da0807a1cae05ee7cf2a677d4a36f9d39ab9dd221f99bd03c614f8f45 |
| controller_log.jsonl | 0c5dc0004f1d6e2874878b8b4977de8224a9e3ec433d1fb4a66c624b078dcc40 |
| digest (tests/s1_mock.run_digest) | 3b888ffc4ac66ce2e32b70e4ecf2bbdf39f2b6fcddae770119f206ef1fbc9815 |
| first 20 rounds (`digest <run> 20`) | 746d1f0f5fe2a10a7602e74bb86bc2fde71461c20fc45554086dfb80a85d1f3b |

v2_native needs the GoalChainer v2 runtime (GC_V2_PYTHON); WMTM is not used by the default mock memory.
The run digest is sha256 over "<file> <sha256>" lines of transcript.jsonl and the controller log, sorted by name.

Regenerated in dev-round-3 (t-2026-12-18-omega-collapse-dev-round-3) at fb77bdd on vm3 with the GoalChainer v2 runtime (goalchainer-v2-pymetta-native.2), same command, PYTHONHASHSEED=0. Previous digest 49550fa1..., first 20 rounds c47102fd...; the first-20 digest test failed against the old run on the v2 runtime. The vendored chroma db (rag_database/) and v2 stores (armr/) were not copied into this folder.


## Files

| Path | What |
|---|---|
| r_mock_200_seed7/run/ , r_mock_200_seed7.out | Arm R mock, 200 rounds, seed 7, v2_native core, through the CLI (command above, PYTHONHASHSEED=0). Mock memory: dthin_golden.RecencyMemory (`--mock-memory recency`, the default). The vendored chroma db (rag_database/) and the v2 sqlite stores (armr/v2) were deleted afterwards. omega_run.json and flags.json hold no absolute path (`absolute_paths_outside_run`: []). |
| d2_mock_200_seed7/ , d2_mock_200_seed7.out | D2 mock, 200 rounds, seed 7, v2_native: `PYTHONPATH=. python -m tools.health.mock_d2 run --rounds 200 --seed 7 --out results/arm_cli/d2_mock_200_seed7` (unchanged code path; v2 stores deleted by the tool) |
| d2_decisions_compare.out | `python -m tools.health.mock_d2 compare results/sensor_wiring/d2_mock_200_seed7/decisions.jsonl results/arm_cli/d2_mock_200_seed7/decisions.jsonl`: identical (600 lines, sha256 9a5b4acf15905eb327734ca1c4981baa95bbf36540a314cb0c7ffe7f4c2c6cc6; transcript sha256 05678b98... also equal) |
| wmtm_mock_r20/ | Two 20-round R mock runs with the real WMTM memory (`--mock-memory wmtm`, v2_native), PYTHONHASHSEED 0 and 1, on 86a8319. These two gave the same digest (b8003999cd13f90da3ac73bc4f27c4ebe7986ad73fb928706ad00e3cc531b921), and six more such runs (3 concurrent pairs, not kept) gave it too. |
| wmtm_mock_r20_divergent/ | A pair of the same 20-round WMTM-memory R mock runs (PYTHONHASHSEED 0 and 1) that diverged at round 20. The cause is a FarRecall move that picked a different above-median-utility memory item (first_difference.txt). Made by a pytest run on the working tree just before 86a8319, when WMTM was the only mock memory; that code path is the one `--mock-memory wmtm` runs at 86a8319. Transcripts and controller logs only. |
| wmtm_mock_r200.txt | Digests of two 200-round WMTM-memory R mock runs on 86a8319 (PYTHONHASHSEED 0 and 1, run concurrently; runs not kept): both c177c042f9dbc7ad8762f761c84ee813206ad0781c53889e5cf180cf04eaf28d |
| tests_full_suite.out | full test suite on the final commit |
| SHA256SUMS | checksums of the files above (`sha256sum -c SHA256SUMS` from this folder) |

## Why the R mock was not reproducible, and what changed

1. The cue agent's filler hashed (sha256) the whole agent prompt. With WMTM memory the prompt carries WMTM's recall
   lines with wall-clock note ids and ages (`[recalled from=ep-note-20261217T093157Z age=0m ...]`). Two runs, even
   with the same PYTHONHASHSEED, then differ from round 1, turn 3. The fix is `CueChat(key="stable")`, used by s1_run
   --mock: it hashes the agent-call index, the speaker line and the user turn. The default `key="prompt"` is
   unchanged, so the D-thin golden is unchanged.
2. WMTM item utilities decay in real seconds, and R's FarRecall draws among the above-median-utility items
   (drive_hook._recall_text). So a WMTM-memory mock can still diverge, as wmtm_mock_r20_divergent shows. Divergence
   is occasional on this host: 5 of the 6 WMTM-memory pairs above matched (four 20-round pairs and one 200-round pair
   on 86a8319), and one 20-round pair did not. A slower or busier host spreads the items' real-time ages more. The
   reproducible mock therefore uses a deterministic memory (RecencyMemory, as tests/dthin_golden.py already does for
   D-thin). The WMTM mock stays available as `--mock-memory wmtm`, which keeps the bounded_stimulus check.
3. omega_run.json stored absolute host paths (the v2 store_dir, the WMTM state dirs). s1_run now rewrites every path
   inside the run folder as a path relative to it. R's v2 stores are now in <run>/armr/v2, as D2's are in
   <run>/d2/v2, instead of a fresh /tmp directory per agent.

## Review 1 (code ee831d3)

Finding 1 of review 1: with WMTM_PATH set (as docs/RUNTIME_VM3.md does on vm3), WMTMMemory.run_flags records it in
wmtm_env_overrides, so the WMTM arms' flags.json (provider_flags) and, for R and D2, omega_run.json held the absolute
host path, and the four WMTM-memory per-arm tests failed. Fix (omega_harness/s1_run.py, scrub_env_overrides): any
`*_env_overrides` dict in the run flags or omega_run.json keeps its names; a value that is an absolute path outside the
run folder is stored as `"<host path, not recorded>"` (the WMTM checkout is identified by `wmtm_commit`), a path
inside the run folder is made relative. Other absolute paths still go to `absolute_paths_outside_run`, which now also
lists an existing host path containing whitespace. The per-arm WMTM-memory tests now always pass WMTM_PATH as an
absolute path to the CLI.

| file | what |
|---|---|
| review1_before_fix_26f4239.out | `tests/test_s1_run_arms.py::test_three_round_mock_run_per_arm` at 26f4239 with WMTM_PATH set to an absolute path: 4 failed (C, R, D2, D with wmtm memory, on `absolute_paths_outside_run == []`), 6 passed: the reviewer's failure reproduced here |
| review1_wmtm_path_set/{R,D2}/run, {R,D2}.out | 3-round R and D2 mock runs (reference core, `--mock-memory wmtm`, seed 7, PYTHONHASHSEED=0) at ee831d3 with WMTM_PATH set to an absolute path: `wmtm_env_overrides` = {"WMTM_PATH": "<host path, not recorded>"}, `absolute_paths_outside_run`: [], and the WMTM_PATH value occurs nowhere in the run files (the .out console line names the out folder, as in the other .out files). Bulky folders (rag_database, agent WMTM state, v2 stores) deleted. |
| tests_full_suite_review1.out | full suite at ee831d3 with WMTM_PATH set to the absolute path of the pinned checkout |
