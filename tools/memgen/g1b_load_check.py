"""Does wmtm's tools/g1b_replay.py load a generated M1 run with MODERATOR records? (order
t-2026-12-23-omega-collapse-memgen-harness, Do 2 / acceptance 5). Nothing in wmtm is changed: g1b_replay.py is read
from the given wmtm checkout and executed with its two hard-coded vm3 folders (WMTM_RUN, OC) replaced by the given
paths, in memory only. Then its output is summarised: rows per agent and phase, and whether MODERATOR was treated as
an agent (a WMTM store of its own, read rows, a cycle count).

usage: g1b_load_check.py WMTM_TOOLS_CHECKOUT WMTM_RUN_CHECKOUT RUN_DIR OUT_DIR [MAX_ROUND]
  WMTM_TOOLS_CHECKOUT: a wmtm checkout holding tools/g1b_replay.py and tools/g1_sensors.py (its commit is printed)
  WMTM_RUN_CHECKOUT:   the wmtm checkout g1b_replay imports WMTM from (its docstring names eb34fb6)
Prints one JSON summary (no message text).
"""
from __future__ import annotations

import collections
import io
import json
import os
import subprocess
import sys
import contextlib
from pathlib import Path

OC = Path(__file__).resolve().parents[2]


def main(tools_co, run_co, run_dir, out_dir, max_round=None):
    src_path = Path(tools_co) / "tools" / "g1b_replay.py"
    src = src_path.read_text()
    a = 'WMTM_RUN = Path("/home/omegarunner2/work/wmtm_eb34fb6")'
    b = 'OC = Path("/home/omegarunner2/work/omega-collapse")'
    if a not in src or b not in src:
        raise SystemExit("g1b_replay.py does not hold the expected WMTM_RUN / OC lines; not run")
    src = src.replace(a, f"WMTM_RUN = Path({str(run_co)!r})").replace(b, f"OC = Path({str(OC)!r})")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    g = {"__name__": "g1b_replay_check", "__file__": str(src_path)}
    commit = lambda co: subprocess.run(["git", "-C", str(co), "rev-parse", "HEAD"], capture_output=True,
                                       text=True).stdout.strip()
    summary = {"g1b_replay_commit": commit(tools_co), "wmtm_run_commit": commit(run_co), "run": Path(run_dir).name}
    buf = io.StringIO()
    try:
        exec(compile(src, str(src_path), "exec"), g)
        with contextlib.redirect_stdout(buf):
            g["main"](run_dir, str(out_dir / "g1b_rows.jsonl"), str(out_dir / "scratch"),
                      *([int(max_round)] if max_round else []))
        summary["loaded"] = True
        summary["g1b_summary"] = json.loads(buf.getvalue().strip().splitlines()[-1])
    except Exception as e:   # noqa: BLE001 - the failure is the result
        summary["loaded"] = False
        summary["error"] = f"{type(e).__name__}: {e}"[:500]
        print(json.dumps(summary, indent=1))
        return 1
    rows = [json.loads(x) for x in (out_dir / "g1b_rows.jsonl").read_text().splitlines() if x.strip()]
    rows = [r for r in rows if "agent" in r]
    per = collections.Counter((r["agent"], r["phase"]) for r in rows)
    T = [json.loads(x) for x in (Path(run_dir) / "transcript.jsonl").read_text().splitlines() if x.strip()]
    summary.update(transcript_records=len(T), moderator_records=sum(t["speaker"] == "MODERATOR" for t in T),
                   rows_per_agent_phase={f"{a}/{p}": n for (a, p), n in sorted(per.items())},
                   moderator_rows=sum(n for (a, _), n in per.items() if a == "MODERATOR"),
                   moderator_has_store=(out_dir / "scratch" / "agents" / "MODERATOR").exists(),
                   moderator_in_cycles="MODERATOR" in summary["g1b_summary"].get("cycles", {}))
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
