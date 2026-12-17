"""Is there ONE threshold per need that puts all six runs in 20-80%? $0, offline.

usage: python -m tools.sensor_replay.feasibility CACHE_DIR [THRESHOLDS_JSON]
A threshold t gives run r a fire rate in [20%, 80%] iff p20_r <= t <= p80_r (fire_if level >= t).
So a shared t exists iff max_r p20_r <= min_r p80_r. Prints both bounds and per-run p20/p50/p80.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from omega_collapse.memgoal.sensors import NEEDS, SensorParams
from tools.sensor_replay import units as u
from tools.sensor_replay.replay import replay_run


def main(argv):
    cache = argv[0]
    path = argv[1] if len(argv) > 1 else "results/sensor_calib/thresholds.json"
    p = dict(json.load(open(path))["params"])
    p["rate"], p["gain"] = tuple(p["rate"]), tuple(p["gain"])
    params = SensorParams(**p)
    lv = {r: np.asarray(replay_run(cache, r, params)["level"]) for r in u.RUNS}
    for k, n in enumerate(NEEDS):
        lo = max(np.percentile(lv[r][:, k], 20) for r in u.RUNS)
        hi = min(np.percentile(lv[r][:, k], 80) for r in u.RUNS)
        print(n, "feasible" if lo <= hi else "INFEASIBLE", f"max_p20={lo:.4f} min_p80={hi:.4f}",
              {r: np.percentile(lv[r][:, k], [20, 50, 80]).round(3).tolist() for r in u.RUNS})


if __name__ == "__main__":
    main(sys.argv[1:])
