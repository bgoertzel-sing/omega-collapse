# GoalChainer v2 runtime on vm3

Task t-2026-12-17-omega-collapse-vm3-runtime. Machine: vm3, 4 CPUs, 15.6 GB RAM, **no swap**.

## Install (outside the repository)

`RT=/home/omegarunner/runtimes/goalchainer-v2-pymetta-native.2`, following the GOALS_V2 runtime section exactly:

| Item | Pin | vm3 result |
|---|---|---|
| Release / commit | `pymetta-native.2` / `5c6ecda6a646b8045bebb9080c842f03d3a29def` | clone HEAD = 5c6ecda |
| Submodules | OmegaClaw-Core `1a7624e`, PeTTaChainer `38b1473` | match |
| Asset sha256 | `90ae8da8…b330c` | `sha256sum -c` OK |
| `native-wheels.py place` / `uv sync --frozen --extra dev` / `check` | — | all exit 0 |
| CPython | 3.12–3.14 (3.13 used; no patch pin) | uv picked 3.13.18 |

uv came from the astral install script into `~/.local/bin`. Logs are in `runtimes/install_step1*.log` and `install_step2.log`.

Companion example: exit 0, wall 8.07 s, max RSS 128 MB. Dispositions 01 escalate, 03 propose guide_breath, 07 hold and 08 hold match the table in docs/motivation.md.

To use the runtime, set `GC_V2_PYTHON=$RT/src/.venv/bin/python` (tests and gc_spike) and `WMTM_PATH=/home/omegarunner/work/deps/wmtm` (tests).

## Test suite on main

Run from worktree base `117b839` (origin/main at accept time; the accept message named f2d916e):

```sh
env -u PYTHONPATH TMPDIR=/tmp GC_V2_PYTHON=$RT/src/.venv/bin/python WMTM_PATH=/home/omegarunner/work/deps/wmtm \
  .venv/bin/python -m pytest -q -rs --basetemp=/dev/shm/oc_rt_bt tests/
```

Result: **268 passed, 2 failed, 1 skipped** in about 240 s.

- **No runtime skips.** The one skip is `tests/test_bge_smoke.py:27`: bge-small is not installed in the project venv. It is not a GoalChainer runtime skip.
- **Both failures are on main, not caused by the runtime.** Both are in `tests/test_drive_controller.py`:
  - `test_flags_report_shares_and_samples` expects `d2_sensors == "stub"` but gets `NeedSensors`.
  - `test_no_sensors_module_created_here` fails because `omega_collapse/memgoal/sensors.py` now exists.
  - A clean detached worktree of `117b839` fails the same 2 tests. These tests are out of date since the sensor merge. I'm reporting them, not fixing them, because that's outside this order.
- **One small change:** `tools/gc_spike/driver.py` had `V2_PYTHON` hard-coded to the pop-os path. It now reads `GC_V2_PYTHON` and keeps the same default. Without this change, `test_gc_spike` would skip on vm3.

## 200-round 3-agent mock run (v2 native core)

The committed reference is `evidence/d2-controller/run200a_decisions.jsonl` (seed 7, decision digest `27ff8f4c…adac`: blocked 1 / propose 440 / escalate 159).

- **Comparison tool canary** (`tools/rt_tools/compare.py`): comparing run200a with itself gives the same digest and 0 mismatches. Changing one row is detected.
- **Run on current main** (`drive_controller --rounds 200 --seed 7 --core v2_native`): exit 0, wall 16:28. The digest `d0c197f3…a516` is **different**. Main now uses `NeedSensors` by default, and run200a was recorded with `StubSensors`. This is a change in the controller, not in the runtime.
- **Same run with the sensors module blocked** (`tools/rt_tools/mock_stub.py`, flags `d2_sensors=stub`): exit 0, wall 15:37, driver max RSS 290 MB. The digest equals `27ff8f4c…adac`, with **0 of 600 decisions mismatched**. The vm3 runtime reproduces the committed evidence exactly.

## Capacity (concurrent 200-round 3-agent mock runs)

Each run is `mock_stub.py --rounds 200 --seed 7 --core v2_native`: one driver plus 3 GCRunner processes. Wall time and max RSS come from `/usr/bin/time -v`. Memory was sampled every 5 s with `free -m` (`tools/rt_tools/memsample.sh`). vm3 has **no swap**, so the limit is available RAM rather than swap. Every run's decision digest was checked against run200a.

| Concurrent | Wall per run | Driver max RSS | Runner peak RSS (`d2_runner_peak_rss_mb`, 3 runners) | Min available | Max used | Digests |
|---|---|---|---|---|---|---|
| 1 | 15:37 | 290 MB | 281.3–281.9 MB | not sampled¹ | — | match, 0/600 mismatched |
| 2 | 22:53 / 22:53 | 290 / 290 MB | 281.5–281.8 / 281.2–282.1 MB | 11.8 GB | 2.97 GB | both match, 0/600 |
| 3 | 25:53 / 25:52 / 25:51 | 290 / 289 / 290 MB | 281.6–282.2 / 281.4–281.7 / 281.5–282.0 MB | 10.97 GB | 3.81 GB | all 3 match, 0/600 |

¹ Memory was not sampled during the single run; its peak is bounded by the driver plus 3 runner RSS (~1.1 GB).

Memory per run is about 830 MB (cap2 836, cap3 831; `tools/rt_tools/headroom.py`). With 25% of 15,988 MB kept free and a 1.3 GB base, memory alone would allow **N_mem ≈ 12**.

CPU is the binding limit. Each run is 4 processes. At 3 concurrent the load average was about 5.2 on 4 CPUs, and per-run wall time grew from 15:37 (1 run) to 22:53 (2) and 25:52 (3). Throughput was 3.8 runs/h at 1, 5.2 runs/h at 2, and 7.0 runs/h at 3. Keeping 25% CPU headroom (load ≤ 3 on 4 CPUs) gives **N_cpu = 2**. 3 still works and is faster in total, but it oversubscribes the CPUs.

**Recommended N = 2** concurrent runs on vm3, or 3 when throughput matters more than headroom.

## On-topic margin with text-embedding-3-large

Output: `results/s2_eval/on_topic_margin_s1_ds_3large.json`. The rule is unchanged: `m = max(max(0, mean_A - mean_B), 2 * sd_B)`.

- **Inputs:** the six transcripts (A_s0..2, B_s0..2) have sha256 identical to `on_topic_margin_s1_ds.json`. I checked all six.
- **Spend cap:** `tools/rt_tools/capped_margin.py` prices each call with tiktoken before making it, with a cap of $1.00. Canary: a cap of $0.0001 refused the first call before it was sent. Real run: $0.1578 (1,213,555 tokens, 121 calls). The embeddings are cached outside the repo, and no key was printed or logged.

| Embedder | mean_A | mean_B | gap_AB | 2·sd_B | m |
|---|---|---|---|---|---|
| UAE-Large-V1 (base) | 0.5290 | 0.5161 | 0.0129 | 0.0322 | 0.0322 |
| text-embedding-3-large | 0.2810 | 0.2499 | 0.0311 | 0.0464 | **0.0464** |

With both embedders, the noise term sets m, because the A–B gap is smaller than 2·sd_B. With 3-large the gap is larger in absolute terms, but so is the noise. The absolute scales of the two embedders differ, so only m within each embedder can be compared.
