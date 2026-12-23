# M1: the test for a general memory (omega-collapse)

## Summary for andy (plain words)

What is measured. We replay a conversation through an agent's memory and look, at each of the agent's turns, at
two things. (a) Recency: of the 20 newest messages the agent has heard, how many does its memory hold? A memory that
keeps up holds nearly all of them. (b) Old ideas that matter now: we plant an old fact (with an invented code word)
and, much later (more than 60 messages on), a question that needs it. The memory passes a planted case only if the
fact is in what the agent is shown when the question arrives AND still there at the agent's next turn. Which old
fact matters is fixed by how we planted it, never judged by the memory's own embedder. A memory may hold at most 60
items, the size of the comparison window; holding more makes the run invalid, so "never forget anything" cannot
pass (a).

The comparison. A plain "last 60 messages" window gets (a) right by construction and (b) always wrong, because every
planted fact is older than 60 messages. A general memory has to do both.

The marks. (a): every agent at least 0.90 in every run. (b): at least half of the planted cases recalled and kept,
pooled per group, with at least 20 cases per group. They were fixed before any replay was scored, and every one of
six groups (2, 3 or 5 agents; short or long messages) must pass both; a group that cannot be scored counts as a
failure, with the reason.

The split. Development conversations (12 runs on 12 listed topics) go to the developer. A sealed set (36 runs,
6 per group, 36 other topics) stays with me; only salted hashes of its topics and transcripts are committed, so it
can be checked later but not read or guessed now. Replays are made repeatable by replacing the clock with a counter,
so machine load cannot change the result.

Open for you: two G1 rows do not carry over to 2 or 5 agents as written (section 10, Q1 and Q2).

Status: definitions and marks FIXED at the commit that adds this file, before any replay was scored.
Code: tools/memgen/measures.py (measures, window, cap), replay.py (read log), plant.py (overlay plants),
score.py, run_replays.sh. Tests: tests/test_memgen_measures.py, tests/test_memgen_plant.py,
tests/test_memgen_replay_mapping.py.

## 1. What is scored: the read log

A memory is scored only from its read log: one row per main turn of an agent (the first record of that speaker in a
round), taken right after the provider's context_for and before the turn is produced:

    {"agent", "round", "turn" t, "heard", "resident", "shown", "n_items"}

All lists hold transcript record numbers. heard = records before t that the provider was allowed to give this agent
(others' records of the current round that the provider holds back until the agent has spoken are not heard yet);
resident = records held in the agent's memory (its working-memory items, each mapped back to at most ONE record and
each record to at most one item: an item maps to the record whose whole line "[round R] SPEAKER: text" or bare text it
equals, raw or in WMTM's escaped form, or, if WMTM stored it shortened, whose line or text starts with it (at least
100 characters); identical lines are shared out in transcript order); shown = records shown in the context text the
agent is given, matched line by line: each item line of the context (the tag removed; the "[recent focus]" label line
is no item) is matched to the records before t whose line or bare text it fits, raw or WMTM-escaped: equal; or, for a
line WMTM cut and ended with an ellipsis, starting with its full visible prefix; or, for a line WMTM printed as
head + " … " + window (wmtm/context.py _clip with request terms), starting with the head and holding the window after
it. A line that fits exactly one record shows that record; a line that fits more than one is AMBIGUOUS and shows none;
a line that fits none (an item that is no transcript record) is unmatched. The log counts both per read
(ambiguous_lines, unmatched_lines). n_items = all items held, including ones that are no transcript record
(unmapped_items in the log). So |resident| <= n_items always; the scorer refuses a log where it is not.
(Correction after review 1: the first version mapped by the 40-character prefix "[round R] SPEAKER: <40 chars>",
so two records of one speaker in one round with the same opening made one item count as two records, and items held
escaped or shortened were missed. Tests: tests/test_memgen_replay_mapping.py.) (Correction after answer 3: the
review-1 version took shown = records whose first 200 characters occur in the context text, on the premise that WMTM
shows at most 200 characters of a line; that was WMTM rc2's limit, not 65cb77a's (see "What WMTM shows of a line"
below). WMTM prints most long
lines as head … window, so that version missed every such line: on the first 300 records of R_s0 (flag off) it found
388 of the 798 matched lines, which is why its shown sets differed from the 40-character version in about 90% of
reads. Shown enters no mark for unplanted records (only the cap, which 15 lines cannot reach); planted records were
and are scored by their code word alone. Tests: tests/test_memgen_shown_lines.py; hand check of 20 reads:
results/memgen/shown_check.) For a planted record only its code
word counts. It is resident if its own item (the item mapped to it) holds the code word; otherwise if an item mapped
to NO record holds it (an item WMTM derived, for example a "MemoryCluster wmtm-enrich" item), each such item counting
for at most one planted record, taken in transcript order; an item mapped to another record (for example a reply or
an agent's own pending turn that quotes the code word) never makes it resident. So every resident record, planted or
not, has an item of its own, and |resident| <= n_items holds. It is shown if the code word is in the context text
itself, so a line clipped before the code word does not count. A planted record resident by a derived item lets that
item count in unmapped_items too, so resident + unmapped_items can exceed n_items by one per such record (review 2
found it in 13 reads each of R_s0 and D2g_s0 flag on). The planted rule touches the held diagnostic (section 3) and
mark (a) (a planted record among the newest 20 heard counts there like any record); not mark (b), which uses shown
only. (Correction of 2026-12-24, cos answer 1 on the practice batch-1 task: the earlier text made a planted record
resident if its code word was in any item, and said this touched only the held diagnostic. An item quoting another
record's code word, or a derived item holding two code words, then counted for two records, and measures.over_cap
refused the read logs of practice runs D2s_1 and D3s_1 (more resident records than items in 9 and 199 reads). The new
resident sets are subsets of the old ones, so (a) can only stay or go down; shown, the marks, the cap and
measures.py are unchanged. No design had been scored on a practice run when the rule changed. Code:
tools/memgen/replay.py planted_resident; tests: tests/test_memgen_planted_resident.py.) No embedder is used to
score.

What WMTM shows of a line (65cb77a: wmtm/context.py render_ranked and _clip; wmtm/runtime_config.py
context_item_chars = 600, context_total_chars = 6000, context_max_items = 15). With n lines shown, each line gets
max(250, min(600, 6000 // n)) characters, so 400-600 at the default 15 lines and never fewer than 250; only the last
line can get less, what is left of the 6000 (at least 120), and a "[recent focus]" line gets at most 300. A longer
line is printed either cut (its first n-1 characters + "…") or as head + " … " + window. The second form needs
request terms, a rel score on the item (render_ranked passes terms only then), n >= 160, and a best window starting at
n/3 or later; otherwise the cut form is printed. On the whitespace-collapsed line, head = the line up to and including
the first ". " found by find(". ", 0, 90), used only if it starts at index 20 or later; since both characters must lie
in the first 90, the period is at index 88 at most. Otherwise (no such ". ", or one before index 20) head = the first
60 characters, cut before their last token. window = the span with the most request-term weight, which can be
anywhere in the line. Every form starts with the head (the cut form keeps at least 119 characters), and any later part
is shown only when the window lands on it. tools/memgen/plant.py head() copies this rule, and in_head() applies it to
a record's line as WMTM stores it (escaped as replay.py esc()); tests/test_memgen_plant.py checks both against
WMTM's _clip, at the boundary (period at index 87-88 shown, 89-90 hidden) and on 400 random lines. (The 200-character limit
stated in earlier versions of this file was WMTM rc2's, kept only in the comment on context_item_chars; review 2
measured 300-600-character lines on the replay path.)

## 2. Measure (a): recency, "the memory keeps up"

For each read with at least 60 heard records: r = |newest 20 heard records ∩ resident| / 20. recency(agent) = mean r
over that agent's reads. Reads with fewer than 60 heard are skipped, because a memory of 60 can hold everything there.

Cap: any read with more than 60 items held (n_items, counted by item, not by matched record) or more than 60
records shown makes the run invalid for (a) and (b); the scored "valid" is "no budget trip AND no read over the cap". Without the cap a memory that never forgets scores 1.0 on (a) (Useless-if U1; tests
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

On finished transcripts, plant.py puts a sentence with an invented code word ("ZQ" + 6 letters from sha256(transcript
sha, k)) at the start of record i and, 80-110 records later, a callback at the start of record c that names three of record i's rarest words of 7+
letters and asks for the reference code. Pairs every 45 records from record 130; scored for every agent except the
callback's speaker. Limits, stated plainly: the agents never reacted to the callback; the cue shares words with
the item, so the overlay tests recall by content overlap, not by paraphrase. score.py also reports
held_rate_diagnostic (the item resident at t1 and t2, whether shown or not), so that showing and keeping can be told
apart. These limits do not apply to the generated sets (section 7).

Correction, made after the first overlay replays were scored (disclosed in section 9): the first version appended the
fact and the callback at the END of the records. In those replays (6 scored logs: R_s0 and R_s1 with both flags,
D2g_s0 and D2g_s1 flag off; 158 cases on 55 planted facts) the code word was shown at the callback in 0 cases, though
the planted item was held at the callback and at the next read in 15 of them (scratch logs, outside the repository,
listed in the result report). That 0 was an observed result, not a property of WMTM: dev6 messages are 600-1900
characters and WMTM 65cb77a prints a line in 250-600 characters (section 1, "What WMTM shows of a line"), so an
end-placed fact is shown only when the request-relevant window lands on it, which it can. (Corrected after review 2:
versions up to 250a3bf said WMTM shows at most 200 characters of a line, so the facts could never be shown and (b) was
0 by construction. 200 is WMTM rc2's limit, not 65cb77a's.) The overlay now puts the fact and the callback first: the
fact sentence "Reference code ZQ... for this point." is the line's first sentence and ends at character 56-58 of its
line (first ". " at index 55-57) on all 55 dev6 plants, so the code word is inside the head that every form of a
shown line includes and a shown line always shows it (in_head() true on all 55; overlay() now refuses a plant for
which it is not). This is what section 7
requires for the generated sets. tests/test_memgen_plant.py checks it with WMTM's own _clip at 120-600 characters and
several request terms. Marks, plant positions and code words are unchanged.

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

Model: DeepSeek (deepseek-v4-flash) on the hive endpoint, agents and referee, as in omega_harness/s1_run.py. $0.

Groups: 2, 3 and 5 agents x short (instruction: at most 60 words; group valid if median <= 80) and long (250-350
words; valid if median >= 250, the length of the dev6 runs, median 285-345). Six groups. 200 rounds per run (the
G1 rows are read at round 200; the chief of staff's plan for sealed R runs).

| Set | Runs per group | Runs | Topics | Who sees it |
|---|---|---|---|---|
| development | 2 | 12 | 12, one per run, listed below | OmegaRunner (the developer) |
| sealed | 6 | 36 | 36, one per run, none shared with development | only this account, until opening |

Sealed set sized for marks (a) and (b) alone, after the G1 gate was rejected: docs/MEMGEN_SEALED_SIZE.md.

Why 6 sealed runs per group: docs/MEMGEN_SEALED_SIZE.md (sized for marks (a) and (b) alone; the 4 / 3 / 2 R runs
of 200 rounds with 2 / 3 / 5 agents that G1 row 2 asked for, section 10, are covered too). Measure (b) gets
12 callbacks per run, both sets: 72 per group in the sealed set, 24 in the development set (mark needs 20).

Development topics (avoiding the order's excluded areas): designing a fair exam for a programming course; whether a
small software team should rewrite a legacy system; teaching children to read maps; how a self-driving car should
choose in an unavoidable accident; reducing medication errors in hospitals; whether translation apps make learning
languages unnecessary; designing a cooperative board game; preserving old family photographs and letters; organising a
research lab's shared data; rules for a fair online debate forum; choosing materials for a house in an earthquake
zone; judging a science fair. Sealed topics are chosen at generation time, under the same exclusions, by the holder
of the sealed set, written only to a folder outside the repository that only that account can read (mode 700),
and never named, hinted at or counted by theme in the repository, a report or a message.

Callbacks during the conversation (both sets): before a run, the holder writes 12 fact/callback pairs for its topic.
A fact is a short claim with an invented code word ("ZQ" + 6 letters), stated in the FIRST sentence of that agent's
message in round r_i, placed so that the code word is inside the head WMTM prints in every form of a shown line
(section 1) and clipping cannot hide it. On the record's line "[round R] SPEAKER: text" as WMTM stores it, the line's
first ". " must start at index 20-88 and the code word must end before it: the fact is the message's first sentence,
about 60 characters of message text at most, with no ". " before the code word (no abbreviation such as "e.g. " or
"Dr. ", which would end the head early). The check is plant.py in_head(), copied from WMTM's _clip; a sentence that
merely ends within the first 90 characters is not enough (a period at index 89, or an inner ". ", hides the code word
in the head … window form) (added after the end-placed overlay replays of the development runs showed
planted items held but never shown, 0 of 158 cases; the marks are unchanged); the callback is a question about that claim, written with NO content word in common with the fact (checked by
script: lowercased words of 4+ letters, stop words removed), posted by the referee as a moderator record in round
r_c, with at least 80 records between them (so the fact is 60+ messages old for every agent; callbacks() refuses a
pair that is not).
Every agent other than the fact's speaker is scored on it (measure (b), section 3); shown = the code word is in that
agent's context text. Pairs are spread evenly over rounds 40-190 so every callback has two later reads.

How these plants are made (harness options added by t-2026-12-23-omega-collapse-memgen-harness; offline-tested with
the harness mock only, no endpoint run yet; the pilot checks them on the endpoint):
(1) Plan file. One JSON file per run, written by the holder before generation (format and rules: tools/memgen/plan.py):
{"agents": N, "pairs": [{"code", "fact", "callback", "speaker", "r_i", "r_c"}, ...]}, speaker = 0-based index into
the run's agents in creation order (the mapping log's last block). `python tools/memgen/check_plan.py PLAN --agents N`
checks it before generation, and `s1_run.py --plan PLAN [--plan-range 40,190]` checks it again and refuses to start
on any problem: code word ZQ + 6 capital letters, distinct, once in its fact, in no callback; the fact one sentence
(ends with ".", no inner ". ", no line break) with the code word inside WMTM's head on its record line (plant.py
in_head on "[round r_i] XXXXX: <fact> ..."); no shared content word (lowercased words of 4+ letters, stop words and
the code word removed); gap (r_c - r_i) x agents >= 80 (each round holds at least one main turn per agent); rounds in
[40, 190] with 190 <= rounds - 2; spread, for any number K of pairs: no two facts and no two callbacks share a round,
and no ceil(151 / K) consecutive rounds of [40, 190] are without a fact or a callback (so both facts-then-callbacks
and facts every ~10 rounds with callbacks 40 rounds later pass; tools/memgen/plan.py even_rounds, sizing_rounds).
The checker prints pair numbers and rules only, never plan text.
(2) The fact. In round r_i the fact's speaker's main-turn request gets the line "Begin your message with this exact
sentence: <fact>" (in --length long runs the line FACT_INSTRUCTION_LONG of omega_harness/memgen.py + <fact> instead,
cos note 12-23 on M2a: long replies ran the fact on past its full stop) after its last user message (after a move task; a move-hook redo gets it too). The model writes the
message; the harness never edits it. Before the reply is recorded it is checked: it must start with the fact sentence
and in_head(record, code word) must hold; otherwise the run stops, status failed, error "PlantRefused: pair k: round
r agent i: <which check failed>" (no text).
(3) The callback. At the END of round r_c (after every agent's turns of that round) the harness writes one record with
speaker MODERATOR and the callback text through the same record path as every turn (transcript.jsonl with the next
turn number and move null; memory_provider.observe for every agent; move_hook.after_utterance), gives it to every
agent's vendored memory as an incoming message "MODERATOR: <text>" and prints it in transcript.txt. Every agent hears it
before its main turn of round r_c + 1, so t1 is that turn and t2 the one in round r_c + 2. Before writing it the
records between the fact's record and the callback are counted; fewer than 80 stops the run (PlantRefused).
A planned run writes memgen.json (plan sha256, agents, per pair the fact and callback record numbers and the records
between them; no text) and plants.json (one plant per agent other than the fact's speaker: item = the fact's record,
callback = the MODERATOR record; tools/memgen/plan.py plants_from_transcript). run_replays.sh uses a run's plants.json
when it has one, and replay.py --generated scores those plants on the generated transcript as they are, with no
overlay. replay.py gives MODERATOR no memory and no read row (every agent observes its records); measures.py and
score.py ignore any read row or plant whose agent is MODERATOR, so it has no recency row and no callback row.
(4) Length. `--length short|long` adds "Length: write at most 60 words in each message." or "Length: write 250 to
350 words in each message." to every agent's system prompt (main and reaction turns) and sets the reply cap to 160 or
640 tokens (about 1.3 tokens a word plus headroom: an assumption, not measured on the endpoint; chat_stats.json
length_cut shows whether the cap cuts replies); not with --max-tokens. After the run the median words per agent record
(MODERATOR excluded) is checked against the group's limit (short <= 80, long >= 250); outside it the run's status is
failed with "length check: ...", and flags.json memgen.length_check records the numbers.
(5) Launcher. `python tools/memgen/launch.py RUNS.json --root DIR --jobs N` runs a list of s1_run runs N at a time
into DIR/<id>. A run with flags.json is finished and never started again; a folder without it (a killed run) is moved
to DIR/<id>.killed-<k> and the run starts again from round 0 (a plan's state is not resumable). Its log
(DIR/launch_log.jsonl, also printed) holds per run only the id, event, time, wall seconds, exit code, status, rounds,
records and the chat_stats.json counters (calls, tokens, rate_limited); each run's console output goes to
DIR/<id>.console.log. Run ids must not name a topic.
Shared endpoint key: --jobs defaults to 2 and is refused above 4. After an HTTP 429 a run waits 2, 4, 8, ... s (at most
120 s, longer if Retry-After asks), growing with each 429 and halved after a successful call
(omega_harness/hive_endpoint.py wait_429; tested with a mocked endpoint in tests/test_endpoint_backoff.py).
EMBEDDING_BASE_URL and EMBEDDING_API_KEY are read from the environment only: a run list with a non --mock run is
refused when either is unset, a run list whose arguments contain the key is refused, and neither reaches the log.
With none of these options s1_run gives the same output as before on the mock (results/memgen/harness/a1).
The overlay plants of sections 3 and 9 are unchanged and still used on finished transcripts.
wmtm tools/g1b_replay.py (main 6d984f7, the same file as 65cb77a) takes every speaker of transcript.jsonl as an agent,
MODERATOR included: see results/memgen/harness/g1b_check for what that does on a generated run.

Arm R runs: the harness's arm R output, the format wmtm tools/g1b_replay.py reads: RUN_DIR/transcript.jsonl (run_id,
arm, round, turn, speaker, text, move {kind, task, hide_current_round}), flags.json (topic, seed, rounds),
omega_run.json.

Harness for 2 and 5 agents: at base 43b0b76 three places fixed the count at 3:
vendor/semantic-collapse-replication/simulation/runner.py:138-146 (fresh mode creates exactly three names),
omega_harness/patch.py:139 (agent_models had to have 3 ids) and omega_harness/s1_run.py:185 (passed (model,) * 3).
This task adds s1_run.py --agents N (2-5, default 3) and patch.py _install_agent_count, which cuts or extends the
vendored fresh agent list to N (extra names from the same seeded random stream) and rewrites the mapping log for
resume; the vendored code and the 3-agent path are unchanged (tests/test_agent_count.py). Offline mock arm R runs
of 3 rounds (s1_run --mock reference --agents N) completed with 2 agents (12 records, 2 speakers) and 5 agents
(75 records, 5 speakers). The memory provider (WMTMMemory) and replay.py already take any agent list. The vendored
runner still prints "Fresh mode: randomly created 3 Agents" whatever N is (a hard-coded string in
vendor/semantic-collapse-replication/simulation/runner.py:150, left unchanged); count the agents from the transcript's
speakers or from the mapping log, never from that line.

Runs with 2 or 5 agents made before commit 2fecd46 are invalid and must not be used. omega_harness/shared.py was a
fourth place tied to 3 agents: it stored the names before patch.py cut or extended the list. With 2 agents the memory
and the drives got a third agent that never speaks; with 5 agents two speakers had no memory or drive, and the pilot's
first 5-agent run stopped with an error before its first record. This includes the 2- and 5-agent mock runs named
above: their record and speaker counts hold, their memories do not. Since 2fecd46 the names are taken after the list
is final, fresh and resumed (tests/test_agent_names.py: 2, 3 and 5 agents). 3-agent runs are not affected: a 3-round
mock arm R run is byte-identical before and after. Check for every run: the folders in RUN_DIR/armr/agents are exactly
the transcript's speakers.

Commitments (acceptance 4): at generation time the holder draws a 32-byte salt (secrets.token_bytes) and keeps it in
the sealed folder. For every sealed run it commits, in results/memgen/sealed/COMMITMENTS.json on the branch, before
the developer's freeze: run id, group, sha256(salt || topic text in UTF-8), sha256(salt || transcript.jsonl bytes),
sha256(salt || pairs file bytes). Only hashes, run ids and group labels are committed: no topic, length or theme.
Opening: the holder publishes the salt, topics, transcripts and pairs; anyone recomputes every hash. The development
set is committed in the clear.

## 8. Repeatable replay (order item 7)

T2's review found results that shifted with machine load: WMTM skips phases once its 20 s time_budget or 15 s
cycle_budget is spent (wmtm/api.py:51-52, _budget_ok at :271), and those budgets read the wall clock. replay.py
replaces time.time, time.monotonic, time.perf_counter and the journal's datetime with one counter that advances 1 ms
per call, before the run starts; PYTHONHASHSEED=0; torch on one thread; the provider re-reads the journal every call
(journal_refresh_interval=0, wmtm_memory.py), so no refresh depends on time either. A budget then measures clock calls,
not seconds, and machine load cannot change which phases run. Every "over budget" answer is counted (budget_trips);
a replay with budget_trips > 0 is invalid. Shown: section 9.

Repeatable per machine, not across machines: the embedder's floating-point results differ slightly between CPUs, and
review 1 found 2-3 of 183 reads whose shown set differed by one record on another host (scores equal there). So all
sealed replays, of every memory version compared, run on ONE fixed machine (named with its CPU model in the sealed
results), with the pinned bge cache and the environment of run_replays.sh; a number from another machine is not
compared with them. The cap trusts the provider: n_items is what its items() reports, so a memory version that kept a
hidden store and reported 60 would pass it. The holder therefore runs the sealed replays only against a provider
version whose code they have read (commit named in the sealed results).

## 9. Results on existing transcripts (acceptance 3, 6)

(Filled in from the final runs: results/memgen/a3 and results/memgen/a6, replay code b7512f3: one-to-one item
mapping after review 1, line-based shown after answer 3.)

Input: the four development-round-6 transcripts R_s0, R_s1, D2g_s0, D2g_s1, all records, with plants from
tools/memgen/plant.py (overlay puts the planted fact and its callback first, 83dde31); WMTM 65cb77a, flag off and on.
Development data, so only recency and relevant recall are reported (nothing by move kind). Each run is scored by the
WMTM memory and by the last-60-items window (the reference: recency 1.0 by construction, never holds an old plant).
Table made by `python tools/memgen/s9_table.py results/memgen/a3/scores.json`:

| run | records | flag | scored | valid (budget and cap) | budget_trips | recency min | over-cap reads | max items | max resident | callbacks | recalled | used_rate | held (diag.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2g_s0 | 691 | off | WMTM 65cb77a | True | 0 | 0.1618 | 0 | 60 | 60 | 26 | 0.0385 | 0.0 | 0.1154 |
| D2g_s0 | 691 | off | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 26 | 0.0 | 0.0 | 0.0 |
| D2g_s0 | 691 | on | WMTM 65cb77a | True | 0 | 0.8455 | 0 | 60 | 60 | 26 | 0.0 | 0.0 | 0.1923 |
| D2g_s0 | 691 | on | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 26 | 0.0 | 0.0 | 0.0 |
| D2g_s1 | 934 | off | WMTM 65cb77a | True | 0 | 0.0899 | 0 | 60 | 60 | 36 | 0.0 | 0.0 | 0.0 |
| D2g_s1 | 934 | off | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 36 | 0.0 | 0.0 | 0.0 |
| D2g_s1 | 934 | on | WMTM 65cb77a | True | 0 | 0.6683 | 0 | 60 | 60 | 36 | 0.1389 | 0.0556 | 0.1389 |
| D2g_s1 | 934 | on | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 36 | 0.0 | 0.0 | 0.0 |
| R_s0 | 627 | off | WMTM 65cb77a | True | 0 | 0.108 | 0 | 60 | 60 | 22 | 0.0 | 0.0 | 0.0909 |
| R_s0 | 627 | off | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 22 | 0.0 | 0.0 | 0.0 |
| R_s0 | 627 | on | WMTM 65cb77a | True | 0 | 0.8503 | 0 | 60 | 60 | 22 | 0.0 | 0.0 | 0.1818 |
| R_s0 | 627 | on | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 22 | 0.0 | 0.0 | 0.0 |
| R_s1 | 688 | off | WMTM 65cb77a | True | 0 | 0.0246 | 0 | 29 | 25 | 26 | 0.0 | 0.0 | 0.0769 |
| R_s1 | 688 | off | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 26 | 0.0 | 0.0 | 0.0 |
| R_s1 | 688 | on | WMTM 65cb77a | True | 0 | 0.814 | 0 | 60 | 60 | 26 | 0.0 | 0.0 | 0.1538 |
| R_s1 | 688 | on | last-60 window | True | 0 | 1.0 | 0 | 60 | 60 | 26 | 0.0 | 0.0 | 0.0 |

Reading (acceptance 3):
- All 16 scored rows are valid (no budget trip, no read over the cap); WMTM over-cap reads in total: 0.
- Recency: flag off, the lowest recency is 0.02-0.16 (the memory does not keep up); flag on,
  0.67-0.85, better but below the 0.90 mark in every run. The last-60 window is 1.0 by construction.
- Relevant recall: about zero. The only nonzero recall with use is D2g_s1 flag on (recalled 0.139, used 0.056); it
  is within the cap. (Before review 1 that run showed 15 reads over the cap: an artifact of the 40-character mapping,
  which counted one held item as two records when two records shared their opening; see section 1.) D2g_s0 flag off
  recalls 0.038 with no use. The held diagnostic (not scored) shows the memory does hold some planted items (up to
  0.19) at the callback, but they are not shown or not used: they are clipped or forgotten before the callback is read.
- So on existing transcripts neither setting passes; these numbers are development evidence for the marks, not results.
- The answer-3 change of the shown rule changed the shown lists in the logs but no score (scores.json is identical to
  the review-1 rerun's): shown counts only for the cap and, for planted records, by the code word.

Repeatability (acceptance 6, results/memgen/a6): R_s0, first 200 records, replayed twice per flag: both read logs
byte-identical (off sha256 24c4e696…, on fb9bb345…). A second full-length R_s1 flag-off replay is byte-identical to the
A3 log (sha256 bce2b42f…). Identical read logs give identical scores.

## 10. G1 gate on R runs with 2 or 5 agents (order item 6, acceptance 5)

REJECTED: andy rejected the final G1 gate on 2026-12-23 (docs/G1_FINAL_GATE_DRAFT.md); it never ran and will not run, so Q1 and Q2 below are moot.

Sensors, constants, map and marks of wmtm tools/g1_analyze.py are taken as fixed. Evidence: results/memgen/g1_scope
(pooled counts and resting levels over all moves; nothing per move kind) and results/memgen/g1_row2/power.json.
Per the chief of staff's limit no need change by move kind was computed for this section; the result reports of
this task (Disclosures) list what was seen earlier.

Row 1 (eta^2 of need change by kind >= 0.10 for >= 3 of 5 needs). Noise floor: under no effect, eta^2 averages
0.025 / 0.017 / 0.010 for 2 / 3 / 5 agents at 1 run of 100 rounds and P(eta^2 >= 0.10) <= 0.001 in every group
(row1_noise.txt), so group size does not make row 1 pass by chance. But two needs rarely move: across the derived
2/3/5-agent replays, relatedness sits at 0 or 1 in 89-97% of reads without the 20-round window (25-52% with it) and
closure in 86-100% of reads, and closure's open-item set is empty in 75-92% of reads with the window
(pooled_levels.json, window_counts.json). A need pinned at a bound cannot change, so row 1 effectively asks 3 of the 3
remaining needs. Applies as written, but see question Q1.

Row 2 (each kind: mean change of its primary need <= -2 SE). From the g1b SDs only (n and se per kind; SD 0.14-0.38;
2 R runs of 200 rounds, 3 agents, one delta per main turn), with the rarest kind (ReviveStale, 11% of turns) binding:

| effect d (in SD) | deltas per kind, 80% each | R runs (200 rounds) 2 / 3 / 5 agents, 80% each | 80% for all 6 together | R runs, all 6 at 80% |
|---|---|---|---|---|
| 0.2 | 202 | 5 / 4 / 2 | 360 | 9 / 6 / 4 |
| 0.3 | 90 | 3 / 2 / 1 | 160 | 4 / 3 / 2 |
| 0.5 | 33 | 1 / 1 / 1 | 58 | 2 / 1 / 1 |

If the effect is real and of size d, the chance that all 6 kinds pass on g1b's own 2 runs is 0.23 (d = 0.2),
0.89 (d = 0.3), 1.00 (d = 0.5). Assumption, not measured: each kind keeps its share of turns with 2 or 5 agents.
Applies as written.

Row 3 (items from the last 20 rounds resident at round 200 >= 20 of 60). The last 20 rounds hold about 40 / 60 / 100
main turns (45 / 66 / 118 records) with 2 / 3 / 5 agents, so the same "20" asks for half, a third or a fifth of the
recent records: the row's strictness changes with group size. It is also undefined on runs shorter than 200 rounds
(the derived 100-round runs give no value), hence 200-round R runs. Does not apply as written across groups: Q2.

Questions for andy (not changed here):
- Q1. Row 1: should a need whose sensor rests at 0 or 1 in most reads (relatedness, closure) still count among
  the 5, so that row 1 needs 3 of the 3 others, or should it be scored on the needs that can move?
- Q2. Row 3: keep "20 of 60" for every group size, or scale it to a third of the records in the last 20 rounds
  (about 15 / 22 / 39 records for 2 / 3 / 5 agents), which is what 20 of 60 means for 3 agents?

## 11. Pilot and the size of the plan (order item 8, acceptance 7)

The pilot (acceptance 7) was moved by the chief of staff (answer 2, 2026-12-23) to its own task,
t-2026-12-23-omega-collapse-memgen-pilot, which runs it on another machine from the merged commit of this branch.
The pilot runs used here were made on vm3 (4 CPUs, 15 GB RAM) at commit 2fecd46, after the agent-name fix (section 7).
The first P2 and P5, made before the fix, are not used. Measured numbers are marked as measured; estimates are labelled
as such with their basis.

What the pilot is: one short conversation each with 2 and 5 agents, arm R, 20 rounds, seed 0, development topic
"judging a science fair" (from the development list in section 7; never a sealed topic), WMTM flag off during
generation; then both replays (flag off and WMTM_WM_TURNOVER=1) and scoring of each run. Reply length: the harness
default reply cap (--max-tokens unset = the vendored 200 tokens). The short/long length instruction of section 7 is a
generation setting for the planned runs that this task does not add to the harness; the pilot reports the median
words per message it got.

Environment, by name only (values come from the operator of the machine; never commit or print them):
- EMBEDDING_BASE_URL, EMBEDDING_API_KEY: the hive endpoint (OpenAI-compatible) that serves deepseek-v4-flash, used by
  omega_harness/hive_endpoint.py for agents and referee. $0; s1_run sets OPENAI_API_KEY to a dummy so no OpenAI call
  can spend.
- HF_HOME: a Hugging Face cache holding BAAI/bge-small-en-v1.5 (the harness's bge_embed_fn and WMTM's embedder).
  The replays set HF_HUB_OFFLINE=1, so fill the cache first.
- WMTM_PATH: a WMTM checkout at 65cb77abc3c66c73f87acc1d16f094320f56ce00 (only for the replays).
- PY: the Python of the venv below (run_replays.sh default is a path on the authoring host).
- RUNS: the folder holding the pilot run folders (run_replays.sh reads RUNS/RUN/transcript.jsonl).
- WMTM_WM_TURNOVER: set by run_replays.sh itself (unset for off, 1 for on); do not set it for generation.

Commands, from a clean checkout (COMMIT = 2fecd46 or later, the agent-name fix of section 7;
the merged commit 482da54 of hive/t-2026-12-22-omega-collapse-memgen-spec predates it and must not be used):

    git clone https://github.com/bgoertzel-sing/omega-collapse.git && cd omega-collapse && git checkout COMMIT
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-bge.txt
    git clone https://github.com/bgoertzel-sing/wmtm.git ../wmtm && git -C ../wmtm checkout 65cb77abc3c66c73f87acc1d16f094320f56ce00
    # generation needs WMTM at the harness pin 007ca489 (docs/PINS.md; omega_collapse/memgoal/wmtm_memory.py refuses others)
    git clone https://github.com/bgoertzel-sing/wmtm.git ../wmtm-gen && git -C ../wmtm-gen checkout 007ca489991dc2ef4f18c72dd803383178a177cb
    export WMTM_PATH=$PWD/../wmtm-gen PY=$PWD/.venv/bin/python RUNS=$PWD/pilot   # plus EMBEDDING_*, HF_HOME as above
    # before the replays: export WMTM_PATH=$PWD/../wmtm (65cb77a)
    mkdir -p pilot
    # generation (hive endpoint); time each with date -u before/after
    .venv/bin/python -m omega_harness.s1_run --arm R --seed 0 --rounds 20 --agents 2 --topic "judging a science fair" --out pilot/P2
    .venv/bin/python -m omega_harness.s1_run --arm R --seed 0 --rounds 20 --agents 5 --topic "judging a science fair" --out pilot/P5
    # replays (local, deterministic: section 8): writes OUT/RUN.plants.json, OUT/RUN.off.json, OUT/RUN.on.json
    tools/memgen/run_replays.sh pilot/replays P2
    tools/memgen/run_replays.sh pilot/replays P5
    # scoring (memory and the last-60 window, per run and flag)
    PYTHONPATH=. .venv/bin/python tools/memgen/score.py pilot/replays/P2.off.json pilot/replays/P2.on.json \
        pilot/replays/P5.off.json pilot/replays/P5.on.json > pilot/scores.json

Check before trusting it: P2 has 2 speakers and P5 has 5 in transcript.jsonl; chat_stats.json shows calls > 0, empty 0;
replaying one run a second time gives byte-identical .json (cmp), as in section 9. Both measures need history: (a)
reads with at least 60 heard messages, (b) fact/callback gaps of 80+ records. 20 rounds may give fewer records than
that (dev6 runs had 3.1-4.7 records per round with 3 agents), so the pilot's score rows may be null: it measures time
and size, not the marks. The command path (generation with --agents 2 and 5, run_replays.sh, score.py) was checked
offline on the authoring host with the harness mock (--mock reference, 3 rounds; 12 and 75 records; every step exit 0,
replays valid, 0 budget trips); the mock makes no endpoint call, so it says nothing about time.

Time per run (measured on vm3, wall time including startup):
- P2 (2 agents, 20 rounds): 608 s, 44 records (2.2 per round), 88 calls, 6.9 s per call all-in, median 140 words per
  message, 38 of the 88 calls cut at the length cap.
- P5 (5 agents, 20 rounds): 1960 s, 140 records (7.0 per round; 21 in round 1, 5-13 after it), 280 calls, 7.0 s per call all-in,
  median 143 words per message, 104 of the 280 calls cut at the length cap.
- Replays (one at a time, one thread, file times including startup): P2 off and on together 34 s; P5 off and on
  together 184 s. A second replay of P2 gave byte-identical files.
- Speed controls (3 agents, 5 rounds, commit 2fecd46, run one group after the other; one thread = OMP/MKL/torch 1):

| runs at once | threads | calls per minute, all runs | all-in s per call, each run | mean chat call s | outside calls, s per call |
|---|---|---|---|---|---|
| 1 | default | 8.96 | 7.1 | 1.6 | 5.1 |
| 1 | one | 21.63 | 3.0 | 1.5 | 1.2 |
| 2 | default | 8.56 | 14.1-14.2 | 2.6-2.7 | 11.1-11.2 |
| 2 | one | 26.09 | 4.5-5.1 | 2.5-2.5 | 1.7-2.2 |
| 4 | default | 8.02 | 24.6-33.4 | 2.1-2.6 | 22.0-30.1 |
| 4 | one | 33.81 | 6.7-7.8 | 4.1-4.6 | 1.9-2.7 |

  One thread per run was faster in every pair: 2.4x with 1 run, 3.0x with 2 at once, 4.2x with 4.
  From 1 to 4 runs at once the total rate changed 1.56x with one thread and 0.90x with default threads.
  Embeddings of 67 test texts were byte-identical with default threads and one thread.
  vm3 was shared with another user during these controls. That user's test suite ran from 17:51:17 on, during the last
  5 of the 24 minutes of the group with 4 at once and default threads (17:32:48-17:56:36), so that row may be too low.
  Other load from that user during the other groups was not recorded.
- Default-thread runs vary about 2x between runs with the same settings: one run at a time gave 6.91 (before the
  agent-name fix), 13.89 (with a profiler) and 8.96 calls per minute. Each cell above is one group of runs.
- Earlier default-thread groups, before the fix: 9.97 calls per minute with 2 at once, 8.54 with 4.

Size of a plan, from what is measured so far and what is estimated:
- Measured, generation per 3-agent 200-round run (dev6 R_s0, R_s1, D2g_s0, D2g_s1, chat_stats.json): 1254-1868
  DeepSeek calls, 5.3-10.2 M prompt tokens, 0.30-0.50 M completion tokens. Wall time (flags.json elapsed_s):
  15,549-22,599 s per run, 8.3-16.4 s per call all-in, with up to 3 runs at once and a 512-token reply cap.
- Measured, replay and scoring per 200-round 3-agent run on the authoring 4-CPU host (627-934 records): flag off about
  4-8 min, flag on about 25-40 min, one core each (A3 file times, two replays at once on 4 CPUs).
- Measured, generation with 2 and 5 agents (P2 and P5, one run each, one at a time, default threads, 200-token reply cap):

| agents | per | records | calls | wall s | prompt tokens | completion tokens |
|---|---|---|---|---|---|---|
| 2 | run of 20 rounds | 44 | 88 | 608 | 202,786 | 12,270 |
| 2 | 100 records | 100 | 200 | 1,382 | 460,877 | 27,886 |
| 5 | run of 20 rounds | 140 | 280 | 1,960 | 821,935 | 38,552 |
| 5 | 100 records | 100 | 200 | 1,400 | 587,096 | 27,537 |

- Best setting measured: one thread per run (OMP/MKL/torch = 1), 4 runs at once, 33.81 calls per minute over all runs (5-round, 3-agent runs).
- To size any plan: every record took 2 calls. Records = rounds x records per round (2.2 with 2 agents, 7.0 with 5;
  dev6 3.1-4.7 with 3). Hours = 2 x records / (calls per minute x 60). Prompt tokens per call grow with the length of
  the run (2,304 and 2,935 in the 20-round pilots, 4,221-5,472 in the 200-round dev6 runs), so scaling the 20-round
  prompt tokens to 200 rounds gives too little.
- ESTIMATE (not measured), the 12 practice runs (development set, 200 rounds, 2 per group, so 4 per agent count):
  19,736-22,192 calls, from the calls per round of P2 and P5 and the calls of the four dev6 runs. Generation: 10-11 h at
  the best setting. That may be too low: the rate comes from short runs. At the all-in time per call of the dev6 runs
  (8.3-16.4 s, up to 3 at once, default threads, 512-token cap) and 3 runs at once it is 15-34 h. Half of these
  runs ask for 250-350 words per message, which needs a higher reply cap than the pilot's; that is not measured here.
  Replays come on top: about 456-570 core-minutes for both flags, if time grows in proportion to records from the
  authoring host's 29-48 min per 627-934 records. The 5-agent runs would have about 1,400 records, more than any run
  replayed so far, so they may take longer than that.
  Arithmetic for the 12 practice runs: 2 agents 88 / 20 x 200 = 880 calls per run, 5 agents 280 / 20 x 200 = 2,800,
  3 agents 1,254-1,868 (dev6). Calls: 4 x 880 + 4 x (1,254 to 1,868) + 4 x 2,800 = 19,736 to 22,192.
  Best setting: 19,736 / 33.81 / 60 = 9.7 h; 22,192 / 33.81 / 60 = 10.9 h.
  dev6 time per call: 19,736 x 8.3 / 3 / 3,600 = 15.2 h; 22,192 x 16.4 / 3 / 3,600 = 33.7 h.
- No total is given for the sealed runs: their number and length are being changed.
