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

## What D2 must log (not on main at 3a96b5c)

- `controller_log.jsonl` event `"sensor"`, one per sensor call: `{"event": "sensor", "round", "turn", "agent",
  "levels": {need: level in [0, 1]}, "fired": {need: bool}, "off_topic": bool}` (rows 2 and 6).
- `<B run>/sensor_log.jsonl`: the same records from D2's sensors replayed over each arm-B transcript (rows 1 and 6).
- v2's raw status per agent, kept in the logged drive status (`drive_status[agent]["raw"]`, Drive.status() drops it
  today) or written as `status_final_<agent>.json`: its `snapshot.samples[]` carry `expected` and `change` (row 5).
- Runs of at least 200 rounds for row 3 (moves in rounds 101-200).
