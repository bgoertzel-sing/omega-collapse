# GoalChainer v2 runtime in the ProtomegaTron container

Task t-2026-12-18-omega-collapse-tron-runtime. Container: 4 CPUs, cgroup memory.max 10737418240 B (10 GiB is set, but the order budgets 8 GiB. All headroom figures below use the order's 8 GiB = 8192 MB as the basis), **no swap**. The container has no `ps`, `free` or `/usr/bin/time`, so memory comes from /proc and the cgroup (`tools/rt_tools/memsample_cg.sh`). /tmp is noexec, so TMPDIR points to a work directory.

## Install (outside the repository)

`RT=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2`. Logs and scripts are in /hive/protomega/runtimes (`rt_step1.log`, `rt_clone.log`, `rt_step2.sh`/`rt_step2.log`, `rt_verify.log`, `rt_a1.sh`/`rt_a1.log`).

| Item | Pin | Result here |
|---|---|---|
| Release / commit | `pymetta-native.2` / `5c6ecda6a646b8045bebb9080c842f03d3a29def` | `git rev-parse HEAD` = 5c6ecda6…, `describe --exact-match` = pymetta-native.2, porcelain 0 lines |
| Submodules | OmegaClaw-Core `1a7624e`, PeTTaChainer `38b1473` | match |
| Asset sha256 | `90ae8da8…b330c` | `sha256sum -c` -> `OK` |
| tar / `native-wheels.py place` / `uv sync --frozen --extra dev` / `check` | — | TAR_RC=0, PLACE_RC=0, SYNC_RC=0, CHECK_RC=0 |
| CPython | 3.12–3.14 | 3.13.18 (uv-managed, `UV_PYTHON_INSTALL_DIR=/hive/protomega/runtimes/uvpython`) |

Container-specific steps:
- The bundled git has no https helper (first clone CLONE_RC=128), so the source was cloned with the work git `/hive/protomega/work/omega-collapse/bin/git` (CLONE_RC=0).
- uv was installed into a venv at `/hive/protomega/runtimes/tools/uvenv`; `TMPDIR`, `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR` all point under /hive/protomega/runtimes because /tmp is noexec.

Companion example (`examples/motivation/cycle.py companion`): COMPANION_RC=0. Dispositions (`goalchainer show`, rt_a1_disp.txt): 01 escalate, 03 propose guide_breath, 07 hold, 08 hold. These match docs/motivation.md. Wall time and RSS were not measured because `/usr/bin/time` is missing.

Use: `GC_V2_PYTHON=$RT/src/.venv/bin/python`, `WMTM_PATH=/hive/protomega/work/omega-collapse/deps/wmtm`, and run pytest with `env -u PYTHONPATH` and `--basetemp` off /tmp. The full suite is `pytest tests tools/gc_spike tools/health`. Run the tool dirs too, because tools/gc_spike/test_gc_spike.py::test_runner_round_trip_and_hold is the only test that skips when the runtime is missing. Here it ran and passed (logs/rt_tools_*.pytest.log).

## 200-round 3-agent mock run (v2 native core)

`tools/rt_tools/mock_stub.py --rounds 200 --seed 7 --core v2_native` (mock LLM, $0, StubSensors, matching how the reference was recorded), run through gc_runner at HEAD 9a5b80e. Script and log: `rt_a2mock.sh` / `rt_a2mock.log`, run dir `rt_runs/mock1`.

- MOCK_RC=0. Wall 1744 s (05:34:18–06:03:22), with the full pytest suite running alongside. Per-runner RSS grew from about 230 MB to 277 MB by round 190.
- `compare.py` against `evidence/d2-controller/run200a_decisions.jsonl`: 600 moves / 600 reference rows, cores `["v2_native"]`, digest `27ff8f4c…adac` = expected, `row_mismatches: 0`, dispositions blocked 1 / propose 440 / escalate 159.
- Repeated at HEAD 08c01f4, as capacity run N=1 (`rt_a3.sh`, `rt_runs/cap/n1/run1`). rc=0, wall 1724 s. Same digest `27ff8f4c…adac`, `row_mismatches: 0`.
- Comparator canary: the reference compared with itself gives a digest match and 0 mismatches. With row 300's disposition changed to hold, it reports a digest mismatch, row_mismatches 1, first_mismatch [300].

## Companion example
README command (L225-227), run with the runtime's `.venv/bin/python`. Output went to `rt_runs/a1_companion`, outside the runtime tree. `native-wheels.py check` reports pymetta 0.9.4+goalchainer.native.2 with wheel sha256 `524ac53c…f08e`. CHECK_RC=0, COMPANION_RC=0. Review dispositions:
- 01-unobserved: escalate (asks for evidence)
- 03-before: propose guide_breath
- 07-after: hold
- 08-repeat: hold

## Launcher (commit 08c01f4)
- **USD cap for every paid job.** The cap is applied based on `is_paid` (the job's `mock` field), not on the driver name, so a paid `s1_run` job that would go over the cap is refused. Mock jobs remain uncapped.
- **Finding check_run.py.** It is looked up in this order: `--check-run`, then `$CHECK_RUN`, then `tools/launcher/check_run.py` in the repository. It is no longer looked up next to the caller's cwd.
- **Tests.** RESULT.md test count corrected. 6 new tests: before the fix 4 failed and 15 passed; after it, 19 passed (`rt_a4fb.log`).

## Capacity (A3, commit 95538be, evidence in `results/runtime_tron/a3/`)
Setup: N concurrent 200-round 3-agent mock runs (v2_native, StubSensors, seed 7). Container cgroup memory.max is 10240 MB and the host has 4 CPUs. Samples come from `tools/rt_tools/memsample_cg.sh`.

| N | wall s per run | peak cgroup anon MB | peak cgroup memory.current MB | min MemAvailable MB | peak sum runner RSS MB | max load1 | OOM kills | digests = ref |
|---|---|---|---|---|---|---|---|---|
| 1 | 1724 | 5688 | 8605 | 6088 | 839 | 10.69 | 0 | 1/1 |
| 2 | 2085 / 2089 | 6595 | 9074 | 5395 | 1682 | 12.64 | 0 | 2/2 |
| 3 | 2724 / 2735 / 2737 | 7816 | 10186 | 4891 | 2523 | 13.95 | 0 | 3/3 |

- Each run costs about 0.9-1.1 GB of cgroup anon and about 0.84 GB of runner RSS.
- The cgroup baseline of about 4.6 GB is other residents, not the runs.
- **D2 count with 25% headroom: 1 concurrent run.** The basis is the order's 8 GiB budget, so the line is peak anon <= 0.75 x 8192 = 6144 MB. N=1 peaks at 5688 MB, which is under the line. N=2 peaks at 6595 MB, which is 451 MB over it.
- memory.current includes page cache. At N=3 it reached 10186 of the 10240 MB that is actually set, so N=3 ran at the reclaim edge even though anon stayed at 7816 MB and no OOM occurred.
- For information only, not the stated number: on the 10 GiB limit that is actually set, the same rule (0.75 x 10240 = 7680 MB) would give 2.
- CPU limits throughput: per-run wall time grows 1.21x at N=2 and 1.58x at N=3.
