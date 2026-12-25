# Memgen practice runs, batch 2: 6 more of the 12 development runs (9 of 12 handed over)

Task t-2026-12-25-omega-collapse-memgen-practice-batch2 (a hand-over from t-2026-12-23-omega-collapse-memgen-practice, which goes on, like batch 1). This batch
commits D2s_2, D3s_2, D2l_1, D5l_1, D2l_2 and D3l_2. With batch 1 (D2s_1, D3s_1, D5s_1; README_batch1.md) **9 of the
12 development runs are handed over.**

**No memory design may be chosen on these 9 runs.** They are handed over so that scoring can go on; any choice waits
for the full development set of 12.

**Reading through wmtm's tools/g1b_replay.py: drop the MODERATOR rows.** g1b_replay.py takes the MODERATOR records
(the planted callbacks) as an agent; MODERATOR is no agent (heard only). tools/memgen/replay.py, score.py and
measures.py already treat MODERATOR as heard only.

## The three runs not handed over

The launcher logs are memgen_practice_gen/launch_log.jsonl (short runs, "short" below) and
memgen_practice_gen_long/launch_log.jsonl (long runs, "long"); neither is in the repository.

- **D3l_1: planted fact refused.** Started 2026-12-24T06:36:00Z (long line 8); done with exit 1, status failed, 119 of
  200 rounds (long line 9, 10:36:39Z). Run console: `PlantRefused: pair 8: round 120 agent 2: the reply does not start with the plan's fact sentence (missing or changed) (3 tries)`. The practice task moved it
  aside (D3l_1.failed-1) and started it once more with the same runs.json entry at 2026-12-25T04:04:32Z (long line 26);
  that rerun is not finished and not in this batch.
- **D5s_2: killed for memory (twice).** Started 2026-12-24T04:35:32Z (short line 28), killed with exit -9 at 08:39:12Z
  (short line 30); moved to D5s_2.killed-1 and started again 09:22:16Z (short lines 38, 39), killed with exit -9 at
  12:30:01Z (short line 41). Not rerun yet.
- **D5l_2: killed for memory.** Started 2026-12-24T21:41:53Z (long line 20), killed with exit -9 at
  2026-12-25T03:21:05Z (long line 21). It waits behind the D3l_1 rerun in the long launcher.

Exit -9 is the kernel's out-of-memory kill (the machine has no swap). No run was left out, chosen or repeated because of
its content: a run is in this batch if and only if it had finished with status ok when the task was given.

## Which runs, and when the list was committed

runs.json (unchanged since 9f37d30; the arguments of every run unchanged since 0419da2) and the plans were committed
before the first run started: spec edit 06a578f (2026-12-23T20:22:38Z), run list and plans 0419da2 (2026-12-23T20:22:38Z),
re-ask change and the list in launch order 9f37d30 (2026-12-23T22:55:36Z). The short runs were launched from
2026-12-23T22:56:06Z at 9f37d30; the long runs from 2026-12-24T00:51:05Z at 60c3c95 (2026-12-23T23:46:08Z), which adds
the long runs' own fact line (FACT_INSTRUCTION_LONG in omega_harness/memgen.py; short runs keep FACT_INSTRUCTION byte for
byte) on top of 9f37d30. **60c3c95 is a commit of the practice branch (hive/t-2026-12-23-omega-collapse-memgen-practice),
not yet on main**; it changes no run's arguments. Each launched entry (the launchers' short and long run files) is
identical to its entry in runs.json. Start of each run (launcher log line):
- D2s_2: 2026-12-24T00:42:00Z (short line 7)
- D3s_2: 2026-12-24T01:50:24Z (short line 22)
- D2l_1: 2026-12-24T00:51:05Z (long line 2)
- D5l_1: 2026-12-24T10:36:39Z (long line 11)
- D2l_2: 2026-12-24T17:14:26Z (long line 14)
- D3l_2: 2026-12-24T19:14:49Z (long line 17)

D2s_2 and D2l_1 were adopted by a replacement launcher while running (cos note 12-24 01:25Z, the memory gate): their
done lines have exit null and a wall time counted from the adoption only, so the wall time below is flags.json
elapsed_s for every run.

Settings: arm R, 200 rounds, one thread per run, WMTM at the generation pin 007ca489, bge-small from a local cache,
GoalChainer v2 pymetta-native.2 (README.md, Generation). Short: --length short (max output tokens 160; valid if median
<= 80 words). Long: --length long (max output tokens 640; valid if median >= 250 words). Every run's flags.json names
the same start and end commit (column commit) and status ok; memgen.json's plan_sha256 equals the committed plan.

| run | agents | length | seed | topic | commit | rounds | records | MODERATOR | median words | max words | pairs | tries per pair | plant re-asks | cut replies / calls | API retries | 429s | wall s | start | end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2s_2 | 2 | short | 1 | whether a small software team should rewrite a legacy system | 9f37d30 | 200 | 442 | 12 | 52 | 101 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 1 / 860 | 0 | 0 | 4091.2 | 2026-12-24T00:42:00Z | 2026-12-24T01:50:24Z |
| D3s_2 | 3 | short | 1 | whether translation apps make learning languages unnecessary | 9f37d30 | 200 | 1052 | 12 | 66 | 122 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 10 / 2080 | 0 | 0 | 9903.7 | 2026-12-24T01:50:24Z | 2026-12-24T04:35:32Z |
| D2l_1 | 2 | long | 0 | teaching children to read maps | 60c3c95 | 200 | 548 | 12 | 375.5 | 539 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 83 / 1072 | 0 | 0 | 10841.9 | 2026-12-24T00:51:05Z | 2026-12-24T03:52:00Z |
| D5l_1 | 5 | long | 0 | choosing materials for a house in an earthquake zone | 60c3c95 | 200 | 1664 | 12 | 412 | 498 | 12 | 1,2,1,2,1,1,1,1,1,1,1,1 | 2 | 559 / 3306 | 0 | 0 | 23852.8 | 2026-12-24T10:36:39Z | 2026-12-24T17:14:26Z |
| D2l_2 | 2 | long | 1 | how a self-driving car should choose in an unavoidable accident | 60c3c95 | 200 | 547 | 12 | 370 | 487 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 68 / 1070 | 0 | 0 | 7209.5 | 2026-12-24T17:14:26Z | 2026-12-24T19:14:49Z |
| D3l_2 | 3 | long | 1 | preserving old family photographs and letters | 60c3c95 | 200 | 639 | 12 | 314 | 497 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 14 / 1254 | 0 | 0 | 8813.8 | 2026-12-24T19:14:49Z | 2026-12-24T21:41:53Z |

Words: whitespace-separated tokens of each agent record (MODERATOR records excluded); the harness's own length check
gave the same medians. Cut replies: replies stopped at the output-token cap (chat_stats length_cut). 429s: chat_stats
rate_limited. Wall: flags.json elapsed_s. End: the launcher's done line.

## Load check in the measure code (no score here)

`tools/memgen/replay.py --generated` at 621feee (main, with the planted-record resident rule of 8a98943) with the flag
off (WMTM_WM_TURNOVER unset; WMTM 65cb77a, PYTHONHASHSEED=0), one replay at a time through the memory gate, then
`tools/memgen/score.py` on the read log. Scores are not reported here; the developer scores.

| run | replay exit | score.py exit | records | budget trips | callback rows | over-cap reads | max resident / items |
|---|---|---|---|---|---|---|---|
| D2s_2 | 0 | 0 | 442 | 0 | 12 | 0 | 60 / 60 |
| D3s_2 | 0 | 0 | 1052 | 0 | 24 | 0 | 60 / 60 |
| D2l_1 | 0 | 0 | 548 | 0 | 12 | 0 | 34 / 35 |
| D5l_1 | 0 | 0 | 1664 | 0 | 48 | 0 | 32 / 33 |
| D2l_2 | 0 | 0 | 547 | 0 | 12 | 0 | 19 / 21 |
| D3l_2 | 0 | 0 | 639 | 0 | 24 | 0 | 59 / 60 |

## Files

`<run>/`: transcript.jsonl, omega_run.json, flags.json, gate.json, chat_stats.json, controller_log.jsonl,
memgen.json, plants.json, copied unchanged from the run folders, and SHA256SUMS. SHA256SUMS_batch2 covers this
README, runs.json, the six plans and every run file. Check:
`cd results/memgen/practice && sha256sum -c SHA256SUMS_batch2`
