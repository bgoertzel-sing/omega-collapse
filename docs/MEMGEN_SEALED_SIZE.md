# M1d: size of the sealed set for the memory test alone (omega-collapse)

Status: proposal for the sealed set of docs/MEMGEN_SPEC.md (M1). Documents and arithmetic only: no conversation was
generated, no replay was run, no paid call was made. Marks, measures, groups and the cap of MEMGEN_SPEC.md sections 2
to 6 are taken as they are and are not changed here.

## For andy, in plain words

The sealed set was 24 runs (4 per group, 200 rounds, arm R). Part of that came from the final G1 gate, which you
rejected on 2026-12-23. Sized for the memory test alone, I propose:

- **6 sealed runs per group (36 in all), with 12 planted fact/callback pairs per run instead of 8.**
- **200 rounds per run**, as now.
- **Arm R**, as now.

Why more runs: callbacks in one run are not independent (one topic, one conversation, one stretch of memory
behaviour), so a group's pooled rate is noisier than its count suggests. The two-agent groups are the weak point:
each pair there is scored for one agent only. With the old 4 x 8, a memory whose true used rate is 0.40 in one group
(and good elsewhere) would pass the whole test about 16-21% of the time, depending on how alike callbacks of a run
are. With 6 x 12 that is 5-15%. A memory that is below the mark everywhere essentially never passes (at most 0.1%
at 0.45 in every group). What no affordable size fixes: a memory just under the mark (0.45-0.49) in a single group
passes 23-50% of the time, because the mark is a single cut at 0.50, not a margin. That is a property of the mark,
not of the size; if you want it smaller, the mark has to change, which is your call (see "Open for andy").

Cost: about 1.5 times the old sealed set in generation (36 instead of 24 runs; the extra pairs cost no calls).
The pilot (t-2026-12-23-omega-collapse-memgen-pilot) measured about 7 s per call and 2.2 and 7.0 records per round
with 2 and 5 agents, all inside the ranges assumed here, so the proposal does not move: generating the proposed set
takes about 97-145 sequential hours at the measured speed (section 4).

## 1. The proposal and its reasons

| What | Proposed | Before | Reason |
|---|---|---|---|
| Sealed runs per group | 6 (36 runs) | 4 (24 runs) | Section 3: with 6 x 12, one group truly at 0.40 lets the whole test pass in 5.4-15.2% of cases (four correlation scenarios) and a memory at 0.70 everywhere passes (b) in 94-100%. 4 x 8 gives 16.4-20.9% and 82-99%. 8 x 8 gives about the same protection as 6 x 12 at a third more cost. |
| Pairs per run | 12, both sets | 8 | More pairs are free (no extra model calls) and cut luck within a run; with 6 runs, 12 pairs bring the two-agent groups to 72 callbacks. 12 pairs fit in 200 rounds in every group with facts about 10 rounds apart (section 4). Both sets, so that the sealed set does not differ from the development set in this too. |
| Rounds per run | 200 | 200 | Kept for the memory test's own reasons (section 4): the two-agent gap of 80 records takes up to 40 rounds; shorter runs fit fewer pairs and give the memory less history to choose from, which makes (b) easier than in the development runs. |
| Arm | R | R | Kept (section 5): the development conversations are arm R, and the arm changes how many records a round has and what is said, so another arm in the sealed set would test a second change at once. |

The decision rule I used (mine; the order leaves it open): the smallest number of runs per group such that, under the
moderate and the strong correlation scenarios, (i) a memory truly at 0.40 in one group and at 0.70 in the other five
passes the whole test at most 10% (moderate) and 15% (strong) of the time, and (ii) a memory at 0.70 in every group
passes (b) at least 95% of the time; pairs per run at most 12, so that facts stay about 10 rounds apart in two-agent
runs. 6 x 12 is the smallest that meets it (moderate 0.092, strong 0.136; 0.998 and 0.979). 4 x 12 misses (i)
(moderate 0.142); 6 x 8 misses (i) (moderate 0.133); 8 x 8 meets it but costs 48 runs.

### What came from the gate, and what happened to it

| Item | Came from | Now |
|---|---|---|
| 4 sealed runs per group | G1 row 2 power (MEMGEN_SPEC.md s7 "Why 4", s10) | Dropped. Replaced by 6, from measure (b) alone. |
| 200 rounds | G1 rows read at round 200; row 3 undefined on shorter runs (s7, s10) | That reason dropped; 200 kept for memory reasons (section 4). |
| Arm R for the sealed runs | The chief of staff's plan for sealed R runs; G1 compares move kinds | That reason dropped; arm R kept because the development set is arm R (section 5). |
| Q1, Q2 (row 1 needs at a bound; row 3 "20 of 60" by group size) | G1 rows 1 and 3 | Moot (one line added at the top of s10). |
| A sealed run that stops before round 200 is replaced by a new run of the same group (G1 draft, choice 6) | G1 draft | Kept, for the memory test's reason: a short run loses pairs and (a) reads. Replacement happens at generation time, before any replay, so it cannot depend on a score. |
| Groups (2, 3, 5 agents x short, long), marks, cap | MEMGEN_SPEC.md s5, s6 | Not from the gate; unchanged. |

## 2. Model (tools/memgen/sealed_size.py, seed 20261223)

Measure (b). A group has K runs with m pairs each; each pair is scored for the n-1 agents other than the fact's
speaker (s3), so a group has K x m x (n-1) callbacks: with m = 12, 12 / 24 / 48 per run for 2 / 3 / 5 agents. A
callback is used with probability expit(mu + u + v + w): u is shared by the whole run, v by the n-1 agents scored on
one pair, w is the agent's own; mu is set so that the mean over all callbacks is the group's true used rate p. The
group passes when it has at least 20 callbacks and pooled used >= 0.50 (s5); groups are independent; the test passes
(b) when all six pass. 20,000 simulated tests per cell.

ASSUMED, not measured: the spread of u, v, w. Four scenarios (logit SDs run / pair / agent; share of the latent
variance common to a run, and to a pair):

| scenario | SDs | common to a run | common to a pair |
|---|---|---|---|
| independent | 0 / 0 / 0 | 0 | 0 |
| moderate | 0.5 / 1.0 / 0.5 | 0.052 | 0.261 |
| strong | 1.0 / 1.5 / 0.5 | 0.147 | 0.479 |
| extreme | 1.5 / 2.0 / 0.5 | 0.230 | 0.638 |

Also ASSUMED: short and long groups behave alike; groups are independent of each other.

Measure (a). An agent's recency in a run = true mean + a run effect shared by the run's agents + an agent effect.
ASSUMED spreads (SD run, agent): small (0.01, 0.01), medium (0.02, 0.02), large (0.04, 0.03). The group passes when
every agent of every run is >= 0.90 (s5).

Reproduce:

    python3 tools/memgen/sealed_size.py --out results/memgen/sealed_size/sizes.json
    python3 tools/memgen/sealed_size_tables.py results/memgen/sealed_size/sizes.json > results/memgen/sealed_size/tables.md

All tables of this document are in results/memgen/sealed_size/tables.md (T0-T6); every number quoted here is from it.
tests/test_memgen_sealed_size.py checks the seed, the binomial limit and the calibration of mu.

## 3. The number of runs: passing and failing by luck

### One group (T1, T2)

P(the group passes (b)), 8 pairs per run, two-agent group (the weakest; T1):

| scenario | runs (callbacks) | p = 0.40 | 0.45 | 0.50 | 0.55 | 0.60 | 0.70 |
|---|---|---|---|---|---|---|---|
| independent | 4 (32) | 0.165 | 0.355 | 0.570 | 0.770 | 0.907 | 0.996 |
| strong | 4 (32) | 0.228 | 0.384 | 0.546 | 0.715 | 0.847 | 0.977 |
| strong | 6 (48) | 0.166 | 0.341 | 0.545 | 0.741 | 0.881 | 0.991 |
| strong | 8 (64) | 0.127 | 0.294 | 0.541 | 0.759 | 0.910 | 0.996 |

Two runs never pass a two-agent group at 8 pairs: 16 callbacks are under the minimum of 20 (s5), so the group fails
as not evaluable.

Runs against pairs (T2, two agents, P(pass) at p = 0.40 / p = 0.60):

| scenario | runs | 8 pairs | 12 pairs | 16 pairs |
|---|---|---|---|---|
| moderate | 4 | 0.190 / 0.880 | 0.143 / 0.905 | 0.114 / 0.919 |
| moderate | 6 | 0.134 / 0.918 | 0.092 / 0.939 | 0.065 / 0.950 |
| strong | 4 | 0.228 / 0.847 | 0.193 / 0.856 | 0.170 / 0.865 |
| strong | 6 | 0.166 / 0.881 | 0.138 / 0.895 | 0.116 / 0.907 |
| strong | 8 | 0.127 / 0.910 | 0.101 / 0.924 | 0.084 / 0.931 |

Reading: when callbacks of a run are alike, adding pairs helps less and less (strong, 4 runs: 0.228 to 0.170 from 8
to 16 pairs), and adding runs helps more (8 pairs: 0.228 to 0.127 from 4 to 8 runs). That is why the proposal adds
runs and not only pairs. With 5 agents a pair is scored for 4 agents that hear the same callback, so those
callbacks are alike: the five-agent groups have four times the callbacks of the two-agent groups but are far from
four times as safe (strong, 4 runs, 8 pairs, p = 0.40: 0.155 against 0.228; T2).

### The whole test (T3)

| scenario | runs x pairs | all six at 0.45 | all at 0.60 | all at 0.70 | one at 0.40, five at 0.70 | one at 0.45, five at 0.70 |
|---|---|---|---|---|---|---|
| independent | 4 x 8 | 0.000 | 0.744 | 0.991 | 0.164 | 0.354 |
| moderate | 4 x 8 | 0.001 | 0.552 | 0.971 | 0.186 | 0.358 |
| strong | 4 x 8 | 0.002 | 0.391 | 0.892 | 0.208 | 0.350 |
| extreme | 4 x 8 | 0.002 | 0.312 | 0.822 | 0.209 | 0.334 |
| independent | 6 x 12 | 0.000 | 0.923 | 1.000 | 0.054 | 0.232 |
| moderate | 6 x 12 | 0.000 | 0.776 | 0.998 | 0.092 | 0.275 |
| strong | 6 x 12 | 0.000 | 0.559 | 0.979 | 0.136 | 0.297 |
| extreme | 6 x 12 | 0.001 | 0.443 | 0.940 | 0.152 | 0.312 |
| moderate | 8 x 8 | 0.000 | 0.791 | 0.998 | 0.087 | 0.272 |
| strong | 8 x 8 | 0.000 | 0.616 | 0.988 | 0.126 | 0.292 |
| strong | 8 x 12 | 0.000 | 0.666 | 0.995 | 0.100 | 0.276 |

("One at 0.40" is the worst case over which group is the low one.)

Reading:
- A memory below the mark in every group does not pass: at 0.45 everywhere, at most 0.004 for any size in T3, at
  most 0.001 with the proposal.
- A memory below in one group only is the real risk. At 0.40 the proposal holds it to 5-15%; at 0.45 to 23-31%. At
  0.49-0.50 a group passes about half the time at any size (T1, p = 0.50: 0.51-0.59; above 0.50 because the mark
  counts a tie as a pass). This is what a single cut at 0.50 means, not a matter of size.
- A memory that truly does well (0.70 everywhere) passes (b) in 94-100% with the proposal; one at 0.60 everywhere
  only in 44-92%, depending on the correlation: the test is strict for memories that pass narrowly.

### Mark (a) (T4)

P(the whole test passes (a)), every agent of every run of all six groups >= 0.90:

| spread | runs | true mean 0.88 | 0.90 | 0.92 | 0.94 | 0.96 |
|---|---|---|---|---|---|---|
| small | 4 | 0.000 | 0.000 | 0.007 | 0.845 | 0.999 |
| small | 6 | 0.000 | 0.000 | 0.001 | 0.771 | 0.999 |
| medium | 4 | 0.000 | 0.000 | 0.000 | 0.007 | 0.319 |
| medium | 6 | 0.000 | 0.000 | 0.000 | 0.001 | 0.181 |

A memory truly at or below 0.90 never passes (a) at any size here: every agent of every run must clear 0.90, so more
runs make (a) stricter, not easier. The cost of 6 runs instead of 4 is on the other side: a memory that keeps up only
a little better than the mark fails (a) more often (mean 0.94, small spread: 0.845 to 0.771). (a) therefore sets no
lower limit on the size; (b) does.

## 4. The length

What (b) needs in every group (s3, s7): a fact at least 80 records before its callback (so that it is 60+ messages
old for every agent), pairs in rounds 40-190, and two later reads of every scored agent after the callback.

Records per round: MEASURED 3.13-4.67 with 3 agents (the four development-round-6 runs: 627, 688, 691, 934 records
in 200 rounds; record counts only), i.e. 1.04-1.56 per agent per round. MEASURED for 2 and 5 agents by the pilot
(20-round arm-R runs; hive record of t-2026-12-23-omega-collapse-memgen-pilot, progress 7 and 9): 2.2 per round
with 2 agents (44 records) and 7.0 with 5 agents (140 records), i.e. 1.1 and 1.4 per agent, inside the dev6 range
(T5b). The table below keeps the dev6 per-agent range for 2 and 5 agents over 200 rounds (still an assumption for
rounds 21-200; the pilot ran 20); the worst case is 1 record per agent per round (every agent has its main turn in
every round). At the pilot's rates 80 records take 37 rounds with 2 agents and 12 with 5, inside the ranges below.
Rounds that 80 records take, and what a run length leaves (T5):

| agents | rounds for 80 records (worst / dev6 range) | run length | fact rounds available | pairs that fit, facts 5 rounds apart | (a) reads per agent | heard at the end |
|---|---|---|---|---|---|---|
| 2 | 40 / 26-39 | 100 | 11 | 3 | 71 | 209-311 |
| 2 | 40 / 26-39 | 150 | 61 | 13 | 121 | 314-467 |
| 2 | 40 / 26-39 | 200 | 111 | 23 | 171 | 418-623 |
| 3 | 27 / 18-26 | 100 | 24 | 5 | 80 | 314-467 |
| 3 | 27 / 18-26 | 200 | 124 | 25 | 180 | 627-934 |
| 5 | 16 / 11-16 | 100 | 35 | 7 | 88 | 522-778 |
| 5 | 16 / 11-16 | 200 | 135 | 27 | 188 | 1045-1557 |

The two-agent groups bind. At 200 rounds, 12 pairs put a fact about every 9-10 rounds there (rounds 40-150, callbacks
40 rounds later, the last at 190). What shorter runs lose:
- 100 rounds: 3 pairs in a two-agent run at 5-round spacing (12 would need a fact every round), so the group falls
  under the needed count unless runs are multiplied.
- 150 rounds: 12 pairs still fit in two-agent runs, but only about 5 rounds apart, so facts and callbacks crowd the
  conversation; the memory holds 25% less history at the end (heard 314-467 instead of 418-623 with 2 agents), so
  choosing what to keep is easier than in the 200-round development runs; and (a) gets 121 instead of 171 reads per
  agent.
- Any length other than the development set's 200 rounds is a second change between development and sealed sets.

Same cost, other shape: 8 runs of 150 rounds cost what 6 of 200 cost and would cut run-level luck further; I did not
choose it for the last three reasons.

Cost (T6; calls MEASURED per 3-agent 200-round run, 1254-1868, dev6 chat_stats.json via MEMGEN_SPEC.md s11, i.e.
2.09-3.11 calls per agent per round; ASSUMED: calls scale with agents x rounds, which the pilot supports (2.2 and 2.8
calls per agent per round with 2 and 5 agents, T5b); seconds per sequential call MEASURED by the pilot, 6.9 s with 2
agents (88 calls, 608 s) and 7.0 s with 5 agents (280 calls, 1960 s), 6.98 s pooled; the earlier 3-10 s bracket of
MEMGEN_SPEC.md s11 is kept as an outer range):

| sealed runs per group | runs | DeepSeek calls | sequential hours at measured 6.98 s | at the earlier 3-10 s | replay core-hours per memory version, off / on |
|---|---|---|---|---|---|
| 4 (before) | 24 | 33,440-49,813 | 64.8-96.6 | 27.9-138.4 | 1.8-3.6 / 11.1-17.8 |
| 6 (proposed) | 36 | 50,160-74,720 | 97.2-144.8 | 41.8-207.6 | 2.7-5.3 / 16.7-26.7 |
| 8 | 48 | 66,880-99,627 | 129.6-193.1 | 55.7-276.7 | 3.6-7.1 / 22.2-35.6 |

$0 on the hive endpoint either way. Planted pairs add no calls (the fact is an instruction inside an existing turn;
the callback is a record the harness appends, s7). Replay times are the A3 measurements (3 agents, 4-CPU host),
scaled by the same assumption. Comparison with the pilot: its measured speed (about 7 s per call) sits inside the
3-10 s bracket, and its records and calls per agent per round sit inside the dev6 ranges, so neither the length
(section 4 table) nor the size (section 3) changes; the cost of the proposed set is about 97-145 sequential hours
instead of the bracket's 42-208. The pilot's runs are 20 rounds and its numbers are from its progress reports on
the hive record (no branch of it was on origin at the fetch of 2026-12-23); whether rates hold over 200 rounds is
not measured. Runs are independent, so generation can run in parallel as far as the endpoint allows.

## 5. The arm

Measures (a) and (b) read no move kind; nothing in M1 needs arm R's random moves as such. Reasons to keep arm R anyway:

1. The development conversations are arm R (s7). A sealed set of another arm would test two changes at once: new
   topics, and conversations of another kind. A memory tuned on R conversations could pass or fail for the second
   reason, and the result could not be read as a test of the memory.
2. The arm changes the conversation's shape, not only its content. Record counts of committed 200-round 3-agent
   transcripts: arm R 3.13-3.44 records per round (dev6 R_s0, R_s1), arm A0 6.45-7.11 (results/s1_ds/transcripts A0_s0, A0_s1);
   the same "80 records" gap is then a different number of rounds, and "heard" grows at another speed.
3. It costs nothing extra.

The one point against R, for whoever adds the generated plants (M2, s7 "How these plants are made"): R's moves quote
resident items into later turns (FarRecall and ReviveStale pick old items of the generating memory), so a planted
fact, code word included, can be restated in a later record. Then that pair is partly a recency test, and the
last-60 window could score on it, which s4 says it never does. This does not change a mark; it asks for a check at
generation: count pairs whose code word appears in any record between the fact and the callback, and report the
window's (b) on the sealed runs (it must stay 0). Agents can also repeat a code word unprompted in any arm; R makes
it likelier.

## 6. What I have seen of scores (acceptance 4)

- Seen: the table of MEMGEN_SPEC.md section 9 (WMTM 65cb77a on the four development-round-6 transcripts with overlay
  plants: recency 0.02-0.85, used_rate 0-0.056, over-cap reads 0), because it is in the file this task edits. Also
  the G1 numbers quoted in MEMGEN_SPEC.md s10 and the G1 draft's first page.
- Not seen: any score of a candidate memory; any sealed material (none exists yet).
- Not used: no size, rate or spread here comes from those scores. The true rates are a grid around the mark
  (0.30-0.70), the (a) spreads and the correlation scenarios are labelled assumptions, and the only numbers read from
  transcripts are record counts per run.

## 7. Open for andy (no mark is changed here)

- The mark of (b) is a single cut at 0.50: a memory a little below it in one group passes that group about half the
  time at any size (section 3). If that is not acceptable, the fix is a margin or a confidence bound on the mark, not
  more runs. Your decision; nothing in sections 2-6 of the spec is changed by this document.
- Taking this proposal means editing MEMGEN_SPEC.md section 7 (sealed runs per group 4 to 6; pairs per run 8 to 12,
  both sets) and the plan size in section 11 (48 runs instead of 36). Other tasks edit those sections now, so this
  task only adds a pointer line there.
