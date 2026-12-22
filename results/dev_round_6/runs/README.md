# Dev round 6: the four original runs (DEVELOPMENT data)

These runs were used to develop and tune the harness, the sensors and the memory fix. Use them as development data only, never as held-out or confirmatory evidence.

| run | arm | seed | rounds | transcript records |
|---|---|---|---|---|
| R_s0 | R (uniform kind choice on D2's adapter and sensors) | 0 | 200 | 627 |
| R_s1 | R | 1 | 200 | 688 |
| D2g_s0 | D2 (GoalChainer v2) with the round-6 topic gate | 0 | 200 | 691 |
| D2g_s1 | D2 with the round-6 topic gate | 1 | 200 | 934 |

- Agents and referee: `deepseek/deepseek-v4-flash-0731`. Topic: "How do migratory birds find their way?"
- Harness commit: dd41be25966a571439f6741a2a1c5ae91cf68b17. WMTM commit in the runs: 007ca489991dc2ef4f18c72dd803383178a177cb.
- Results and discussion: `../REPORT.md`.

## Files

All files are byte-for-byte copies of the originals; none is compressed. Check them with `sha256sum -c SHA256SUMS` in this folder. The transcripts and controller logs also match `results/prefreeze/run_logs/dev6_sources.sha256`.

- `transcript.jsonl`, `omega_run.json`, `flags.json`: what the WMTM replay tools read (`tools/omega_turnover_replay.py` at wmtm 1e126453, `tools/g1b_replay.py` at wmtm c00ff918).
- `gate.json`, `chat_stats.json`, `controller_log.jsonl` (under `d2/` for D2g): not read by those tools; kept for analysis.

`../run_logs/` holds the redacted copies of some of these files, with free text replaced by hashes. The files here have the full text, all of it written by the models or the harness.

The tools also need a wmtm checkout, an omega-collapse checkout and the public model BAAI/bge-small-en-v1.5. `g1b_replay.py` has two hardcoded checkout paths (`WMTM_RUN`, `OC`) to edit for your machine.

`runs/` is in `.gitignore`, so a new file here needs `git add -f`.

## Left out

The replay tools read none of these:

- `transcript.txt`, `<agent>_log.txt`: text logs of the run.
- `armr/` or `d2/` agent state (WMTM journal, state and embedding cache; `v2/*.sqlite3`; empty stderr files): state written during the run. A replay builds its own memory state from the transcript.
- `3agents_models.txt`: the model list, already in `flags.json`.
- `rag_database/` (13-23 MB per run): the run's retrieval database.
- Files beside the run folders: `<run>.log` and `<run>.gate_check.log` (console output of the run and of the gate check), `<run>.commit` (the harness commit, given above). `<run>.health_table.json` is already in the repository, one folder up.
