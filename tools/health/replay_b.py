"""Replay D2's need sensors over arm-B transcripts and write sensor_log.jsonl in the health reader's format.

    python -m tools.health.replay_b <arm-B run folder> [...] --out <dir> [--thresholds <thresholds.json>]
                                    [--cache <embedding cache dir>]

Order t-2026-12-17-omega-collapse-health-logging, Do 3: the health table's row 1 (each sensor fires on 20-80% of
baseline turns) and the B side of row 6 (off-topic rate) need D2's sensor readings on arm-B transcripts, which ran
no controller. For each B run folder (transcript.jsonl + omega_run.json) this writes <out>/<folder name>/:

  sensor_log.jsonl    one record per turn, drive_hook.sensor_record (the same builder D2's controller logs with):
                      {"event": "sensor", "round", "turn", "agent" (the speaker), "levels" (the speaker's level just
                      BEFORE the turn, the state that drives its move), "fired" (level >= threshold of the thresholds
                      file), "off_topic" (drive_hook.off_topic_call), "sat", "level_after", "thresholds_sha256"}
  sensor_replay.json  what was replayed: source folder, sha256 of transcript.jsonl and omega_run.json, the thresholds
                      file by path and sha256, the embedder (bge-small, pinned revision), counts.

The replay is the calibration's (tools/sensor_replay/replay.replay_run, which is tied to its fixed run list, so the
loop is repeated here; tests/test_health_logging.py checks the two agree): the sensors are
omega_collapse.memgoal.sensors.NeedSensors with the params of the thresholds file, the units are
tools/sensor_replay/units (sentence atoms, question and objection atoms), the vectors are local bge-small, one text per
call (float32). Nothing here changes the sensors or the thresholds: whatever is committed is read as is.

Structural check (refuses to write a folder otherwise): one record per transcript turn, every level and sat finite and
in [0, 1], every turn vector unit-norm, fired consistent with levels and thresholds, off_topic present. $0: no LLM, no
network.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np

if __package__ in (None, ""):                       # python tools/health/replay_b.py
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from omega_collapse.memgoal.sensors import NEEDS, NeedSensors
from omega_harness.drive_hook import THRESHOLDS_PATH, SensorThresholds, off_topic_call, sensor_record
from tools.sensor_replay import units as U
from tools.sensor_replay.replay import params_from

TRANSCRIPT, META = "transcript.jsonl", "omega_run.json"


def _sha(path) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load_b_run(folder) -> dict:
    """{'name', 'topic', 'arm', 'turns': [{'round', 'turn', 'speaker', 'text'}]} from one run folder."""
    with open(os.path.join(folder, META), encoding="utf-8") as fh:
        meta = json.load(fh)
    turns = []
    with open(os.path.join(folder, TRANSCRIPT), encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if not line.strip():
                continue
            t = json.loads(line)
            turns.append({"round": int(t["round"]), "turn": int(t.get("turn", i)), "speaker": t["speaker"],
                          "text": t["text"]})
    return {"name": os.path.basename(os.path.abspath(folder)), "topic": meta["topic"], "arm": meta.get("arm"),
            "turns": turns}


def unit_texts(d: dict) -> list:
    """Every text the replay embeds (topic, turns, atoms, questions, objections), as tools/sensor_replay."""
    texts = [d["topic"]]
    for t in d["turns"]:
        texts.append(t["text"])
        texts.extend(U.atoms(t["text"]))
        texts.extend(U.questions(t["text"]))
        texts.extend(U.objections(t["text"]))
    return list(dict.fromkeys(texts))


def _key(text) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class VectorSource:
    """sha256(text) -> float32 vector, from an optional .npz cache (the format of tools/sensor_replay/embed_cache,
    {keys, vecs}), else from embedder.embed (BgeEmbedder: one text per call); new vectors are added to the cache."""

    def __init__(self, embedder=None, cache_file=None):
        self.emb, self.cache_file, self.v, self.new = embedder, cache_file, {}, 0
        if cache_file and os.path.exists(cache_file):
            with np.load(cache_file) as z:
                keys, vecs = z["keys"], np.asarray(z["vecs"], dtype=np.float32)
            self.v = {str(k): vecs[i].copy() for i, k in enumerate(keys)}

    def ensure(self, texts):
        todo = [t for t in texts if _key(t) not in self.v]
        if not todo:
            return
        if self.emb is None:
            from omega_collapse.memgoal.embed import BgeEmbedder
            self.emb = BgeEmbedder()
        vecs = np.asarray(self.emb.embed(todo), dtype=np.float32)
        for t, x in zip(todo, vecs):
            self.v[_key(t)] = x.copy()
        self.new += len(todo)
        if self.cache_file:
            keys = sorted(self.v)
            os.makedirs(os.path.dirname(os.path.abspath(self.cache_file)), exist_ok=True)
            np.savez(self.cache_file + ".tmp.npz", keys=np.array(keys), vecs=np.stack([self.v[k] for k in keys]))
            os.replace(self.cache_file + ".tmp.npz", self.cache_file)

    def __call__(self, text):
        return self.v[_key(text)]


def replay_records(d: dict, vec, params, thresholds: SensorThresholds) -> list:
    """The sensor records of one B run (module docstring). vec(text) -> unit vector."""
    bank = NeedSensors(vec(d["topic"]), params)
    out = []
    for t in d["turns"]:
        opens = [vec(s) for s in U.questions(t["text"]) + U.objections(t["text"])]
        atoms = [vec(a) for a in U.atoms(t["text"])] or [vec(t["text"])]
        o = bank.observe_turn(t["speaker"], vec(t["text"]), opens, atoms)
        out.append(sensor_record(t["round"], t["turn"], t["speaker"], o["level_before"], thresholds,
                                 off_topic=off_topic_call(o), sat=o["sat"], level_after=o["level_after"]))
    return out


def check_records(d: dict, recs: list, thresholds: SensorThresholds, vec=None) -> None:
    """Structural check; raises ValueError naming the first bad record."""
    if len(recs) != len(d["turns"]):
        raise ValueError(f"{d['name']}: {len(recs)} records for {len(d['turns'])} turns")
    for t, r in zip(d["turns"], recs):
        where = f"{d['name']} turn {t['turn']}"
        if (r["round"], r["turn"], r["agent"]) != (t["round"], t["turn"], t["speaker"]):
            raise ValueError(f"{where}: record does not match the transcript turn")
        if sorted(r["levels"]) != sorted(NEEDS) or sorted(r["fired"]) != sorted(NEEDS):
            raise ValueError(f"{where}: levels/fired must name all four needs")
        for x in list(r["levels"].values()) + list(r["sat"]) + list(r["level_after"]):
            if not (math.isfinite(x) and 0.0 <= x <= 1.0):
                raise ValueError(f"{where}: value {x!r} outside [0, 1]")
        if r["fired"] != {n: r["levels"][n] >= thresholds.threshold[n] for n in NEEDS}:
            raise ValueError(f"{where}: fired flags disagree with levels and thresholds")
        if not isinstance(r.get("off_topic"), bool):
            raise ValueError(f"{where}: off_topic missing")
        if r.get("thresholds_sha256") != thresholds.sha256:
            raise ValueError(f"{where}: thresholds_sha256 differs from the file used")
    if vec is not None:
        for t in d["turns"]:
            nrm = float(np.linalg.norm(vec(t["text"])))
            if abs(nrm - 1.0) > 1e-3:
                raise ValueError(f"{d['name']} turn {t['turn']}: vector norm {nrm}")


def replay_folder(folder, out_dir, thresholds_path=THRESHOLDS_PATH, cache_dir=None, embedder=None) -> dict:
    thr = SensorThresholds(thresholds_path)
    params = params_from(thr.path)
    d = load_b_run(folder)
    texts = unit_texts(d)
    vec = VectorSource(embedder, os.path.join(cache_dir, f"{d['name']}.npz") if cache_dir else None)
    vec.ensure(texts)
    recs = replay_records(d, vec, params, thr)
    check_records(d, recs, thr, vec)
    dest = os.path.join(out_dir, d["name"])
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "sensor_log.jsonl"), "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    emb = vec.emb
    meta = {
        "tool": "tools/health/replay_b.py", "source": os.path.relpath(os.path.abspath(folder)),
        "arm": d["arm"], "topic": d["topic"], "n_turns": len(d["turns"]), "n_records": len(recs),
        "transcript_sha256": _sha(os.path.join(folder, TRANSCRIPT)), "omega_run_sha256": _sha(os.path.join(folder, META)),
        "thresholds": thr.ref(),
        "embedder": {"name": getattr(emb, "name", None), "revision": getattr(emb, "revision", None),
                     "texts": len(texts), "embedded_now": vec.new, "from_cache": len(texts) - vec.new},
        "record": "one per turn: the speaker's level before the turn (levels), fired = level >= threshold, "
                  "off_topic = drive_hook.off_topic_call (Coherence satisfaction 0), sat, level_after",
        "fire_share": {n: sum(r["fired"][n] for r in recs) / len(recs) for n in NEEDS},
        "off_topic_share": sum(r["off_topic"] for r in recs) / len(recs),
    }
    with open(os.path.join(dest, "sensor_replay.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Replay D2's NeedSensors over arm-B transcripts (sensor_log.jsonl).")
    ap.add_argument("runs", nargs="+", help="arm-B run folders (transcript.jsonl, omega_run.json)")
    ap.add_argument("--out", required=True, help="output dir; one sub-folder per run")
    ap.add_argument("--thresholds", default=THRESHOLDS_PATH, help="sensor thresholds file (default: the committed one)")
    ap.add_argument("--cache", help="embedding cache dir (.npz per run; keep it outside the repository)")
    a = ap.parse_args(argv)
    for f in a.runs:
        m = replay_folder(f, a.out, a.thresholds, a.cache)
        print(f"{m['source']}: {m['n_records']} records, fire " +
              " ".join(f"{n} {m['fire_share'][n]:.3f}" for n in NEEDS) +
              f", off_topic {m['off_topic_share']:.3f}; thresholds {m['thresholds']['sha256'][:12]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
