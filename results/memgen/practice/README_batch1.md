# Memgen practice runs, batch 1: 3 of the 12 development runs

Task t-2026-12-24-omega-collapse-memgen-practice-batch1 (a hand-over from t-2026-12-23-omega-collapse-memgen-practice, which goes on). This folder will hold
all 12 development runs of docs/MEMGEN_SPEC.md section 7; this batch commits the first three: D2s_1, D3s_1, D5s_1.

**This is 3 of 12 runs. No memory design may be chosen on these three runs.** They are handed over early only so
that scoring can be set up; any choice waits for the full development set.

**Reading through wmtm's tools/g1b_replay.py: drop the MODERATOR rows.** g1b_replay.py takes the MODERATOR records
(the planted callbacks) as an agent; MODERATOR is no agent (heard only). tools/memgen/replay.py, score.py and
measures.py already treat MODERATOR as heard only.

## Which runs, and when the list was committed

The three are the first run of each short group in the committed run list (runs.json, in launch order: the first
run of every group first). Spec edit 06a578f (2026-12-23T20:22:38Z); run list and plans 0419da2 (2026-12-23T20:22:38Z); re-ask change
and the list in launch order 9f37d30 (2026-12-23T22:55:36Z; it changes no run's arguments). The short runs were launched at
2026-12-23T22:56:06Z by `tools/memgen/launch.py <short runs> --jobs 2` from a clean detached worktree at 9f37d30, the six
short runs in list order (D2s_1, D3s_1, D5s_1, D2s_2, D3s_2, D5s_2); each launched entry is identical to its entry in runs.json. No
run was chosen or dropped, and none was rejected under the rejection rule in README.md. D5s_1 was started a
second time, for a technical reason only: its first attempt (start 2026-12-24T00:04:35Z) was killed by the kernel's
out-of-memory killer near round 79 (launch_log.jsonl line 13: event done, exit null, 01:39:29Z; line 24: moved_killed
to D5s_1.killed-1, 03:51:54Z). The second attempt started 03:51:54Z with the same runs.json entry and is the one
committed here; the killed attempt was not replayed, scored or used.

Settings: arm R, 200 rounds, --length short (max output tokens 160), one thread per run, WMTM at the generation pin
007ca489, bge-small from a local cache, GoalChainer v2 pymetta-native.2 (README.md, Generation). Every run's
flags.json names start and end commit 9f37d30 and status ok; memgen.json's plan_sha256 equals the committed plan.

| run | agents | length | seed | topic | rounds | records | MODERATOR | median words | max words | pairs | tries per pair | plant re-asks | cut replies | API retries | 429s | wall s | start | end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2s_1 | 2 | short | 0 | designing a fair exam for a programming course | 200 | 466 | 12 | 53 | 103 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 2 | 0 | 0 | 4108.7 | 2026-12-23T22:56:06Z | 2026-12-24T00:04:35Z |
| D3s_1 | 3 | short | 0 | reducing medication errors in hospitals | 200 | 652 | 12 | 52 | 112 | 12 | 1,1,1,1,1,1,1,1,1,1,2,1 | 1 | 3 | 1 | 1 | 6353.4 | 2026-12-23T22:56:06Z | 2026-12-24T00:42:00Z |
| D5s_1 | 5 | short | 0 | organising a research lab's shared data | 200 | 1116 | 12 | 51 | 104 | 12 | 1,1,1,1,1,1,1,1,1,1,1,1 | 0 | 5 | 0 | 0 | 9842.8 | 2026-12-24T03:51:54Z | 2026-12-24T06:35:57Z |

Words: whitespace-separated tokens of each agent record (MODERATOR records excluded). Cut replies: replies stopped
at the output-token cap (chat_stats length_cut). 429s: chat_stats rate_limited. Wall: launcher log wall_s.

## Load check in the measure code (no score here)

`tools/memgen/replay.py --generated` at 8a98943 (planted-record resident rule of the spec s1 correction 3002476) with the flag off (WMTM_WM_TURNOVER unset; WMTM 65cb77a, PYTHONHASHSEED=0, the
environment of tools/memgen/run_replays.sh), then `tools/memgen/score.py` on the read log. Scores are not reported
here; the developer scores.

| run | replay exit | score.py exit | records | budget trips | callback rows | over-cap reads | max resident / items |
|---|---|---|---|---|---|---|---|
| D2s_1 | 0 | 0 | 466 | 0 | 12 | 0 | 60 / 60 |
| D3s_1 | 0 | 0 | 652 | 0 | 24 | 0 | 60 / 60 |
| D5s_1 | 0 | 0 | 1116 | 0 | 48 | 0 | 60 / 60 |

## Files

`<run>/`: transcript.jsonl, omega_run.json, flags.json, gate.json, chat_stats.json, controller_log.jsonl,
memgen.json, plants.json, copied unchanged from the run folders, and SHA256SUMS. SHA256SUMS_batch1 covers this
README, runs.json, the three plans and every run file. Check:
`cd results/memgen/practice && sha256sum -c SHA256SUMS_batch1`
