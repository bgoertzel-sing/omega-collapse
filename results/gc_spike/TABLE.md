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
