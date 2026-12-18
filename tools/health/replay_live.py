"""Replay D2's push sensors over live D2/R run logs through the LIVE input path (dev-round-3 Do 2 gate).

Per turn of <run>/transcript.jsonl: omega_harness.drive_hook.sensor_inputs (the function the live hook and
DriveD2._observe call) -> NeedSensors.observe_turn (params from the thresholds file, as make_sensors builds them
live) -> drive_hook.observe_records (the live log records). No LLM call: the live logs keep only the count of each
turn's extracted agenda atoms, not their texts, so a stand-in extraction gives ex.new = the turn's lexical atoms
(tools/sensor_replay/units.atoms, as the B replay). Open input = sensor_inputs' own (the turn's questions and
objections). Vectors come from the bge cache of tools/health/replay_b.VectorSource.
Writes <out>/<run>/controller_log.jsonl (observe + sensor records) and sensor_replay.json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from omega_collapse.memgoal.drive_controller import sensor_params
from omega_collapse.memgoal.sensors import NEEDS, NeedSensors
from omega_harness import drive_hook as DH
from tools.health.replay_b import TRANSCRIPT, META, VectorSource, _sha, load_b_run, unit_texts
from tools.sensor_replay import units as U


class _Emb:
    """embed(texts) over a VectorSource (texts pre-embedded with ensure)."""
    def __init__(self, vec):
        self.vec = vec

    def embed(self, texts):
        return [self.vec(t) for t in texts]


def standin_ex(text):
    return SimpleNamespace(new=[SimpleNamespace(kind="Proposal", text=a) for a in U.atoms(text)])


def replay_records(d, emb, thr) -> list:
    params, _ = sensor_params(thr)
    bank = NeedSensors(emb.embed([d["topic"]])[0], params)
    out = []
    for t in d["turns"]:
        utt = {"round": t["round"], "turn": t["turn"], "speaker": t["speaker"], "text": t["text"]}
        vec = emb.embed([t["text"]])[0]
        atom_vecs, open_vecs = DH.sensor_inputs(emb, standin_ex(t["text"]), None, t["text"])
        o = bank.observe_turn(t["speaker"], vec, open_vecs=open_vecs, atom_vecs=atom_vecs)
        out.extend(DH.observe_records(utt, o, len(open_vecs), thr))
    return out


def check(d, recs, thr):
    """Structural check; raises ValueError on the first bad unit."""
    sens = [r for r in recs if r["event"] == "sensor"]
    if len(sens) != len(d["turns"]) or len(recs) != 2 * len(d["turns"]):
        raise ValueError(f"{d['name']}: {len(sens)} sensor records for {len(d['turns'])} turns")
    for t, r in zip(d["turns"], sens):
        lv = r["levels"]
        if (r["round"], r["agent"]) != (t["round"], t["speaker"]):
            raise ValueError(f"{d['name']} turn {t['turn']}: record out of order")
        if any(not (0.0 <= lv[n] <= 1.0) for n in NEEDS):
            raise ValueError(f"{d['name']} turn {t['turn']}: level outside [0, 1]")
        if r["fired"] != {n: lv[n] >= thr.threshold[n] for n in NEEDS}:
            raise ValueError(f"{d['name']} turn {t['turn']}: fired flags disagree with thresholds")
        if r.get("thresholds_sha256") != thr.sha256:
            raise ValueError(f"{d['name']} turn {t['turn']}: thresholds sha differs")


def replay_folder(folder, out_dir, thresholds_path=DH.THRESHOLDS_PATH, cache_dir=None) -> dict:
    thr = DH.SensorThresholds(thresholds_path)
    d = load_b_run(folder)
    vec = VectorSource(None, os.path.join(cache_dir, f"{d['name']}.npz") if cache_dir else None)
    vec.ensure(unit_texts(d))
    recs = replay_records(d, _Emb(vec), thr)
    check(d, recs, thr)
    dest = os.path.join(out_dir, d["name"])
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "controller_log.jsonl"), "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    sens = [r for r in recs if r["event"] == "sensor"]
    meta = {"tool": "tools/health/replay_live.py", "source": os.path.relpath(os.path.abspath(folder)),
            "arm": d["arm"], "topic": d["topic"], "n_turns": len(d["turns"]),
            "transcript_sha256": _sha(os.path.join(folder, TRANSCRIPT)),
            "omega_run_sha256": _sha(os.path.join(folder, META)), "thresholds": thr.ref(),
            "embedder": {"texts_embedded_now": vec.new},
            "input_path": "drive_hook.sensor_inputs(emb, stand-in ex(new=units.atoms(text)), None, text)",
            "fire_share": {n: sum(r["fired"][n] for r in sens) / len(sens) for n in NEEDS},
            "off_topic_share": sum(bool(r.get("off_topic")) for r in sens) / len(sens)}
    with open(os.path.join(dest, "sensor_replay.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--thresholds", default=DH.THRESHOLDS_PATH)
    ap.add_argument("--cache", help="embedding cache dir (outside the repository)")
    a = ap.parse_args(argv)
    for f in a.runs:
        m = replay_folder(f, a.out, a.thresholds, a.cache)
        print(f"{m['source']}: {m['n_turns']} turns, fire " + " ".join(f"{n} {m['fire_share'][n]:.3f}" for n in NEEDS)
              + f", off_topic {m['off_topic_share']:.3f}; thresholds {m['thresholds']['sha256'][:12]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
