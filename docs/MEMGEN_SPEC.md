# M1: the test for a general memory (omega-collapse)

Status: definitions and marks FIXED at the commit that adds this file, before any replay was scored.
Code: tools/memgen/measures.py (measures, window, cap), replay.py (read log), plant.py (overlay plants),
score.py, run_replays.sh. Tests: tests/test_memgen_measures.py, tests/test_memgen_plant.py.

## 1. What is scored: the read log

A memory is scored only from its read log: one row per main turn of an agent (the first record of that speaker in a
round), taken right after the provider's context_for and before the turn is produced:

    {"agent", "round", "turn" t, "heard", "resident", "shown", "n_items"}

All lists hold transcript record numbers. heard = records before t that the provider was allowed to give this agent
(others' records of the current round that the provider holds back until the agent has spoken are not heard yet);
resident = records held in the agent's memory (its working-memory items, mapped back by their
"[round R] SPEAKER: <first 40 characters>" prefix); shown = records whose line is in the context text the agent is
given; n_items = all items held, including ones that are no transcript record. For a planted record only its code
word counts: it is resident if the code word is in an item, shown if the code word is in the context text itself,
so a line clipped before the code word does not count. No embedder is used to score.

## 2. Measure (a): recency, "the memory keeps up"

For each read with at least 60 heard records: r = |newest 20 heard records ∩ resident| / 20. recency(agent) = mean r
over that agent's reads. Reads with fewer than 60 heard are skipped, because a memory of 60 can hold everything there.

Cap: any read with more than 60 items held or shown (n_items, resident or shown) makes the run invalid for (a) and
(b). Without the cap a memory that never forgets scores 1.0 on (a) (Useless-if U1; tests
test_never_forgetting_store_fails_a, test_frozen_store_at_the_cap_fails_a).

## 3. Measure (b): relevant old ideas, "recalled and kept long enough to be used"

A callback is known by construction: {agent A, item i, callback c}. Record c refers to the older record i, and
i is at least 60 messages old when A first hears c (refused otherwise). t1 = A's first read whose heard contains c;
t2 = A's next read.
- recalled = i is shown at t1.
- used = i is shown at t1 AND at t2 (the order's "in the context shown at that turn, and still there at the
  agent's next turn").
used_rate = used callbacks / all callbacks. Recalled-only is reported as a diagnostic, never scored.
"Matters now" is never judged by WMTM's own embedder: it is fixed by how the callback was planted.

### Overlay plants (existing transcripts, acceptance 3)

On finished transcripts, plant.py appends an invented code word ("ZQ" + 6 letters from sha256(transcript sha, k))
to record i and, 80-110 records later, a callback to record c that names three of record i's rarest words of 7+
letters and asks for the reference code. Pairs every 45 records from record 130; scored for every agent except the
callback's speaker. Limits, stated plainly: the agents never reacted to the callback; the cue shares words with
the item, so the overlay tests recall by content overlap, not by paraphrase; the code word sits at the end of the
item, where long-message clipping can cut it. These limits do not apply to the generated sets (section 7).

## 4. The comparison window

window_log replaces resident and shown with the newest 60 heard records at every read. By construction it scores
1.0 on (a) and 0 on (b): a planted item is at least 60 messages old when its callback arrives (U1 check: the window
must fail (b); test_window_fails_b_and_is_full_on_a).

## 5. Marks

| Measure | Mark | Reason |
|---|---|---|
| (a) recency | every agent >= 0.90 in every run, and no read over the cap | Holding the newest 20 of 60 slots is always possible; 0.90 allows on average 2 of the newest 20 to be left out (a memory may drop a contentless turn). A frozen store scores near 0 and a never-forgetting one is invalid. |
| (b) used_rate | >= 0.50 pooled per group, with at least 20 callbacks per group | Chance is tiny: with 15 shown lines out of 300-900 heard records, a random choice shows a given item with p <= 0.05 and keeps it at the next read with p < 0.003; the window scores 0. 0.50 asks that most relevant old items both come back and stay, but leaves room for callbacks that are hard by design (no shared words in the generated sets). |
| cap | no read with more than 60 items | The comparison window's size; the test is about choosing what to keep. |
| replay | budget_trips = 0, byte-identical read log on a second run | Section 8. |

Neither mark was set from a replay of WMTM: they were committed before any replay was scored.

## 6. Group rule

Groups are agent count (2, 3, 5) x message length (short: median <= 80 words; long: median >= 250 words), six
groups. A memory passes M1 only if every group passes both marks: (a) in every run of the group, (b) pooled over the
group's callbacks. A group that cannot be run or scored as written is reported as failed-not-evaluable, with the reason,
never dropped. (a) does not change strictness with group size: it counts heard messages, not turns. (b) counts
callbacks, and each group gets the same number of callbacks planted.

## 7. Conversations to generate, split, commitments

(Filled in at the next commit: topics per set, counts per group, rounds, callback planting in the conversation,
arm R format, harness needs for 2 and 5 agents, salted sha256 commitments.)

## 8. Repeatable replay (order item 7)

T2's review found results that shifted with machine load: WMTM skips phases once its 20 s time_budget or 15 s
cycle_budget is spent (wmtm/api.py:51-52, _budget_ok at :271), and those budgets read the wall clock. replay.py
replaces time.time, time.monotonic, time.perf_counter and the journal's datetime with one counter that advances 1 ms
per call, before the run starts; PYTHONHASHSEED=0; torch on one thread; the provider re-reads the journal every call
(journal_refresh_interval=0, wmtm_memory.py), so no refresh depends on time either. A budget then measures clock calls,
not seconds, and machine load cannot change which phases run. Every "over budget" answer is counted (budget_trips);
a replay with budget_trips > 0 is invalid. Shown: section 9.

## 9. Results on existing transcripts (acceptance 3, 6)

(Filled in from the final runs.)
