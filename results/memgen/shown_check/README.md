# Hand check of "shown" (line-based matching), answer 3 to t-2026-12-22-omega-collapse-memgen-spec

Question: the review-1 replay (d9e1821) gave shown sets that differed from the first version's in about 90% of reads.
Is the difference real, and does the new rule match context lines that end in an ellipsis correctly?

Rule now (tools/memgen/replay.py, map_shown_lines, commits 1460e9e and b7512f3): each item line of the context text is
matched to the records before the read whose line or bare text it fits (raw or WMTM-escaped): equal; or the line ends
in "…" and its full visible prefix starts the record; or the line is WMTM's head + " … " + window form
(wmtm/context.py _clip with request terms), and the record starts with the head and holds the window after it; or the
line is an item WMTM stored shortened, shown whole with no ellipsis (at least 100 characters, the same rule map_items
uses for resident items), and the record starts with it. Each is also tried with \' read as ' (WMTM's display escapes
some apostrophes). Exactly one fitting record = shown; more than one = ambiguous (never a match); none = unmatched.
The "[recent focus]" label line is not an item.

## Material

Context texts saved by memgen_scratch/probe6.py (scratch, outside the repository): the real context_for output of
WMTMMemory (WMTM 65cb77a, the exact replay path of replay.py, counter clock, PYTHONHASHSEED=0, the a3 plants overlaid),
for the first 300 records of R_s0 (flag off) and of D2g_s1 (flag on, stopped after turn 193), and, with
memgen_scratch/probe7.py (plants overlaid on the whole transcript, as replay.py does, then cut), D2g_s1 flag off up to
turn 444. Listings made with tools/memgen/shown_check.py (regenerated at b7512f3: byte-identical to 677193b):

- R_s0_off.md: 10 reads (turns 6, 17, 28, 37, 46, 55, 64, 77, 88, 99), 124 lines.
- D2g_s1_on.md: 10 reads (turns 32, 51, 66, 77, 98, 115, 134, 151, 164, 176), 152 lines.

Each listing gives, per line, its visible head (and window), and the record it was matched to with that record's
opening and the place where the window was found.

## What I checked by hand, and the outcome

For all 20 reads I compared every line with its matched record: round and speaker in the line against the record's,
the line's opening against the record's opening, and for head … window lines the window text against the record text
at the given position. 276 of 276 lines: right record. 0 ambiguous, 0 unmatched in these reads.

Cases that a prefix rule could get wrong, and how they came out:
- Same speaker, same opening, different rounds (R_s0 records 7 and 20, 8 and 14: repeated messages): told apart by
  the round in the line.
- Different speakers with the same window text (D2g_s1 records 81 and 82, 46 and 48: one agent repeats another's
  words): told apart by the head (speaker and opening).
- The review-1 collisions (D2g_s1 records 78 and 82, 133 and 140: same speaker, round and first 40+ characters): the
  full visible prefix (about 95 characters in) differs, so lines resolved to one record (82 and 133 respectively,
  probe6 turns 107 and 143); never to both.

## Why the review-1 shown sets differed in about 90% of reads

d9e1821 counted a record as shown when its first 200 characters occur in the context text. WMTM prints most long lines
as head … window, which never contains those 200 characters, so d9e1821 missed every such line. In the listings it
missed 195 of 276 lines (R_s0: 69 of 124, D2g_s1: 126 of 152). Over all probe reads (memgen_scratch/analyze6.py and
analyze7.py, code b7512f3):

| probe | reads | lines | matched | ambiguous | unmatched | d9e1821 found | reads where d9e1821 differs |
|---|---|---|---|---|---|---|---|
| R_s0 off, first 300 records | 280 | 3442 | 3441 | 0 | 1 ("heard", no record) | 1471 | 267 |
| D2g_s1 on, first 300 records | 93 | 1207 | 1207 | 0 | 0 | 259 | 90 |
| D2g_s1 off, to turn 444 | 249 | 2556 | 2527 | 0 | 29 ("heard" 25, "journal" 4: no record) | - | - |

The first (40-character) version missed head … window lines whose head is shorter than its key (it found 2648 of 3442
lines on R_s0).

One more case found on the way: the full D2g_s1 flag-off replay at 1460e9e logged one read (turn 444) with an
unmatched line but no unmapped item. That line was a held item WMTM had stored shortened (290 characters, no ellipsis,
apostrophes shown as \'), which only the resident mapping accepted. b7512f3 adds that case (tests
test_item_stored_shortened_and_shown_whole_matches_its_record, test_apostrophe_escaped_by_display_still_matches); now
every unmatched line in the probes is an item that is no transcript record.

Effect on scores: none. Shown enters the scores only through the 60-record cap (15 lines can't reach it) and, for
planted records, through the code word in the context text, which was and is checked directly.
