# Memgen practice runs, final: 9 runs here, 3 held by checksum

Task t-2026-12-23-omega-collapse-memgen-practice (M2a). Batch 1 (README_batch1.md) and batch 2 (README_batch2.md)
handed over nine runs; they are in this folder. The last three development runs of runs.json, **D3l_1, D5l_2 and
D5s_2, are finished but held back**: their folders are not in this repository (in no commit of this branch). Their
files are fixed here by checksum only, and they are handed over by a later task (cos note 2026-12-26). No run was
chosen, dropped or repeated because of its content or a score.

## Held runs: what is committed

- `held/D3l_1.SHA256SUMS`, `held/D5l_2.SHA256SUMS`, `held/D5s_2.SHA256SUMS`: each run folder's own SHA256SUMS,
  byte for byte (8 files per run: transcript.jsonl, omega_run.json, flags.json, gate.json, chat_stats.json,
  controller_log.jsonl, memgen.json, plants.json).
- `SHA256SUMS`: the whole set (README files, runs.json, the 12 plans, every file of the 12 runs, including the 27
  lines `D3l_1/...`, `D5l_2/...`, `D5s_2/...`). It is the file of review 1 (commit 18df98f) with one line changed:
  the hash of this README_final.md.

Check what is here: `cd results/memgen/practice && sha256sum -c --ignore-missing SHA256SUMS` (the 27 held lines are
skipped). Check the held runs once handed over: copy the three folders into this folder, then
`sha256sum -c SHA256SUMS` (all lines) and `(cd D3l_1 && sha256sum -c ../held/D3l_1.SHA256SUMS)`, likewise for D5l_2 and D5s_2.

## How the three were made

Launcher logs: memgen_practice_gen/launch_log.jsonl ("short") and memgen_practice_gen_long/launch_log.jsonl ("long");
neither is in the repository. Every earlier attempt ended in a technical fault the spec lists (a planted fact refused
after 3 tries, or the kernel's out-of-memory kill, exit -9); each was moved aside and the same runs.json entry (same
seed, same commit) was started again.

- **D3l_1**: long l.8 start 2026-12-24T06:36:00Z; long l.9 done exit 1 (119 rounds, plant refused) 2026-12-24T10:36:39Z;
  long l.26 start 2026-12-25T04:04:32Z; long l.29 done exit null (200 rounds) 2026-12-25T10:20:41Z. The rerun was
  adopted by a replacement launcher (cos note 12-25, D5 hold), so its done line has exit null; flags.json says status ok.
- **D5l_2**: long l.20 start 2026-12-24T21:41:53Z; long l.21 done exit -9 2026-12-25T03:21:05Z; long l.34 moved_killed
  -> D5l_2.killed-1 2026-12-25T11:00:14Z; long l.35 start 2026-12-25T11:00:14Z; long l.36 done exit 0 (200 rounds)
  2026-12-25T20:44:33Z.
- **D5s_2**: short l.28 start 2026-12-24T04:35:32Z; short l.30 done exit -9 2026-12-24T08:39:12Z; short l.38
  moved_killed -> D5s_2.killed-1 2026-12-24T09:22:16Z; short l.39 start 2026-12-24T09:22:16Z; short l.41 done exit -9
  2026-12-24T12:30:01Z; short l.50 start 2026-12-25T20:45:15Z; short l.52 done exit 0 (200 rounds) 2026-12-26T00:58:00Z.

**Memory setting (D5l_2 and D5s_2 only).** After the out-of-memory kills, cos (note 12-25 ~09:20Z) allowed starting the
five-agent runs with `MALLOC_TRIM_THRESHOLD_=131072 MALLOC_MMAP_THRESHOLD_=131072`; with no other note by the
deadline the default ("use") applied. It changes only how freed memory is returned to the system, not the model calls,
prompts or seeds. The launcher logs record it in an env row before each start (D5l_2: long l.31; D5s_2: short l.43).
D3l_1 and the nine earlier runs ran without it. Both D5 reruns ran alone.

| run | agents | length | seed | commit | malloc setting | rounds | status | wall s | start | end |
|---|---|---|---|---|---|---|---|---|---|---|
| D3l_1 | 3 | long | 0 | 60c3c95 | off | 200 | ok | 22546.2 | 2026-12-25T04:04:32Z | 2026-12-25T10:20:41Z |
| D5l_2 | 5 | long | 1 | 60c3c95 | on | 200 | ok | 35044.9 | 2026-12-25T11:00:14Z | 2026-12-25T20:44:33Z |
| D5s_2 | 5 | short | 1 | 9f37d30 | on | 200 | ok | 15145.5 | 2026-12-25T20:45:15Z | 2026-12-26T00:58:00Z |

Same settings as README_batch2.md (arm R, 200 rounds, one thread per run, WMTM generation pin 007ca489). The
generation commits: 60c3c95 (long fact line) is f7ce467 on this branch, 0f36b71 (memory gate) is d364570; 9f37d30 is
batch 1's generation commit. Each held run's flags.json names the same start and end commit and status ok; its
memgen.json's plan_sha256 equals the committed plan; the launcher's entry is identical to its runs.json entry.
Wall: flags.json elapsed_s.

**Load check (exit codes only).** `tools/memgen/replay.py --generated` from the batch-2 commit 87f0c20 with the flag
off (WMTM_WM_TURNOVER unset; WMTM 65cb77a; PYTHONHASHSEED=0; no key in the environment), one replay at a time through
the memory gate (2026-12-26 01:40Z to 02:16Z), then `tools/memgen/score.py`: replay exit 0 and score.py exit 0 for
each of the three. Nothing else about the held runs is given here.

## The nine runs here: wall time, calls and tokens

From each committed run folder (flags.json elapsed_s; chat_stats.json). Finished runs only; the refused and killed
attempts (README_batch2.md) are not counted. All calls went to the hive DeepSeek endpoint ($0).

| run | wall s | calls | prompt tokens | completion tokens | reasoning tokens | API retries | 429s |
|---|---|---|---|---|---|---|---|
| D2s_1 | 4104.2 | 908 | 2993662 | 75429 | 0 | 0 | 0 |
| D3s_1 | 6348.1 | 1281 | 4193023 | 107929 | 0 | 1 | 1 |
| D5s_1 | 9834.4 | 2208 | 7122283 | 181163 | 0 | 0 | 0 |
| D2s_2 | 4091.2 | 860 | 2837714 | 70167 | 0 | 0 | 0 |
| D3s_2 | 9903.7 | 2080 | 7544630 | 195523 | 0 | 0 | 0 |
| D2l_1 | 10841.9 | 1072 | 5520115 | 307841 | 0 | 0 | 0 |
| D5l_1 | 23852.8 | 3306 | 19705306 | 1074497 | 0 | 0 | 0 |
| D2l_2 | 7209.5 | 1070 | 5241660 | 325033 | 0 | 0 | 0 |
| D3l_2 | 8813.8 | 1254 | 5364162 | 332327 | 0 | 0 | 0 |
| total (9) | 84999.6 | 14039 | 60522555 | 2669909 | | | |

**Reading through wmtm's tools/g1b_replay.py: drop the MODERATOR rows** (as in README_batch2.md).
