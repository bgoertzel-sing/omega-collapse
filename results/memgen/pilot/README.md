# Memgen pilot: P2 and P5 (DEVELOPMENT data)

One 20-round conversation each with 2 agents (P2, 44 records) and 5 agents (P5, 140 records). Arm R, seed 0, topic
"judging a science fair", agents and referee deepseek/deepseek-v4-flash-0731, no mock, generated at commit 2fecd46.
Commands, times and the size of the plan: docs/MEMGEN_SPEC.md, section 11.

- P2/, P5/: transcript.jsonl, omega_run.json, flags.json, gate.json, chat_stats.json, controller_log.jsonl, copied
  unchanged from the run folders. The memory databases and per-agent logs are not included.
- replays/: tools/memgen/run_replays.sh output at WMTM 65cb77a, flag off and on. budget_trips 0 in all four.
- scores.json: tools/memgen/score.py on the four replays: measures (a) and (b), for the memory and the 60-message window.
  P2 is too short for (a). (b) is null in both runs because there were no callbacks.
- logs/: test calls, generation, replays, speed controls (chain4.log), and the load check in wmtm tools/g1b_replay.py
  (g1b_load.log), run through tools/memgen/g1_scope.py, which replaces that tool's two hardcoded folders in memory.
  It is a load check only: nothing was scored by move kind.

Check the files with `sha256sum -c SHA256SUMS` in this folder.
