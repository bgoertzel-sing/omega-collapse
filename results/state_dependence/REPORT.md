# Does the best kind of move depend on the state of the talk?

**Verdict: NO.** G = -0.003, p = 0.49, and G was above 0 in 7 of 12 runs. YES needed G of at least 0.05, p below 0.05 and at least 8 runs.

G is how much more a policy that sees the state of the talk gains per turn than one that sees only the timetable, in SDs of the combined outcome C.

## Could the test have seen an effect?

Effects of known size were planted on shifted states, 100 sets per size:

| Planted gain | YES out of 100 | Mean measured G |
|---|---|---|
| 0 (nothing planted) | 6 | -0.001 |
| 0.05 | 46 | 0.063 |
| 0.10 | 93 | 0.143 |
| 0.20 | 100 | 0.284 |

So a gain of 0.10 or more would very likely have been found, while one of 0.05 would have been missed about half the time.

Measured G is larger than the planted gain. A check on 40 sets per size, made before the real run (`planted_gain_check.txt`), explains part of this: at 0.10 and 0.20 the timetable policy loses more to estimation error than the state policy does. Measured G was still 0.03 to 0.04 above the gain the learned policies really had, and I haven't explained that part. The detection rates may therefore be somewhat optimistic.

## Description only (not part of the verdict)

- **Single outcomes:** G was 0.001 for N (p = 0.78), 0.061 for T (p = 0.78) and -0.002 for U (p = 0.26). T's G is no larger than shuffled states usually give.
- **Timetable features dropped:** G was -0.040 when dropped from the Fixed model only, and -0.043 when dropped from both.
- **Spread between runs:** G per run went from -0.549 (dev3, seed 0) to 0.400 (dev1, seed 1).
- **Best kind by third of each state feature** (highest mean C, with no test of the differences):

| Feature | Low | Middle | High |
|---|---|---|---|
| s1, recent novelty | develop_neglected | objection | objection |
| s2, recent closeness to topic | objection | develop_neglected | develop_neglected |
| s3, recent similarity | objection | objection | develop_neglected |

The same two kinds lead in every third.

## What this doesn't show

- C measures what one turn does in the next round, on one topic, in old development runs. It isn't the direct test's score, and neither a YES nor a NO predicts that score.
- A YES would say that the best kind varies with these three state features. It wouldn't show that a goal system finds or uses that.
- A NO covers these three features, linear effects and effects of the size the planted sets could detect. It doesn't rule out smaller effects, other state features, or gains that build up over many turns.

## How it was done

- **Data:** the 12 development R runs in cos's step-1 result, each checked against its sha256 before use. `inputs.json` lists them. No other run was read.
- **Even draw:** `choose_kind_uniform` and `RandomKindDrive` have the same source at the start commit of all 12 runs, and draw with `rng.choice` over the admissible kinds. Counts of kinds used fit an even draw in every round (p: dev1 0.87, dev2 0.98, dev3 0.74, dev4 0.05, dev5 0.98, dev6 0.83).
- **Known answer:** the script reproduces step 1's per-kind means of N, T and U (largest difference 4e-09).
- **Rule:** as in the order; `core.py` holds it and `tests/test_state_dependence.py` tests it, including that changing the turn or anything after it leaves the state unchanged.
- **Order of work:** script and tests in 5aabd57, planted results in c3f777a, then one real run.

Choices the order left open:
- s1 for a turn with exactly ten utterances before it averages nine novelties, because a run's first utterance has none.
- "Rounds since the last recall move" counts recall moves by any agent, including earlier in the same round (0).
- Features are scaled once with pooled constants. A test shows this gives the same G as scaling on each fold's training runs.
- Planted effects use random kind weights in each set. The size is set against the best policy that knows only the timetable. Outcomes aren't rescaled after planting.
- 100 sets with nothing planted were added, to show false alarms.

Credit: outcome definitions, model pin and the step-1 result are cos's step-1 script and result (2026-12-28). Embeddings: BAAI/bge-small-en-v1.5.
