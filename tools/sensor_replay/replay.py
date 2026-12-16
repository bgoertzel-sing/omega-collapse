"""Replay the D2 sensors over the six allowed s1_ds A/B runs from the bge cache. $0, offline.

usage: python -m tools.sensor_replay.replay CACHE_DIR PARAMS_JSON OUT_JSON
Writes per-run, per-turn raw satisfactions and the speaker's need levels just BEFORE the move (the state that drives it);
a need fires on a turn when that level >= its threshold.
"""
from __future__ import annotations

import hashlib
import json
import sys

import numpy as np

from omega_collapse.memgoal.sensors import NEEDS, NeedSensors, SensorParams
from tools.sensor_replay import units as u


def load_vecs(cache: str, run: str) -> dict:
    z = np.load(f"{cache}/{run}.npz")
    return {k: z["vecs"][i] for i, k in enumerate(z["keys"])}


def _v(vecs: dict, text: str) -> np.ndarray:
    return vecs[hashlib.sha256(text.encode()).hexdigest()]


def replay_run(cache: str, run: str, params: SensorParams) -> dict:
    d = u.load_run(run)
    vecs = load_vecs(cache, run)
    bank = NeedSensors(_v(vecs, d["topic"]), params)
    sat, lev, spk, first = [], [], [], []
    seen = set()
    for t in d["turns"]:
        opens = [_v(vecs, s) for s in u.questions(t["text"]) + u.objections(t["text"])]
        r = bank.observe_turn(t["speaker"], _v(vecs, t["text"]), opens)
        sat.append(r["sat"].tolist())
        lev.append(r["level_before"].tolist())
        spk.append(t["speaker"])
        first.append(t["speaker"] not in seen)
        seen.add(t["speaker"])
    return {"run": run, "n_turns": len(d["turns"]), "speaker": spk, "first_own": first, "sat": sat, "level": lev}


def params_from(path: str) -> SensorParams:
    with open(path) as f:
        cfg = json.load(f)
    p = dict(cfg["params"])
    for k in ("rate", "gain"):
        p[k] = tuple(p[k])
    return SensorParams(**p)


def main(argv):
    cache, ppath, out = argv
    params = params_from(ppath)
    res = {"needs": list(NEEDS), "runs": [replay_run(cache, r, params) for r in u.RUNS], "opened": list(u.OPENED)}
    with open(out, "w") as f:
        json.dump(res, f)
    print("wrote", out, sum(r["n_turns"] for r in res["runs"]), "turns")


if __name__ == "__main__":
    main(sys.argv[1:])
