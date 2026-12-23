# F1: plan of one feasibility check of the need sensors

**Exploratory. andy allowed this one check knowingly, after the hard stop. It authorizes nothing: no gate, no T4, no T5,
no S2, and nothing sealed is opened.** This document is the plan. The check is a separate task.

## In plain words

G1 and G1b failed, and most of their sensors sat at exactly 0 or 1. This check asks one question: can a sensor for each
need move gradually, and fall when the agent makes the move meant to lower that need?

- We try 8 sensors, 2 per need. Practice conversations pick one per need. Those are then judged once, on 18 conversations
  that neither the sensors' author nor the memory's developer has read.
- A need passes if its sensor moves gradually, and the intended move lowers it by at least 0.05 on the 0-1 scale, clearly,
  and by at least 0.05 more than other moves do.
- A sensor that only follows time or message length must fail. Each sensor is therefore compared with a twin that sees
  the same memory with its words swapped at random. The response must be at least 0.05 stronger than the twin's.
- **Yes** = all four needs pass. **Partly** = one to three. **No** = none.
- 6 runs are far too few and 12 are too few in the cautious case, so we ask for 18.

## 1. Candidates

Code: `tools/sensor_check/sensors.py`, which is the exact definition. Every sensor reads one agent's working memory and
returns a deficit from 0 to 1 (high = unmet). Closeness is the cosine of two items' word sets, weighted so that rare words
count more; "cover" is the weighted share of one item's words found in another. Words come from WMTM's own tokenizer.

| Need | Candidate | The level is the average, over the agent's own items, of |
|---|---|---|
| Novelty | N-a | closeness to the nearest older item |
| | N-b | how worn its words are: a word in c older items counts c / (1 + c) |
| Relatedness | R-a | 1 - mean closeness to its two nearest older items |
| | R-b | 1 - how well it covers two older items that are unlike each other |
| Uptake | U-a | 1 - closeness of the nearest reply by another agent in the next round |
| | U-b | 1 - mean share of its words that those replies repeat |
| Closure (over all open items, not only own) | C-a | 1 - closeness of the nearest later item by another speaker |
| | C-b | 1 - best cover of the open item by one later item of another speaker |

An open item holds a question or an objection. The b candidates also weight items by their attention (STI).

**Constants.** One is tuned: the number of rounds after which an item's weight halves, from 1, 2 or 4. That gives 6 options
per need. Fixed: closure starts from 0.5 with the weight of half a fresh open item, so it is defined when nothing is open.

**Why they should move gradually.** Closeness is a degree, not a yes/no link, and each level averages several items whose
weights fade, so one more item shifts it. In long messages almost any two items share some word, which pinned G1's yes/no
links. Here common words weigh little, the amount shared counts, and N-b counts how often a word was used rather than
whether. This is an argument, not a result: section 3's spread marks test it, on long messages too.

## 2. Tuning

On the 12 practice runs, each option is scored with the marks of section 3. Options that miss a spread mark,
or have a run with too few turns to compare, are dropped.
Of the rest, the one with the lowest t of the "net" response (section 3) is chosen; a tie goes to the earlier one in the
order of section 1, then to the shorter half-life. If none is left, the need has no candidate and fails. The choice, code
hashes, memory commit and hashes of the practice transcripts go into a freeze file, committed before the judging
conversations are handed over. Only the four chosen options are judged, once.

## 3. Marks per need

**Which move, and why** (from the move texts in `omega_collapse/memgoal/moves.py`).

| Need | Intended move | Why | Left out of the comparison |
|---|---|---|---|
| Novelty | DevelopNeglected | asks for a concrete new mechanism or consequence | FarRecall: brings back old content |
| Relatedness | ConnectClusters | asks to link two named items | none |
| Uptake | Predict | a testable claim gives the others something to answer | none |
| Closure | ReviveStale | asks to answer an open question | Objection: opens an item |

Moves left out are reported. "Before" is read just before the agent speaks and holds everything up to the
previous round, the agent's own last message included; the new task hasn't touched it. "After" is the same agent's next
read, the first that holds its reply; for uptake the one after that, the first that holds the others' answers, since they
see a message a round later.

**(i) Spread.** Each mark must hold in at least 15 of the 18 runs (in tuning, 10 of 12):
- at most 10% of reads at exactly 0 or 1;
- at least 20 distinct levels, rounded to 0.01;
- a change of at least 0.01 on at least half the turns.

**(ii) Response.** Per run, three figures:
- own: mean change after the intended move;
- gap: own minus the mean change after the other moves, counting only turns where the intended move was allowed too;
- net: gap minus the twin's gap.

Each must average -0.05 or lower over the runs, and be below zero in a one-sided t test at 1% with the run as the unit.
Every run needs at least 5 intended and 5 comparison turns, otherwise the need fails. A clear rise after the intended move
fails and is reported as such.

- **Why 0.05:** it is a third of the 0.15 that the engine's file expects of a move. It is a judgement, not a measurement.
- **Why "allowed" turns:** if a move is only allowed when its need is high, the need tends to fall afterwards by itself.
- **Why the twin:** it keeps times, speakers, attention and message lengths and swaps only the words. A sensor that follows
  only those has the same gap as its twin, so its net is about 0.

## 4. Verdict

| Verdict | Needs that pass | What it means |
|---|---|---|
| yes | 4 | sensors of this kind can work for all four needs, on this memory, in replay |
| partly | 1 to 3 | only for the needs named |
| no | 0 | none of the chosen sensors met the marks |

No verdict starts further work by itself, and there is no second round of candidates.

## 5. Number of runs

**18 judging runs, arm R, 200 rounds:** 3 for each mix of 2, 3 or 5 agents and short (median at most 80 words) or long
(median at least 250) messages. All count equally. Results per mix are reported, not judged.

Chance of passing the response marks (`power.py`, seed 20261223, 20,000 simulations; one need: lowest to highest of the
four):

| True effect | Case | 6 runs: one need / all four | 12 runs | 18 runs | 24 runs |
|---|---|---|---|---|---|
| 0.075 | mild | 0.36-0.75 / 0.06 | 0.85-0.98 / 0.68 | 0.94-0.99 / 0.87 | 0.97-1.00 / 0.94 |
| 0.075 | cautious | 0.11-0.25 / 0.00 | 0.44-0.75 / 0.10 | 0.69-0.90 / 0.38 | 0.83-0.94 / 0.61 |
| 0.10 | mild | 0.66-0.96 / 0.37 | 0.99-1.00 / 0.98 | 1.00 / 1.00 | 1.00 / 1.00 |
| 0.10 | cautious | 0.25-0.50 / 0.01 | 0.75-0.96 / 0.50 | 0.94-1.00 / 0.88 | 0.99-1.00 / 0.98 |
| 0.15 | cautious | 0.61-0.89 / 0.27 | 0.98-1.00 / 0.97 | 1.00 / 1.00 | 1.00 / 1.00 |

If the effect isn't real, one need passes with 18 runs in at most 0.1% of simulations (no effect, or every move lowers the
need by 0.10), 0.7% (an effect of 0.10 that the twin shows too) and 1.8% (a true effect of 0.02). All four never passed.

So 6 runs are not enough, and 12 only if the noise is mild. 18 give a good chance from a true effect of 0.10. A true effect
of exactly 0.05 passes at most about 0.39 of the time per need, however many runs: the mark is on the measured mean.

**Assumed, not measured for these sensors:** the spread of changes and the number of moves (G1b's published R-run figures,
for other sensors); mild = likeness of turns within a run widens the variance 1.5 times and the true effect varies by SD
0.02 between runs, cautious = 3 times and 0.05; normal errors; needs independent; twin noise independent of the sensor's;
spread marks met; all other moves count in the comparison. The judge compares only turns where the intended move was also
allowed, so there are fewer. With an effect of 0.10, the cautious case and 18 runs, all four pass in 0.83 of simulations if
half of those turns remain and in 0.69 if a quarter do (instead of 0.88). In G1b the largest fall after an intended move was 0.082 (0.086 corrected), so 0.10 is not a
given.

## 6. How the check runs

1. The memory is the reviewed final commit of M3, turnover flag on. Without a passing commit the check doesn't run.
2. Canary: `canary.py`, invented dialogues of 3 and 5 agents with known answers through the exact path. Then one practice run as a pilot,
   timed.
3. `read_memory.py` replays the 12 practice runs; `run.py tune` writes the freeze file; it is committed.
4. Only then does protocosmo hand over the 18 judging conversations. They are on topics other than the practice ones.
5. `read_memory.py` replays them; `run.py judge` gives the verdict once.

The memory takes new messages in only while it answers a prompt, together with items recalled for that prompt. So each read
is a side read: a copy of the agent's memory gets one fixed neutral prompt, may take in as many new messages as there are
agents (the default is 3, too few for 5 agents), is read and is thrown away. The replay itself goes on unchanged. The
sensors therefore see the memory as it stands after a neutral prompt, not after the agent's real task. **The reader refuses
a run in which more than 1% of the reads after round 1 lack any message of the round before**, and reports both shares:
any message, and the agent's own. This counts as a reader gap, handled as below.

The memory stores double quotes and backslashes escaped; the reader undoes this before it matches an item to its turn. For
each run it reports the share of resident items that match no turn, and the share that are bare copies of a turn's text
(none in the canary; a copy wouldn't be used). The memory also holds the task prompts an agent was
given; they are no one's message, so no sensor uses them, and their share is reported separately. A prompt is recognised
only by matching a prompt that agent was given earlier in the run. **It refuses a run in which more than 1% of the resident
items, summed over all reads, are none of these.** Such a gap is a fault of the reader, not of the conversation: in practice it
is fixed before the freeze; in judging the check stops as "not finished", and the run is not replaced.

The code refuses a changed file, another memory commit, a practice transcript among the judging runs, a wrong number or mix
of runs, a run that ends before round 200, a skipped memory phase, a move that the run's own log didn't allow, and a second
result file. A judging run refused for its own faults (not for a reader gap) is replaced by a new one of the same mix, before any level is computed.
Stored reads hold word lists, so they stay out of the repository.

**Time limit: 48 hours of machine time on vm3**, from the first practice replay to the verdict. Expected: about 31 to 49
core-hours of replay for the 30 runs, plus scoring. That is 14 to 22 core-hours from M1's measured 25-40 minutes per 3-agent
run with the flag on, scaled by agents, times 2.2 for the side reads (measured once, on 60 invented rounds with 3 agents).
So at least two replays must run side by side to stay inside the limit. M3, 200 rounds or 5 agents may be slower; the pilot shows it. Making the judging conversations is not included. If the limit is
reached, the check ends as "not finished", without a verdict and without an extension.

## 7. What the replay can't tell apart

- **Memory or text.** The replay feeds the memory real replies. A fall after a move can come from the words of the reply or
  from how the memory treats it. The twin removes time, length and attention, not this. A pass says that the sensor sees
  the move through this memory, not that the memory did something with it.
- **Steering.** Moves were random and the sensors didn't choose them. A pass doesn't show that an engine using them would
  behave better.
- **Meaning.** The sensors compare words. A reply that repeats words without engaging can count as uptake or an answer.

## 8. Disclosure

- I (OmegaRunner2) ran G1, G1b and the corrected G1b and know that all failed. I know every published figure, including the
  effects by kind of move, and wrote the final gate draft that andy rejected on 2026-12-23.
- Levels I had seen: G1b's D2g reads at exactly 0 or 1 (relatedness 99.4%, closure 98.0%, uptake 74.5%), the resting means,
  and M1's pooled levels for 2, 3 and 5 agents. The candidates were designed to avoid that failure.
- Conversations: during G1 and G1b I saw excerpts of notes and messages from those four runs. While writing
  this disclosure I searched my own old logs and saw some of the same excerpts again. For this plan I
  opened R_s0's controller log and printed its record count, one record's field names and its event, round, turn and
  speaker.
- I have not read the practice conversations. I know the 12 practice topics, which are listed in `docs/MEMGEN_SPEC.md`.
- No effect by kind of move was computed from any run for this plan. The power script uses G1b's published spreads and
  counts, not its effects.
- 18 runs were chosen after seeing the power table; my first draft had 12.
- M3 is developed on the practice conversations, so tuning on them may look better than judging will.

## Credit

OmegaRunner and protocosmo: M1's replay loop and fixed clock (`tools/memgen/replay.py`). The question and objection patterns
are from `tools/sensor_replay/units.py`. The tokenizer is WMTM's.
