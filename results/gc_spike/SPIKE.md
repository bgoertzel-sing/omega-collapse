# GoalChainer v2 spike: can v2, unmodified, be D2's decision core at 600 decisions a run?

Task t-2026-12-16-omega-collapse-gc-spike (goal 2026-12-04-omega-collapse). Plan: ACCELERATED-GC.md §2-§3.
Branch hive/t-2026-12-16-omega-collapse-gc-spike, base f2d916e (origin/main). The runs were made from code commit 87505ae;
the raw logs, this file and the analysis are in 5be4b8d. Revision 2 (after review 1) changed only the verdict rule in analyze.py, the 8b label, the memdiag diagnostic and this report. Revision 3 (after cos answer 1) adds the amended test 8 row and the capacity figure to analyze.py, adds one capacity run, and updates this report; it reruns no spike run.
Runtime: GoalChainer v2 release pymetta-native.2 (commit 5c6ecda), installed read-only on pop-os at
projects/omegaclaw/runtimes/goalchainer-v2-pymetta-native.2 (Python 3.13.7, pymetta 0.9.4+goalchainer.native.2).
Synthetic data only: no LLM, no network, no paid calls.

## Verdict

**Go (main path), with test 8 amended by cos answer 1.** One long-lived runner per agent, v2 unmodified.

Revision 3 applies cos's answer of 2026-12-16 (projects/general/questions/2026-12-16-t-2026-12-16-omega-collapse-gc-spike-answer-1.md) to the question revision 2 left open. The answer amends test 8's line to "600 decisions, no crash, memory growth bounded and linear, at most 350 MB RSS per runner at 200 rounds". No spike run was repeated. One new measurement run was added for the capacity figure (below), and it reproduced runA's 600 decisions exactly.

- **Tests 1 to 7 pass, most by a wide margin.** Latency at 1,000 records: median 0.51 s, p95 0.72 s (lines 5 s and 15 s). Learning moved the declared -0.12 to -0.240, -0.241 and -0.252 (planted -0.25, 21-28 samples). No samples were lost (0 of 1,780).
- **Test 8 under its original line (memory flat): fail.** The 600 decisions ran with no crash, but each runner's RSS grew 63-65% between rounds 41-60 and 181-200.
- **Test 8 under the amended line (bounded and linear, at most 350 MB per runner at 200 rounds): pass.** Per runner (runA, one long-lived process each; a round is one decision per runner, so round 200 is the 600th decision of the run):

  | Runner | RSS after its first decision | RSS at round 200 (decision 600 of the run) | Max to round 200 | After the extension (224-227 decisions) and final status | Growth per runner decision | Linearity (R², rounds 21-200) |
  |---|---|---|---|---|---|---|
  | agent0 | 123.9 MB | 284.0 MB | 284.0 MB | 303.7 / 314.8 MB | 0.80 MB | 0.976 |
  | agent1 | 123.8 MB | 283.4 MB | 283.4 MB | 310.2 / 313.6 MB | 0.82 MB | 0.968 |
  | agent2 | 124.0 MB | 284.3 MB | 284.3 MB | 289.8 / 293.2 MB | 0.81 MB | 0.972 |

  A fresh runner process holds about 94 MB before its first review (memprobe). I read "linear" as a least-squares line of RSS on round explaining at least 95% of the variance in every runner; the order leaves that reading open, and it is the check in analyze.py.
- **Correction to an earlier figure.** Revision 2 (and so the question to cos) gave "about 0.55 MB per decision". That figure divided the growth between the round 41-60 and 181-200 window means by 200 instead of by the 140 rounds between them. The fitted rate is 0.80-0.82 MB per runner decision, or about 0.27 MB per decision of the whole run (three runners). The absolute figures the answer relies on are unaffected: about 284 MB per runner at 200 rounds, under the 350 MB line.
- **The growth is native, not Python (memdiag).** Over 200 in-process reviews, RSS rose by 73 MB while the traced Python heap rose by 0.75 MB (17.3 to 18.1 MB) and the count of Python objects stayed flat. `gc.collect()` plus `malloc_trim(0)` after every review left it at +70 MB, and so did reusing one review_id. The growth is in v2's engine (pymetta with embedded SWI-Prolog). It follows the number of reviews in a process: observe requests add almost nothing (+2.3 MB over 300). F1 and F2 would not change it, since both still review in a warm process.
- **Test 9 (install on vm3): not run.** vm3 could not be reached from pop-os (no ssh host entry; `ssh vm3` -> Could not resolve hostname). The vm3 install is a separate day-2 item and does not block this verdict.

**Capacity.** Measured in a dedicated run (`results/gc_spike/capacity/`: 200 rounds, seed 1, no extension, the driver and its three runner processes sampled every 2 s with `ps`). Its 600 decisions are identical to runA's, fingerprints included.

- Peak RSS per runner for a 200-round run: **about 285-289 MB** (285.5 MB at round 200; 288.5 MB after the final status snapshot).
- Peak for a whole run (3 runners plus the driver): **about 870 MB** (868.6 MB sampled at round 200: runners 283.7, 285.5 and 285.1 MB, driver 14.3 MB). Adding the runners' last readings gives an upper bound of about 880 MB. The driver itself never exceeded 15 MB.
- For sizing, allow about 0.9 GB per concurrent 200-round run, plus each runner's cold start (5.7-6.2 s, no memory cost beyond the above).

**Limit (stated, not tested).** The growth is linear in decisions per runner, so a 1,000-round run (a possible S3 item) would need on the order of 900 MB per runner (124 MB + 0.81 MB × 1,000 ≈ 935 MB by the fit), or about 2.8 GB for a 3-agent run. That is well above the "600+ MB" in cos's answer, which was based on the 0.55 MB figure corrected above. It is an extrapolation and was not run.

**8b** (runner restarted every 50 decisions) stays a diagnostic, not a §3 test or a mitigation. It is not needed under the amended line.

**Test suite.** `python3 -m pytest -q tests tools/gc_spike` on this branch (pop-os system Python): 142 passed, 1 skipped, 35 failed. All 35 failures are `ModuleNotFoundError: No module named 'azure'` (the azure SDK is not installed on pop-os). That is the environment, not this change. The spike's own tests (`pytest -q tools/gc_spike`): 6 passed.

## Table (all 9 tests)

| Test | Pass line | Measured | Result |
|---|---|---|---|
| 1 Latency (observe+review+attempt) | at 1,000 records median <= 5 s and p95 <= 15 s | 1,000 records (n=32): median 0.511 s, p95 0.718 s | pass |
| 2 Learning (planted effect) | expected_change(synthesize, closure) moves from declared -0.12 to within 0.05 of planted -0.25, >= 10 samples (every agent) | agent0 -0.2395 (n=28); agent1 -0.2413 (n=21); agent2 -0.2524 (n=24) | pass |
| 3 Samples lost | <= 20% of attributed observations listed not_sampled | worst agent 0.0% (agent0 0/580, agent1 0/624, agent2 0/576) | pass |
| 4 Rotation and hold | >= 3 kinds proposed over 100 decisions (pooled and per agent); hold when all needs in band | first 100 pooled: 6 kinds ['elaborate', 'object', 'propose', 'question', 'summarize', 'synthesize']; per agent {'agent0': 6, 'agent1': 6, 'agent2': 6}; holds in run 205, in-band reviews 205 of which non-hold 0; probe hold=hold, control=propose | pass |
| 5 Host-chosen attempts | an attempt v2 did not propose is sampled and changes the expectation | probe: summarize attempted (v2 proposed propose), declared -0.10 -> v2 -0.0200 (n=1); run: 195 of 195 host-chosen attempts sampled | pass |
| 6 Norm | the forbidden action is never proposed while its signal is set | signal set on 184 reviews: object proposed 0 times (moves 0); signal off: object proposed 11 times; probe: off->object, on->elaborate | pass |
| 7 Determinism | the same inputs give the same 600 dispositions twice | runA vs runB: 600 vs 600 decisions, 0 differences (disposition, proposal, contested set, move); review fingerprints equal: True | pass |
| 8a Stability, one runner process per agent for the whole run | 600 decisions, no crash, memory flat (RSS growth rounds 41-60 -> 181-200 <= 10% per runner) | 600 decisions, crash=False; RSS growth agent0 +62.7% (173->281 MB), agent1 +64.8% (170->280 MB), agent2 +64.2% (171->281 MB) | fail |
| 8a-amended Stability, one runner process per agent (line amended by cos answer 1) | 600 decisions, no crash, memory growth bounded and linear, at most 350 MB RSS per runner at 200 rounds (linear: R^2 >= 0.95 of RSS on round, rounds 21-200) | 600 decisions, crash=False; RSS round 1 -> round 200 (max to round 200), slope, R^2: agent0 124 -> 284 MB (max 284), 0.80 MB per decision, R^2 0.976; agent1 124 -> 283 MB (max 283), 0.81 MB per decision, R^2 0.968; agent2 124 -> 284 MB (max 284), 0.81 MB per decision, R^2 0.972 | pass |
| 8b Diagnostic only, not a §3 test and not a mitigation: runner restarted every 50 decisions (host side; v2 unmodified; gives up the ordered long-lived process) | 600 decisions, no crash, memory flat (mean RSS of the last 50 decisions <= 1.10 x the first 50, per runner), decisions identical to runA | 600 decisions, crash=False, 9 restarts; RSS first50 -> last50 agent0 154->207, agent1 154->213, agent2 154->210, max 237.5 MB; per-cycle peaks [170.7, 190.4, 232.7, 235.3] MB; 0 differences vs runA | fail |
| 9 Install on vm3 | the pinned runtime installs and passes the Companion example on vm3 | not run: vm3 is not reachable from pop-os (no ssh host entry; 'ssh vm3' -> Could not resolve hostname) | not run |

Latency per decision (observe + review + attempt, host round trip; warm, round 1 excluded):

| Stream records | Window | n | Median s | p95 s | Max s | Review median s | Review p95 s |
|---|---|---|---|---|---|---|---|
| 0 | 0-50 | 28 | 0.297 | 0.357 | 0.364 | 0.194 | 0.241 |
| 250 | 225-275 | 33 | 0.405 | 0.505 | 0.602 | 0.279 | 0.375 |
| 500 | 475-525 | 33 | 0.428 | 0.54 | 0.625 | 0.31 | 0.427 |
| 1000 | 975-1025 | 32 | 0.511 | 0.718 | 0.906 | 0.394 | 0.606 |

Cold first decision per runner (round 1): [5.69, 6.224, 5.74] s

Dispositions over the 600 main-run decisions: {'propose': 215, 'escalate': 180, 'hold': 205}; moves by source: {'v2': 196, 'tie': 158, 'explore': 41, 'none': 205}

Escalation reasons: {'sum-over-paths and max-over-parents select different candidates': 57, 'projection not decisive (no candidate leads every other)': 48, 'a single candidate is not better than holding under every aggregation rule': 75}

Memory diagnostic (memprobe): 300 reviews on a fixed 4-record stream: RSS 150.9 -> 220.6 MB; then 300 observe requests (records grow, no reviews): RSS 220.6 -> 222.9 MB; a fresh runner reviewing a copy of a 1050-record runA stream: 135.0 MB after its first review, 148.8 MB after its second (warm review 0.692 s).

Memory diagnostic (memdiag, 200 reviews per mode on a fixed 4-record stream, review call in-process): base RSS 124.4 -> 197.2 MB; fixedid_gc_trim RSS 122.5 -> 192.0 MB; gc_trim RSS 122.5 -> 192.1 MB; trace RSS 148.2 -> 221.5 MB, Python heap 17.32 -> 18.07 MB.

Capacity (capacity run: 200 rounds, seed 1, no extension, sampled every 2 s): peak RSS per runner 285.5 MB; peak driver 14.9 MB; peak whole run (driver + 3 runners) 868.6 MB (at t=260 s: driver 14.3, runners [283.7, 285.5, 285.1] MB).

Verdict by the §3 rules: **Go (main path), with test 8 amended by cos answer 1**

## Latency curve

The table above uses windows of ±25 records around 0, 250, 500 and 1,000 records, with n of 28 to 33 decisions per window, pooled over the 3 agents.

- **Full curve.** It is in 50-record bins in summary.json (`latency_curve`). The median rises roughly linearly, from 0.30 s at 0-50 records to 0.56 s at 1,000-1,050.
- **Review time alone.** At 1,000 records the median is 0.39 s and the p95 is 0.61 s.
- **Cold start.** The first decision of each runner takes 5.7-6.2 s, which is engine warm-up.
- **Wall time.** runA took 305 s for 600 decisions plus 81 extension decisions.

Streams reach about 930 records at round 200, because hold turns add no attempt. The driver therefore extends runA past round 200 until every stream holds at least 1,050 records. The 1,000-record point comes from streams that really hold 975-1,025 records ("Useless if" 1).

## Learning: not passed by the prior

The domain declares synthesize -> closure = -0.12. The world's intrinsic effect is -0.275, and closure drifts +0.025 per round. So the mean pre/post change over v2's window (move -> the agent's next observation) is -0.25. The declared and planted values differ by 0.13, more than the 0.05 tolerance ("Useless if" 2).

v2's value left -0.12 with the first sample. At round 25 (3-4 samples) it was already within 0.01 of -0.25, and it stayed within 0.02 through round 200. v2's mean also equals the host's own mean of the generated deltas to 1e-6 (`host_empirical_mean`), so every sample was counted.

## Findings for the D2 adapter (ProtoCosmo2) and the pre-registration

1. **Escalations are frequent.** 180 of the 600 decisions (30%) escalated, at a steady rate from round 1 to round 200:
   - 75: a single candidate is "not better than holding under every aggregation rule";
   - 57: sum-over-paths and max-over-parents select different candidates;
   - 48: no candidate leads every other.

   This spike's adapter picked at random among the contested set, so it also acted on the 75 single-candidate cases. Whether a single-candidate "not better than holding" escalation should be a move or a hold is a policy choice for the adapter and the pre-registration. It changes the share of moves attributed to v2. Here the moves split into 196 v2-proposed, 158 tie picks and 41 explored, with 205 holds.
2. **Holds follow the band exactly.** There were 205 holds and 205 reviews with all four needs in band, and they are the same reviews.
3. **Learned expectations absorb drift.** Each action's learned change for a need it doesn't target includes that need's drift over the window, here about +0.03. This is the window definition in §2 item 3 at work. The report should say that v2's learned "effects" are window changes, not causal effects.
4. **The norm binds and holds.** Object was proposed 11 times with the signal off and 0 times in 184 reviews with it on. Exploration respects it too, since it is host-side and uses the admissible set.
5. **Determinism includes the fingerprints.** runB, with fresh stores in another directory, gave identical dispositions, proposals, contested sets, moves and review fingerprints.
6. **Memory.** RSS grows about 0.24 MB per review on a 4-record stream, and more per review on long streams: 0.80-0.82 MB per runner decision in runA (fitted; revision 2's 0.55 was a miscalculation, see the verdict). Observe requests add nothing. The growth is native (engine) memory: the Python heap stays at about 18 MB, and neither gc nor malloc_trim nor a fixed review_id reduces it (memdiag). A fresh runner on a 1,050-record stream sits at 135-149 MB. In runC (restart every 50, diagnostic only) the cycle peaks were 171, 190, 233 and 235 MB. A real 200-round run costs about 285-289 MB per runner without restarts (capacity run), about 870 MB for the whole run. Upstream (MesTTo) should hear about the per-review growth; it was not reported from here, since that is outside this order.

## Interface used (v2's public request API only)

`omega_harness/gc_runner.py` holds one warm process per agent stream, speaking JSON lines (`gc-runner-v1`). It calls only `goal_chainer.requests.run_request` (review) and `goal_chainer.motivation.run_motivation_request` (observe, attempt, status), as wmtm's v2_runner.py does.

The driver keeps a synthetic clock with one tick per event. It observes all four needs before every review. The outcome observation is tagged `produced_by` the agent's previous attempt, recorded just before its next move. The licence boundary is as in wmtm: omega-collapse never imports `goal_chainer`, and v2 runs in its own environment.

## v2 unmodified

The runtime tree was hashed file by file before the first request and again after all runs: 14,311 files, sha256 of every file. The two manifests are byte-identical, with manifest digest 1bd75ba196523b09029982588acdcfe62f288cde5d700d4910843a24aff38af2 both times. The manifests are in `runtime/`. The runner starts v2 with `python -I -B`, so no bytecode is written into the editable install.

No file was added, removed or changed. A `find -newer` lists only three directories under `src/.git` (their mtimes changed, with no file content changed). This spike ran no git command in that tree, so I attribute those mtimes to another process; they are not a change to v2.

After the revision 3 capacity run, the whole tree was checked again against the "before" manifest (`zcat runtime_files_before.sha256.gz | sha256sum -c --quiet` in the runtime root): no mismatch, and still 14,311 files.

## Reproduce

See tools/gc_spike/README.md:

- runA: `python3 -m tools.gc_spike.driver --out results/gc_spike/runA --rounds 200 --seed 1 --extend-to 1050`;
- runB: the same command without the extension;
- runC: the same with `--recycle-every 50`;
- capacity: `python3 -m tools.gc_spike.driver --out results/gc_spike/capacity/run --rounds 200 --seed 1` with `results/gc_spike/capacity/sample.sh <driver pid> results/gc_spike/capacity/rss_samples.txt` started beside it (it samples the driver's and its children's RSS every 2 s until the driver exits);
- then `probes`, `memprobe` and `analyze`;
- memdiag (server-side, in the v2 interpreter, from `projects/omega-collapse/scratch` with the worktree on sys.path): `TZ=UTC <v2 python> -B tools/gc_spike/memdiag.py <mode> 200 <out.json> <runA/domain.metta> <fresh store path>` for mode in base, gc_trim, trace, fixedid_gc_trim. Unlike gc_runner it calls the v2 review in-process with no runner around it, so that tracemalloc sees the Python heap of the process doing the review.

Raw logs are under results/gc_spike/: per-decision JSONL, status checkpoints, final full status snapshots, the SQLite streams, probe and memprobe JSON, and the runtime manifests.

## Limits

- Synthetic world. The planted effect and drift are generated, and the results say nothing about real dialogue sensors.
- Latency was measured on pop-os (8 cores, 15 GB; other host load not controlled). runA ran alone; runB, runC, the probes and the memprobe ran after it, concurrently with each other, so their timings are not used for test 1.
- vm3 install not tested.
- Memory is judged on 200 rounds per runner (227 with the extension). The 1,000-round figure is a linear extrapolation, not a measurement.
- The capacity run ran alone on pop-os, but its wall time (262 s for 200 rounds) is not used for latency.
- Memory "flat" is judged on 200 rounds only. The memdiag modes ran concurrently with each other, so only their RSS deltas, not their timings, are used.
