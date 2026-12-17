"""sensor-fix Do 5: rebuild the fire-rate and peg tables from the committed thresholds.json alone and compare
them exactly with report.json. $0, offline.

usage: python -m tools.sensor_replay.reproduce CACHE_DIR [CALIB_DIR] [--tol-turns K]   (default results/sensor_calib, K=0)
Exit 0 iff every max-pegged-rounds entry is identical and every fire rate is identical (K=0, the default) or
differs by at most K turns of that run (K>0). The thresholds are exact pooled-B medians, so one B turn sits
bit-exactly on a threshold; a bge cache rebuilt on another machine can move that turn by ~1e-7 and flip it
(sensor-fix review 1). With the worker's cache K=0 holds; off-machine use --tol-turns 1.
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
    tol = 0
    if "--tol-turns" in argv:
        i = argv.index("--tol-turns")
        tol = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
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
        n = levels[run].shape[0]
        dturns = [abs(round((a - b) * n)) for a, b in zip(rates[run], rep["fire_rate"][run])]
        same_f = rates[run] == rep["fire_rate"][run] if tol == 0 else max(dturns) <= tol
        same_p = mp["hi"] == rep["health"][run]["max_pegged_rounds_hi"] and mp["lo"] == rep["health"][run]["max_pegged_rounds_lo"]
        bad += (not same_f) + (not same_p)
        print(run, "fire", [round(100 * x, 1) for x in rates[run]], "==" if rates[run] == rep["fire_rate"][run] else ("within %d turn(s)" % max(dturns) if same_f else "DIFF"),
              "| peg hi", mp["hi"], "lo", mp["lo"], "==" if same_p else "DIFF")
    print("REPRODUCE", "OK" if bad == 0 else f"FAIL {bad}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
