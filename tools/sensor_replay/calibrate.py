"""Calibrate the D2 sensors on the six s1_ds A/B runs and report offline health (PROPOSAL s4.3). $0, offline.

usage: python -m tools.sensor_replay.calibrate CACHE_DIR OUT_DIR
Stage 1: replay with wide affine maps, recover the raw readings, set each map to the pooled p5..p95 of raw
(Uptake: only turns with a window, i.e. a previous own move and others' turns since it).
Stage 2: replay with those maps; each need's threshold = the pooled median of its level over all 6131 turns.
Robustness (order "useless if" #1): leave-one-run-out, the threshold refit on the other 5 runs must still give
20-80% on the held-out run. Writes OUT_DIR/thresholds.json (the one fixed file) and OUT_DIR/report.json.
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys

import numpy as np

from omega_collapse.memgoal.sensors import NEEDS, SensorParams
from tools.sensor_replay import units as u
from tools.sensor_replay.replay import replay_run

WIDE = 2.0
CLO_WIDE = 50.0
BAND = (0.20, 0.80)


def _arr(runs, key):
    return {r["run"]: np.asarray(r[key], dtype=float) for r in runs}


def fire_rates(levels: dict, thr: np.ndarray) -> dict:
    return {run: (lv >= thr).mean(axis=0).tolist() for run, lv in levels.items()}


def main(argv):
    cache, out = argv
    os.makedirs(out, exist_ok=True)
    base = SensorParams()
    wide = dataclasses.replace(base, nov_lo=-WIDE, nov_hi=WIDE, coh_lo=-WIDE, coh_hi=WIDE, upt_lo=-WIDE, upt_hi=WIDE,
                               clo_lo=0.0, clo_hi=CLO_WIDE)
    s1 = [replay_run(cache, r, wide) for r in u.RUNS]
    sat1 = np.concatenate([np.asarray(r["sat"]) for r in s1])
    raw = sat1[:, :3] * (2 * WIDE) - WIDE
    win = raw[:, 2] > -WIDE + 1e-9       # Uptake defined: a previous own move and others' turns since
    mass = (1.0 - sat1[:, 3]) * CLO_WIDE
    lo = [np.percentile(raw[:, 0], 5), np.percentile(raw[:, 1], 5), np.percentile(raw[win, 2], 5)]
    hi = [np.percentile(raw[:, 0], 95), np.percentile(raw[:, 1], 95), np.percentile(raw[win, 2], 95)]
    params = dataclasses.replace(base, nov_lo=float(lo[0]), nov_hi=float(hi[0]), coh_lo=float(lo[1]),
                                 coh_hi=float(hi[1]), upt_lo=float(lo[2]), upt_hi=float(hi[2]),
                                 clo_lo=float(np.percentile(mass, 5)), clo_hi=float(np.percentile(mass, 95)))
    s2 = [replay_run(cache, r, params) for r in u.RUNS]
    levels = _arr(s2, "level")
    sats = _arr(s2, "sat")
    pooled = np.concatenate(list(levels.values()))
    thr = np.median(pooled, axis=0)
    rates = fire_rates(levels, thr)
    loro = {}
    for run in u.RUNS:
        rest = np.concatenate([lv for r, lv in levels.items() if r != run])
        t = np.median(rest, axis=0)
        loro[run] = {"threshold": t.tolist(), "fire": (levels[run] >= t).mean(axis=0).tolist()}
    health = {}
    for run, lv in levels.items():
        health[run] = {"pegged_hi": (lv > 0.9).mean(axis=0).tolist(), "pegged_lo": (lv < 0.1).mean(axis=0).tolist(),
                       "corr_nov_coh_level": float(np.corrcoef(lv[:, 0], lv[:, 1])[0, 1]),
                       "corr_nov_coh_sat": float(np.corrcoef(sats[run][:, 0], sats[run][:, 1])[0, 1])}
    pl = pooled
    ps = np.concatenate(list(sats.values()))
    pool = {"corr_nov_coh_level": float(np.corrcoef(pl[:, 0], pl[:, 1])[0, 1]),
            "corr_nov_coh_sat": float(np.corrcoef(ps[:, 0], ps[:, 1])[0, 1]),
            "level_quantiles": {n: np.percentile(pl[:, k], [5, 25, 50, 75, 95]).round(4).tolist()
                                for k, n in enumerate(NEEDS)},
            "margin_p40_p60": {n: float(np.percentile(pl[:, k], 60) - np.percentile(pl[:, k], 40))
                               for k, n in enumerate(NEEDS)}}
    p = dataclasses.asdict(params)
    p["rate"], p["gain"] = list(p["rate"]), list(p["gain"])
    th = {"needs": list(NEEDS), "fire_if": "level >= threshold",
          "threshold": {n: round(float(thr[k]), 6) for k, n in enumerate(NEEDS)},
          "params": p, "calibrated_on": [f"{u.TDIR}/{r}" for r in u.RUNS], "band": list(BAND)}
    with open(os.path.join(out, "thresholds.json"), "w") as f:
        json.dump(th, f, indent=1, sort_keys=True)
        f.write("\n")
    rep = {"fire_rate": rates, "loro": loro, "health": health, "pooled": pool,
           "n_turns": {r["run"]: r["n_turns"] for r in s2}, "opened": list(u.OPENED)}
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
        f.write("\n")
    for run in u.RUNS:
        print(run, " ".join(f"{n[:3]}={100*x:5.1f}%" for n, x in zip(NEEDS, rates[run])),
              "| LORO", " ".join(f"{100*x:5.1f}" for x in loro[run]["fire"]),
              "| peg>.9", " ".join(f"{100*x:4.1f}" for x in health[run]["pegged_hi"]),
              "| peg<.1", " ".join(f"{100*x:4.1f}" for x in health[run]["pegged_lo"]),
              f"| r(N,C)={health[run]['corr_nov_coh_level']:+.2f}")
    print("thresholds", th["threshold"], "pooled", pool)


if __name__ == "__main__":
    main(sys.argv[1:])
