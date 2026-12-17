"""sensor-fix Do 5: rebuild the fire-rate and peg tables from the committed thresholds.json alone and compare
them exactly with report.json. $0, offline.

usage: python -m tools.sensor_replay.reproduce CACHE_DIR [CALIB_DIR]   (default results/sensor_calib)
Exit 0 iff every fire rate and every max-pegged-rounds entry is identical (==, no tolerance).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

from omega_collapse.memgoal.sensors import NEEDS, SensorParams
from tools.sensor_replay import units as u
from tools.sensor_replay.calibrate import fire_rates, max_pegged_rounds
from tools.sensor_replay.replay import replay_run


def main(argv):
    cache = argv[0]
    d = argv[1] if len(argv) > 1 else "results/sensor_calib"
    th = json.load(open(os.path.join(d, "thresholds.json")))
    rep = json.load(open(os.path.join(d, "report.json")))
    p = dict(th["params"])
    p["rate"], p["gain"] = tuple(p["rate"]), tuple(p["gain"])
    params = SensorParams(**p)
    thr = np.array([th["threshold"][n] for n in NEEDS])
    runs = [replay_run(cache, r, params) for r in u.RUNS]
    levels = {r["run"]: np.asarray(r["level"], dtype=float) for r in runs}
    rates = fire_rates(levels, thr)
    bad = 0
    for r in runs:
        run = r["run"]
        mp = max_pegged_rounds(r, levels[run])
        same_f = rates[run] == rep["fire_rate"][run]
        same_p = mp["hi"] == rep["health"][run]["max_pegged_rounds_hi"] and mp["lo"] == rep["health"][run]["max_pegged_rounds_lo"]
        bad += (not same_f) + (not same_p)
        print(run, "fire", [round(100 * x, 1) for x in rates[run]], "==" if same_f else "DIFF",
              "| peg hi", mp["hi"], "lo", mp["lo"], "==" if same_p else "DIFF")
    print("REPRODUCE", "OK" if bad == 0 else f"FAIL {bad}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
