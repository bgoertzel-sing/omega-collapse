# Hand check of "shown" (line-based matching), answer 3 to t-2026-12-22-omega-collapse-memgen-spec

Question: the review-1 replay (d9e1821) gave shown sets that differed from the first version's in about 90% of reads.
Is the difference real, and does the new rule match context lines that end in an ellipsis correctly?

Rule now (tools/memgen/replay.py, map_shown_lines, commit 1460e9e): each item line of the context text is matched to the
records before the read whose line or bare text it fits (raw or WMTM-escaped): equal; or the line ends in "…" and its
full visible prefix starts the record; or the line is WMTM's head + " … " + window form (wmtm/context.py _clip with
request terms), and the record starts with the head and holds the window after it. Exactly one fitting record = shown;
more than one = ambiguous (never a match); none = unmatched. The "[recent focus]" label line is not an item.

## Material

Context texts saved by memgen_scratch/probe6.py (scratch, outside the repository): the real context_for output of
WMTMMemory (WMTM 65cb77a, the exact replay path of replay.py, counter clock, PYTHONHASHSEED=0, the a3 plants overlaid),
for the first 300 records of R_s0 (flag off) and of D2g_s1 (flag on, stopped after 174 turns). Listings made with
tools/memgen/shown_check.py:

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
found 195 of 276 lines missing (R_s0: 69 of 124 lines, D2g_s1: 126 of 152). Over all probe reads (memgen_scratch/
analyze6.py): R_s0, 280 reads, 3442 lines: line-based 3441 matched, 0 ambiguous, 1 unmatched (an item "heard" that is
no transcript record); d9e1821 found 1471, and differed in 267 of 280 reads. D2g_s1, 84 reads, 1088 lines: 1088
matched, 0 ambiguous, 0 unmatched; d9e1821 found 230, differed in 81 of 84 reads. The first (40-character) version
missed head … window lines whose head is shorter than its key (2648 of 3442 found on R_s0).

Effect on scores: none. Shown enters the scores only through the 60-record cap (15 lines can't reach it) and, for
planted records, through the code word in the context text, which was and is checked directly.
