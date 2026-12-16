# GoalChainer v2 spike (omega-collapse D2)

Task t-2026-12-16-omega-collapse-gc-spike. Question: can GoalChainer v2 (release pymetta-native.2, commit 5c6ecda),
unmodified, be D2's decision core at 600 decisions a run (3 agents x 200 rounds)? The nine tests and the fallback
rules are in the plan ACCELERATED-GC.md §3 (hive order 2026-12-16-omega-collapse-gc-spike). Synthetic data only, no
LLM, no network, $0.

| File | What it does |
|---|---|
| ../../omega_harness/gc_runner.py | Long-lived runner: one warm v2 process per agent stream, JSON lines over stdin/stdout, v2's public request API only (run_request, run_motivation_request). Server side runs in the v2 environment (python -I -B); client side (GCRunner) is stdlib host code. |
| world.py | Synthetic world and the v2 domain: 4 needs (novelty, coherence, uptake, closure; deficit scale [0, 1], band [0, 0.3], drive 2), 6 kinds, one strict norm (object forbidden while object_no_target is detected), drifting levels, one planted effect (synthesize on closure: declared -0.12, planted window mean -0.25). |
| driver.py | 3-agent, 200-round driver. Per decision: observe all four needs, review, choose (propose / tie pick / 10% exploration), attempt. Synthetic clock, one tick per event. Optional --extend-to (latency at 1,000+ records) and --recycle-every (runner restart). |
| probes.py | Known-answer probes on fresh streams: hold, host-chosen attempt, norm. |
| memprobe.py | Memory diagnostic: RSS against review count vs. record count. |
| memdiag.py | Server-side memory diagnostic (added after review 1): runs inside the v2 interpreter and calls the review in-process, 200 reviews on a fixed stream, in four modes: base, gc.collect + malloc_trim after each review, tracemalloc (Python heap), and a fixed review_id. Output in results/gc_spike/memdiag/. |
| analyze.py | The nine-test table, latency curve and verdict (results/gc_spike/summary.json, TABLE.md). |
| test_gc_spike.py | Unit tests, plus one real runner round trip (skipped where the runtime is absent). |

Reproduce (from the repository root, on a host with the pinned runtime at the path in driver.V2_PYTHON):

    python3 -m tools.gc_spike.driver --out results/gc_spike/runA --rounds 200 --seed 1 --extend-to 1050
    python3 -m tools.gc_spike.driver --out results/gc_spike/runB --rounds 200 --seed 1
    python3 -m tools.gc_spike.driver --out results/gc_spike/runC --rounds 200 --seed 1 --recycle-every 50
    python3 -m tools.gc_spike.probes --out results/gc_spike/probes
    python3 -m tools.gc_spike.memprobe --out results/gc_spike/memprobe --runa results/gc_spike/runA
    python3 -m tools.gc_spike.analyze --results results/gc_spike

Licence boundary: as in wmtm (docs/GOALS_V2.md), omega-collapse neither imports nor vendors GoalChainer; v2 runs as a
separate process from its own installed environment and is reached only through the JSON line protocol.
