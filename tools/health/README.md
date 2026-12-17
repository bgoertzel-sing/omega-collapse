# Mechanism-health table (D2 development exit tests)

Task t-2026-12-17-omega-collapse-health-table. The table is PROPOSAL.md §4.3: D2 is tuned on the pilot topic until
every row passes, then code and pre-registration freeze. This tool judges one development round from its run logs.

    python -m tools.health.table <D2 or R run folder> --b <arm-B run folder> [...] --json <out.json>

It prints the six rows (value, threshold, PASS / FAIL / MISSING / UNDECIDED), the per-kind sample counts from v2's
status, and the fields the logs lack; it writes the same as JSON. The exit code is 0 only when all six rows pass.
No LLM call, no network.

| File | What it does |
|---|---|
| `reader.py` | The only module that knows log file and field names (`controller_log.jsonl`, `sensor_log.jsonl`, `omega_run.json`, drive status, v2 status snapshots). A log change is an edit here. `FIELDS` names what each row needs. |
| `table.py` | The six rows, the thresholds (exactly §4.3), the text report and the CLI. Its docstring says how each row is computed and marks the readings the table leaves open. |
| `test_health.py` | Each row on hand-built logs at and on both sides of its threshold; MISSING never passes; the committed arm-R mock run. |

A row passes only on logged values. An absent field gives MISSING with the field named; it is never defaulted.
UNDECIDED means the field is there but there is too little to compute (no moves in the window, fewer than 3 pairs).

## What the runs log (t-2026-12-17-omega-collapse-health-logging, base 63e75eb)

- Sensor records, one per sensor call, built by `omega_harness.drive_hook.sensor_record`:
  `{"event": "sensor", "round", "turn", "agent", "levels": {need: level}, "fired": {need: bool}, "off_topic": bool, "thresholds_sha256", "sat", "level_after"}`.
  D2's controller (`memgoal/drive_controller.DriveD2`, the s1_run / mock_run path) logs one per NeedSensors.observe_turn
  (agent = the speaker, levels = its level before the turn); the shared D2/R hook (`drive_hook.DriveHook`) logs one
  per (utterance, observing agent) for a sensor function, and, with D2's NeedSensors (dthin.LazyD2 / LazyR's default since
  t-2026-12-17-omega-collapse-sensor-wiring), exactly D2's records: one per utterance, agent = the speaker. "fired" is level >= threshold of the committed `results/sensor_calib/thresholds.json`,
  read as committed. off_topic is the sensors' own call when they give one, else Coherence satisfaction 0
  (`drive_hook.off_topic_call`); a sensor function that gives neither logs no off_topic (row 6 then stays MISSING).
- The thresholds file by path and sha256: flags.json / omega_run.json memory_flags `sensor_thresholds`, and
  `sensor_replay.json` for B replays. The reader refuses a record whose sha differs from the run's named file.
- v2's raw status per agent: `Drive.status()["raw"]`, so `drive_status` / `d2_status` carry snapshot.samples (row 5).
- Arm-B sensor logs: `python -m tools.health.replay_b <B run folders> --out <dir> [--cache <dir>]` writes
  `<dir>/<run>/sensor_log.jsonl` and `sensor_replay.json`; pass those folders with `--b`.
- 200-round D2 mock run: `python -m tools.health.mock_d2 run --rounds 200 --seed 7 --out <dir>` (also `extract` and
  `compare` for decision logs).

The default JSON path is `<run folder>.health_table.json` next to the run folder, never inside it.
