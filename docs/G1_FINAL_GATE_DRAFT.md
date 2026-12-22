DRAFT. Not in force until andy approves it.

# The one final G1 gate (omega-collapse)

## For andy, in plain words

The gate asks whether each kind of move changes the memory need it is meant to change. This draft fixes the rules
before anyone looks at the sealed conversations. It runs once: a fail stops the design for good.

**Row 2, proposed:** the goal engine steers by four needs: novelty, relatedness, uptake and closure. Each of the four
must have at least one move that clearly lowers it, and lowers it clearly more than the other moves do. Why four of
four: a need that no move lowers is a need the engine can't steer. Why the comparison: without it, a memory where every
need falls whatever the move would pass. By our estimate, 12 runs give about a 98% chance of passing row 2 if the real
effects are 0.05 on the 0-1 need scale (93% or 75% if moves within a run are more alike than assumed).

**The main risk is row 1, not row 2.** Its mark is unchanged, but it needs large effects: roughly 0.12 to 0.25,
depending on the need. At 0.15, the size the engine's own file assumes, we expect only uptake of the four engine needs
to reach the mark. Row 1 asks for three of five needs; the fifth, Coverage, can't be predicted from what we have. More runs don't help. The gate may therefore fail even if the moves work as assumed.

Your choices:
1. FarRecall is scored on Coverage: yes, as you asked. It is reported but can't pass or fail row 2, because the engine
   has no Coverage need and the sensor can rise after a correct recall. DevelopNeglected stays on Novelty. Agree?
2. Row 2 as above: all four engine needs, with the comparison. Agree?
3. If a move clearly raises its own need, that need fails, even if another move lowers it. Agree?
4. 12 sealed R runs: two for each mix of 2, 3 or 5 agents and short or long messages. Agree?
5. Row 1 keeps its mark, knowing the risk above. Agree?

## 1. Which need each move is scored on

Sources: the move texts in `omega_collapse/memgoal/moves.py` (TEMPLATES), the engine's domain file
`omega_collapse/memgoal/gc_domain/omega_d2.metta`, and the sensors in wmtm `tools/g1_sensors.py` and
`tools/g1b_sensors.py`. Scope 1.2 is not on this machine; it is quoted here as given in the order.
The engine calls relatedness "coherence".

| Move | Need | Source line | Changed? |
|---|---|---|---|
| DevelopNeglected | Novelty | "Develop {a}: {ta} Work out one concrete mechanism or consequence of it." | no |
| ConnectClusters | Relatedness | "Connect {a} and {b}: say one concrete way that "{ta}" bears on "{tb}"." | no |
| Predict | Uptake | "State a testable prediction of {a}: {ta}" | no |
| Objection | Closure | "State one counterexample to {a}: {ta}" | no |
| ReviveStale | Closure | "Answer the open question {a}: {ta}" | no |
| FarRecall | Coverage | "Relate this earlier point to the current discussion: {ta}" | was Novelty |

**FarRecall to Coverage: yes, with a limit.** Scope 1.2 says Coverage is discharged by "developing or recalling a
dormant item, which raises its STI". The domain file describes this move as "Bring back a dormant, distant memory into
the dialogue." Its text is an earlier memory item, so by design it brings back old content, while Novelty needs "a move
whose reply adds new atoms".

The limit is in the code. `coverage()` is the share of LTI held by resident items whose STI is below the median. It falls
only if the recalled item was below the median, crosses it, and holds more LTI than the item it displaces. The move
does not select for that: it picks among resident items with utility at or above the median, at random in arm R
(`drive_hook.py`, `_recall_text`) and by distance from the proposals in D2 (`drive_controller.py`). On small invented
stores with the real `coverage()` (`tools/g1_final_gate/coverage_constructed.py`):

| What happens in the store | Change in the Coverage deficit |
|---|---|
| dormant resident item with high LTI rises above the median | -0.40 |
| the same, with LTI equal to the others | 0.00 |
| the same, with lower LTI than the item it displaces | +0.40 |
| boost too small to cross the median, or item already above it | 0.00 |
| item from outside enters at the lower quartile (T2 flag on), LTI 0 | -0.17 |
| the same, entering with LTI 5 | +0.14 |
| item from outside enters at the top, LTI 5 | -0.23 |

So the deficit can fall, stay or rise after a correct recall. For that reason FarRecall is reported against Coverage in
row 2 but does not decide it (section 2). If M3 changes how recalled items enter, this table must be rerun.

**DevelopNeglected to Coverage: no.** Its target is an atom on the shared agenda, not an item in the agent's working
memory, so "a dormant item" in Coverage's sense is not what it selects. The draw also favours atoms with more
attention, not less (`omega_harness/drive.py`, `_draw`). Its text asks for a new mechanism or consequence, which is
Novelty's "adds new atoms". Moving it would also leave Novelty, a need the engine regulates, with no move.

Options if andy disagrees on FarRecall: (a) keep it on Novelty, although its text brings back old content; (b) leave it
out of row 2 without a report. Option (b) changes nothing in row 2's outcome. Option (a) does: under section 3, a clear
rise in novelty after FarRecall would fail Novelty, and so row 2. G1b showed such a rise (section 6).

## 2. Row 2

**Rule.** For each run, take the mean need change (after minus before) of the mapped move, and the mean change on the
same need of the comparison moves. The unit is the run; SE is the SD over runs divided by the square root of the runs.
- A move passes if its mean change is at or below -2 SE, and its mean difference from the comparison moves is also at or
  below -2 SE of that difference.
- Comparison moves are all moves not mapped to the need. For Novelty, FarRecall is left out too: it brings back old
  content by design, and keeping it could only make DevelopNeglected's comparison easier.
- Row 2 passes if each of novelty, relatedness, uptake and closure has a passing move, and none fails under section 3.
- FarRecall on Coverage is reported with the same figures and decides nothing.

**Chances for the exact rule** (`final_rule_sim.py`, 20,000 simulations each). "Alike" is the factor by which
likeness between moves in one run widens the variance; its true value is unknown.

| Case | 6 runs | 12 runs | 18 runs | 24 runs |
|---|---|---|---|---|
| effect 0.03, alike 1.5 | 0.17 | 0.54 | 0.80 | 0.93 |
| effect 0.05, alike 1.5 | 0.73 | 0.98 | 1.00 | 1.00 |
| effect 0.05, alike 2 | 0.56 | 0.93 | 0.99 | 1.00 |
| effect 0.05, alike 3 | 0.32 | 0.75 | 0.94 | 0.99 |
| effect 0.10, alike 3 | 0.97 | 1.00 | 1.00 | 1.00 |
| own effect 0.15, other moves 0.10, alike 2 | 0.60 | 0.93 | 0.99 | 1.00 |

With 12 runs and alike 1.5: no effect at all, 0 passes in 20,000; every move lowers every need by 0.10, 0 passes;
Predict does nothing and the rest have 0.10, 0.02; ReviveStale does nothing and the rest have 0.10, 0.97.

**Rejected rules** (`row2_calc.py`; these use only "at or below -2 SE", without the comparison; alike 1.5).

| Rule | Passes by luck, no effect | Passes when memory ignores the move and all needs fall by 0.05 (4 runs) | Passes if effects are 0.05 (4 runs) |
|---|---|---|---|
| at least 1 of 6 moves | 0.13 | 1.00 | 1.00 |
| at least 2 of 6 | 0.007 | 1.00 | 1.00 |
| at least 3 of 6 | 0.0002 | 1.00 | 1.00 |
| at least 4 of 6 | 0.000004 | 0.99 | 0.99 |
| at least 5 of 6 | under 0.000001 | 0.88 | 0.88 |
| all 6 | under 0.000001 | 0.47 | 0.47 |
| 3 of 4 engine needs | 0.00008 | 0.97 | 0.97 |
| each of 4 engine needs | 0.0000005 | 0.70 | 0.70 |
| each of 5 needs, with Coverage | under 0.000001 | 0.69 | 0.69 |

- The two right-hand columns are equal because, without a comparison, these rules can't tell the two cases apart. That
  is why the comparison is added.
- 1 to 4 of 6 can pass with two or more engine needs that no move lowers. 5 of 6 and 3 of 4 can pass with one.
- All 6 fails if one of two closure moves is weak, though the engine can still steer closure. It also needs FarRecall.
- Each of 5 needs would make a need decide that the engine doesn't have, on a sensor that can rise after a correct recall.

**Limits.** SDs and move counts come from G1b's R runs (3 agents, 200 rounds, first scoring); its means were not used.
The calculations assume normal errors, independent kinds, the same SD for comparison moves, moves in proportion to
agents, and the same spread for short and long messages. The replay feeds the memory real replies, so a difference between moves can
come from the reply's text as well as from how the memory treats it. Row 2 can't separate those.

## 3. A move that goes the wrong way

If a mapped move's mean change is at or above +2 SE, its need fails, and so row 2 fails, even if the need's other move
passes. Reason: the engine would choose that move to lower the need and would raise it instead. In practice this matters
for closure, the one need with two moves. FarRecall on Coverage is the exception: a clear rise is reported, and Coverage
may then not be used to choose FarRecall, but row 2 doesn't fail, for the reasons in section 1.

## 4. Pooling and number of runs

- **12 sealed R runs:** 2 for each of the 6 mixes of 2, 3 or 5 agents and short or long messages, 200 rounds each.
- In row 2 every run counts equally, so 5-agent runs don't outweigh the others. Results per mix are reported, not judged.
- Only sealed R runs decide. The original R runs are information only.
- A run with fewer than 10 moves of a kind is left out for that kind. A kind with fewer than 10 usable runs can't pass.
- Rows 1 and 3 are pooled as the present analysis code does it: over all moves, and over all agents.
- 6 runs are too few. 18 would raise the chance from 0.75 to 0.94 in the "alike 3" case, at half as much again in runs.
- Row 2's new rule needs new analysis code, written, tested and committed before any sealed run is replayed.

## 5. Rows 1 and 3

Word for word from the G1 order, unchanged:

> 2. G1 row 1: the share of each need's change explained by move kind (R runs), per need, with the pass mark: at least 10% for at least 3 of 5 needs.

> 4. G1 row 3: working-memory recency at round 200 (items from the last 20 rounds, out of 60), with the turnover flag if it is available. Pass: at least 20 of 60.

**M1's cases:** PENDING. M1 (t-2026-12-22-omega-collapse-memgen-spec) had not reached this machine when this was written.

**Row 1's reach** (`final_rule_calc.py`): expected share explained if only the mapped moves act, with G1b's SDs.

| Effect | Novelty | Relatedness | Uptake | Closure |
|---|---|---|---|---|
| 0.05 | 0.005 | 0.004 | 0.018 | 0.009 |
| 0.10 | 0.020 | 0.017 | 0.070 | 0.034 |
| 0.15 | 0.044 | 0.037 | 0.145 | 0.074 |
| 0.20 | 0.075 | 0.064 | 0.231 | 0.125 |
| 0.25 | 0.112 | 0.097 | 0.320 | 0.182 |

This share doesn't grow with the number of runs. Effects of unmapped moves can raise or lower it.

## 6. Disclosure

This is andy's second declared exception to decision 5. The first was G1b, the one sensor redesign after G1 failed.
Both were made after the results were seen. I ran G1 and G1b, and had seen all the results below when drafting.

| R runs | G1 | G1b | G1b corrected |
|---|---|---|---|
| Row 1 share: novelty | 0.0042 | 0.1654 | 0.1691 |
| relatedness | 0.0115 | 0.0049 | 0.0041 |
| uptake | 0.0084 | 0.0017 | 0.0010 |
| closure | 0.0089 | 0.0081 | 0.0079 |
| coverage | 0.0547 | 0.0547 | 0.0547 |
| Row 2, mean (SE): DevelopNeglected, novelty | +0.0043 (0.0021) | -0.0821 (0.0185) | -0.0864 (0.0183) |
| ConnectClusters, relatedness | +0.0011 (0.0028) | -0.0020 (0.0201) | -0.0029 (0.0192) |
| Predict, uptake | -0.0071 (0.0174) | -0.0012 (0.0096) | +0.0013 (0.0098) |
| Objection, closure | +0.0011 (0.0011) | +0.0233 (0.0154) | +0.0233 (0.0154) |
| ReviveStale, closure | +0.0024 (0.0010) | +0.0076 (0.0228) | +0.0152 (0.0215) |
| FarRecall, novelty | +0.0068 (0.0036) | +0.2639 (0.0249) | +0.2676 (0.0250) |
| Row 3, items of 60 | 1.89 | 2.42 | 2.42 |

All rows failed each time. In G1b only DevelopNeglected passed its row 2 test.

- **Coverage by kind:** I have not computed or looked at it. I had seen Coverage's overall row 1 share (0.0547), which
  says that kinds differ somewhat but not which ones or in which direction.
- I knew that FarRecall raised novelty in G1b when I left it out of Novelty's comparison. Leaving it out makes the test
  harder for DevelopNeglected, not easier.
- Moving FarRecall off Novelty takes a move that had clearly gone the wrong way in G1b out of row 2's decision. andy
  asked for the move after seeing that result. The reasons in section 1 don't use it, but the effect favours a pass.
- No map entry or number here rests on which moves passed. The map comes from section 1's sources, and the rule from the
  four needs in the engine's file.
