"""Score M1 read logs (tools/memgen/replay.py output) on measures (a) and (b), for the memory and for the plain
last-60-messages window built from the same reads. Usage: score.py LOG.json [LOG.json ...] > scores.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from tools.memgen.measures import callbacks, listeners, over_cap, recency, used_rate, window_log


def score(log, plants):
    rec = recency(log)
    rows = callbacks(log, plants) if plants else []
    return {"recency": {a: round(v, 4) for a, v in sorted(rec.items())},
            "recency_min": round(min(rec.values()), 4) if rec else None,
            "over_cap_reads": len(over_cap(log)), "callbacks": len(rows),
            "recalled_rate": round(sum(r["recalled"] for r in rows) / len(rows), 4) if rows else None,
            "used_rate": None if not rows else round(used_rate(rows), 4),
            "held_rate_diagnostic": round(sum(r["held"] for r in rows) / len(rows), 4) if rows else None,
            "max_items": max((r.get("n_items", 0) for r in log), default=0),
            "max_resident": max((len(set(r["resident"])) for r in log), default=0),
            "unmapped_items_max": max((r.get("unmapped_items", 0) for r in log), default=0)}


def verdict_valid(replay_valid, s):
    """A scored run is valid only if the replay had no budget trip AND no read was over the item cap."""
    return bool(replay_valid) and s["over_cap_reads"] == 0


def main(paths):
    out = {}
    for p in paths:
        d = json.loads(Path(p).read_text())
        log, plants = listeners(d["reads"]), listeners(d.get("plants") or [])     # MODERATOR: heard only
        mem, win = score(log, plants), score(window_log(log), plants)
        mem["valid"], win["valid"] = verdict_valid(d["valid"], mem), verdict_valid(d["valid"], win)
        out[Path(p).name] = {"replay_valid": d["valid"], "budget_trips": d["budget_trips"], "n_records": d["n_records"],
                             "wmtm_env": d["wmtm_env"], "memory": mem, "window": win}
    json.dump(out, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main(sys.argv[1:])
