"""Reader for the mechanism-health table (tools/health/table.py): the ONE place that knows run-log field names.

The table never opens a file or names a log field itself; it asks this module. A later log change (D2's controller or
sensors adding fields, a renamed status key) is therefore an edit here only.

What is read, per run folder (all optional; anything absent comes back as None, never as a default):

  controller_log.jsonl  the controller's log: DriveHook (omega_harness/drive_hook.py, written by dthin.LazyDrive.close)
                        or D2's DriveD2 (memgoal/drive_controller.py: mock_run writes it in the run folder,
                        LazyD2 in <run>/d2/, read as a fallback).
                        "move" events: round, agent, kind (gc-action id or null), targets, failed.
                        "sensor" events (drive_hook.sensor_record): one per sensor call: round, turn, agent,
                        levels {need: level in [0, 1]}, fired {need: bool}, off_topic (bool, the Coherence sensor's
                        off-topic call), thresholds_sha256.
  sensor_log.jsonl      the same "sensor" records for a run that has no controller (arm B): D2's sensors replayed
                        over the B transcript (tools/health/replay_b.py). Also read for a D2/R run if its controller
                        log has no sensor events. Its sensor_replay.json names the thresholds file.
  omega_run.json        harness metadata: arm, topic, seed, total_rounds.
  flags.json            mock-run metadata (drive_controller.mock_run): arm, rounds, seed, ...
  drive status          Drive.status() per agent ({agent: {"samples": {kind: {need: n}}, "raw"?: v2 status}}), looked
                        up in this order: flags.json provider_flags.drive_status, flags.json provider_flags.d2_status
                        (s1_run --arm D2), flags.json drive_status,
                        flags.json d2_status (DriveD2), omega_run.json memory_flags.drive_status, omega_run.json
                        memory_flags.d2_status, drive_status.json, ../summary.json drive_status
                        (the layout of tools/s2_eval/arm_r_mock.py).
  thresholds reference  {"path", "sha256", ...} of the sensor thresholds file behind the "fired" flags: flags.json
                        sensor_thresholds, flags.json provider_flags.sensor_thresholds (s1_run --arm D2), omega_run.json memory_flags.sensor_thresholds, or sensor_replay.json
                        thresholds (B replay); every sensor record also carries thresholds_sha256.
  v2 status snapshots   GoalChainer v2 "status" answers (gc_runner / drive.py "status" op): drive status "raw" per
                        agent, else files status_final_<agent>.json or v2_status_<agent>.json in the run folder
                        (the layout of tools/gc_spike). snapshot.samples[] = one per (attempt, need) with
                        "expected" (v2's expectation of the level change when the sample was taken) and "change"
                        (the realised level change); snapshot.changes[] = per (action, need) with "count".

Malformed values (a level outside [0, 1], a non-bool fired flag, a move with targets that is not a list, a sample count
that is not a non-negative integer, a record whose thresholds_sha256 differs from the run's named file) raise LogError:
the table refuses a log it cannot read rather than guessing.
"""
from __future__ import annotations

import glob
import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from omega_harness.drive import KINDS, NEEDS   # the six gc-action ids and the four needs of omega_d2.metta

CONTROLLER_LOG = "controller_log.jsonl"
CONTROLLER_LOG_D2 = os.path.join("d2", "controller_log.jsonl")     # memgoal LazyD2's location
SENSOR_LOG = "sensor_log.jsonl"
SENSOR_REPLAY_META = "sensor_replay.json"
RUN_META = "omega_run.json"
MOCK_FLAGS = "flags.json"

# The fields a row needs, as printed in a MISSING row and listed in the report (what D2 must log).
FIELDS = {
    "moves": 'controller_log.jsonl "move" events with "round", "kind", "targets"',
    "sensor_fired": ('sensor readings with per-need "fired" flags: controller_log.jsonl event "sensor" '
                     '{"round", "turn", "agent", "fired": {need: bool}} for every need '
                     + "/".join(NEEDS)),
    "sensor_levels": ('sensor readings with per-need levels: controller_log.jsonl event "sensor" '
                      '{"round", "turn", "agent", "levels": {need: level in [0, 1]}} for every need '
                      + "/".join(NEEDS)),
    "sensor_off_topic": ('the Coherence sensor\'s off-topic call per reading: controller_log.jsonl event "sensor" '
                         '{"round", "turn", "agent", "off_topic": bool}'),
    "b_sensor_fired": ('arm-B baseline sensor readings: <B run>/sensor_log.jsonl, records {"event": "sensor", '
                       '"round", "turn", "agent", "fired": {need: bool}} from D2\'s sensors replayed over the B '
                       'transcript (and --b <B run folders> on the command line)'),
    "b_sensor_off_topic": ('arm-B off-topic calls: <B run>/sensor_log.jsonl records {"event": "sensor", "off_topic": '
                           'bool} from the Coherence sensor replayed over the B transcript (and --b <B run folders>)'),
    "v2_samples": ('v2 status snapshot per agent with snapshot.samples[] {"action", "need", "expected", "change"}: '
                   'keep Drive.status()\'s v2 "raw" status in the logged drive_status '
                   '(drive_status[agent]["raw"]), or write status_final_<agent>.json'),
    "sample_counts": ('per-kind sample counts: drive_status[agent]["samples"] {kind: {need: n}} '
                      '(Drive.status) or a v2 status snapshot (snapshot.changes[].count)'),
    "thresholds": ('the sensor thresholds file behind the "fired" flags, named by sha256: flags.json / omega_run.json '
                   'memory_flags "sensor_thresholds" {"path", "sha256"}, or sensor_replay.json "thresholds"'),
}


class LogError(ValueError):
    """A log the table cannot read without guessing."""


@dataclass
class Move:
    round: int
    agent: str
    kind: str
    targets: List[str]


@dataclass
class Reading:
    round: int
    turn: Optional[int]
    agent: Optional[str]
    levels: Dict[str, float] = field(default_factory=dict)    # only the needs present in the record
    fired: Dict[str, bool] = field(default_factory=dict)      # only the needs present in the record
    off_topic: Optional[bool] = None                          # None = not in the record


@dataclass
class RunLogs:
    path: str
    events: Optional[list] = None            # controller_log.jsonl, or None if absent
    meta: Optional[dict] = None              # omega_run.json
    sensor_records: Optional[list] = None    # sensor events (controller log) or sensor_log.jsonl records
    sensor_source: Optional[str] = None
    drive_status: Optional[dict] = None
    drive_status_source: Optional[str] = None
    v2_snapshots: Optional[Dict[str, dict]] = None
    v2_source: Optional[str] = None
    thresholds: Optional[dict] = None        # {"path", "sha256", ...} of the thresholds file, or None
    thresholds_source: Optional[str] = None
    flags: Optional[dict] = None             # flags.json (mock runs)
    sources: Dict[str, str] = field(default_factory=dict)


def _jsonl(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise LogError(f"{path}:{i}: not JSON ({e})") from e
    return out


def _json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as e:
        raise LogError(f"{path}: not JSON ({e})") from e


def _snapshot(status):
    """The snapshot dict of a v2 status answer (accepts the answer, its "snapshot", or a gc_runner response)."""
    if not isinstance(status, dict):
        return None
    if "result" in status and isinstance(status["result"], dict):      # gc_runner response line
        status = status["result"]
    snap = status.get("snapshot", status)
    if isinstance(snap, dict) and ("samples" in snap or "changes" in snap or "expectations" in snap):
        return snap
    return None


def _find_drive_status(path, meta, fl=None):
    if isinstance(fl, dict):
        pf = fl.get("provider_flags")
        if isinstance(pf, dict) and isinstance(pf.get("drive_status"), dict):
            return pf["drive_status"], "flags.json provider_flags.drive_status"
        if isinstance(pf, dict) and isinstance(pf.get("d2_status"), dict):      # s1_run --arm D2 (LazyD2.run_flags)
            return pf["d2_status"], "flags.json provider_flags.d2_status"
        if isinstance(fl.get("drive_status"), dict):
            return fl["drive_status"], "flags.json drive_status"
        if isinstance(fl.get("d2_status"), dict):
            return fl["d2_status"], "flags.json d2_status"
    mf = (meta or {}).get("memory_flags")
    if isinstance(mf, dict) and isinstance(mf.get("drive_status"), dict):
        return mf["drive_status"], "omega_run.json memory_flags.drive_status"
    if isinstance(mf, dict) and isinstance(mf.get("d2_status"), dict):
        return mf["d2_status"], "omega_run.json memory_flags.d2_status"
    p = os.path.join(path, "drive_status.json")
    if os.path.exists(p):
        return _json(p), "drive_status.json"
    p = os.path.join(os.path.dirname(os.path.abspath(path)), "summary.json")
    if os.path.exists(p):
        sm = _json(p)
        if isinstance(sm, dict) and isinstance(sm.get("drive_status"), dict):
            return sm["drive_status"], "../summary.json drive_status"
    return None, None


def load_run(path) -> RunLogs:
    path = str(path)
    if not os.path.isdir(path):
        raise LogError(f"{path}: not a run folder")
    r = RunLogs(path=path)
    for name in (CONTROLLER_LOG, CONTROLLER_LOG_D2):
        p = os.path.join(path, name)
        if os.path.exists(p):
            r.events = _jsonl(p)
            r.sources["controller_log"] = name
            break
    p = os.path.join(path, RUN_META)
    if os.path.exists(p):
        r.meta = _json(p)
        r.sources["meta"] = RUN_META
    p = os.path.join(path, MOCK_FLAGS)
    if os.path.exists(p):
        fl = _json(p)
        r.flags = fl if isinstance(fl, dict) else None
        if r.meta is None and r.flags is not None and r.flags.get("arm"):
            r.sources["meta"] = MOCK_FLAGS
    sens = [e for e in (r.events or []) if e.get("event") == "sensor"]
    if sens:
        r.sensor_records, r.sensor_source = sens, CONTROLLER_LOG + ' "sensor" events'
    elif os.path.exists(os.path.join(path, SENSOR_LOG)):
        recs = [e for e in _jsonl(os.path.join(path, SENSOR_LOG)) if e.get("event", "sensor") == "sensor"]
        r.sensor_records, r.sensor_source = recs, SENSOR_LOG
    if r.sensor_source:
        r.sources["sensors"] = r.sensor_source
    r.thresholds, r.thresholds_source = _find_thresholds(path, r.meta, r.flags)
    if r.thresholds_source:
        r.sources["thresholds"] = r.thresholds_source
    if r.thresholds is not None:
        for e in r.sensor_records or []:
            s = e.get("thresholds_sha256")
            if s is not None and s != r.thresholds["sha256"]:
                raise LogError(f"{path}: a sensor record names thresholds {s[:12]}..., the run names "
                               f"{r.thresholds['sha256'][:12]}...")
    r.drive_status, r.drive_status_source = _find_drive_status(path, r.meta, r.flags)
    if r.drive_status_source:
        r.sources["drive_status"] = r.drive_status_source
    snaps = {}
    for agent, st in (r.drive_status or {}).items():
        s = _snapshot(st.get("raw")) if isinstance(st, dict) else None
        if s is not None:
            snaps[agent] = s
    if snaps:
        r.v2_snapshots, r.v2_source = snaps, (r.drive_status_source or "") + ' [agent]["raw"]'
    else:
        files = sorted(glob.glob(os.path.join(path, "status_final_*.json")) +
                       glob.glob(os.path.join(path, "v2_status_*.json")))
        for f in files:
            s = _snapshot(_json(f))
            if s is not None:
                agent = os.path.basename(f).rsplit(".", 1)[0].replace("status_final_", "").replace("v2_status_", "")
                snaps[agent] = s
        if snaps:
            r.v2_snapshots, r.v2_source = snaps, ", ".join(os.path.basename(f) for f in files)
    if r.v2_source:
        r.sources["v2_status"] = r.v2_source
    return r


def _find_thresholds(path, meta, fl):
    cands = []
    if isinstance(fl, dict):
        cands.append((fl.get("sensor_thresholds"), "flags.json sensor_thresholds"))
        pf = fl.get("provider_flags")
        if isinstance(pf, dict):                                                 # s1_run --arm D2 (LazyD2.run_flags)
            cands.append((pf.get("sensor_thresholds"), "flags.json provider_flags.sensor_thresholds"))
    mf = (meta or {}).get("memory_flags")
    if isinstance(mf, dict):
        cands.append((mf.get("sensor_thresholds"), "omega_run.json memory_flags.sensor_thresholds"))
    p = os.path.join(path, SENSOR_REPLAY_META)
    if os.path.exists(p):
        sm = _json(p)
        cands.append((sm.get("thresholds") if isinstance(sm, dict) else None, SENSOR_REPLAY_META + " thresholds"))
    for t, src in cands:
        if t is None:
            continue
        if not isinstance(t, dict) or not isinstance(t.get("sha256"), str) or len(t["sha256"]) != 64:
            raise LogError(f"{path}: {src} must be {{'path', 'sha256'}}, got {t!r}")
        return t, src
    return None, None


# ----------------------------------------------------------------------------------------------- field access
def thresholds_ref(r: RunLogs) -> Optional[dict]:
    """{"path", "sha256", ...} of the thresholds file the run's "fired" flags come from, or None if not named."""
    return r.thresholds


def meta_value(r: RunLogs, key):
    """A run-metadata value (omega_run.json, else the mock run's flags.json; "rounds" stands for total_rounds)."""
    if r.meta and r.meta.get(key) is not None:
        return r.meta[key]
    if r.flags:
        if key == "total_rounds":
            key = "rounds"
        return r.flags.get(key)
    return None


def arm(r: RunLogs) -> Optional[str]:
    if r.meta and r.meta.get("arm"):
        return r.meta["arm"]
    if r.flags and r.flags.get("arm"):
        return r.flags["arm"]
    for e in r.events or []:
        if e.get("arm"):
            return e["arm"]
    return None


def last_round(r: RunLogs) -> Optional[int]:
    """The last round the logs cover: the largest round in the controller log (moves are one per agent per round)."""
    rounds = [e["round"] for e in (r.events or []) if isinstance(e.get("round"), int)]
    return max(rounds) if rounds else None


def total_rounds(r: RunLogs) -> Optional[int]:
    v = meta_value(r, "total_rounds")
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def moves(r: RunLogs) -> Optional[List[Move]]:
    """Moves actually made (kind not null, decision not failed), or None when there is no controller log."""
    if r.events is None:
        return None
    out = []
    for e in r.events:
        if e.get("event") != "move" or e.get("failed") or e.get("kind") is None:
            continue
        if e["kind"] not in KINDS:
            raise LogError(f"{r.path}: unknown move kind {e['kind']!r}")
        t = e.get("targets")
        if not isinstance(t, list):
            raise LogError(f"{r.path}: move in round {e.get('round')} has targets {t!r}, expected a list")
        if not isinstance(e.get("round"), int):
            raise LogError(f"{r.path}: move without an integer round: {e!r}")
        out.append(Move(e["round"], e.get("agent"), e["kind"], list(t)))
    return out


def sensor_readings(r: RunLogs) -> Optional[List[Reading]]:
    """Sensor readings, or None when the run logged none. A need absent from a record is absent from the Reading
    (never defaulted to 0 or False)."""
    if r.sensor_records is None:
        return None
    out = []
    for e in r.sensor_records:
        rnd = e.get("round")
        if not isinstance(rnd, int):
            raise LogError(f"{r.path}: sensor record without an integer round: {e!r}")
        lv, fd = {}, {}
        for n, x in (e.get("levels") or {}).items():
            if n not in NEEDS:
                raise LogError(f"{r.path}: unknown need {n!r} in sensor levels")
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0.0 <= x <= 1.0:
                raise LogError(f"{r.path}: level of {n} must be in [0, 1], got {x!r}")
            lv[n] = float(x)
        for n, b in (e.get("fired") or {}).items():
            if n not in NEEDS:
                raise LogError(f"{r.path}: unknown need {n!r} in sensor fired flags")
            if not isinstance(b, bool):
                raise LogError(f"{r.path}: fired[{n}] must be a bool, got {b!r}")
            fd[n] = b
        ot = e.get("off_topic")
        if ot is not None and not isinstance(ot, bool):
            raise LogError(f"{r.path}: off_topic must be a bool, got {ot!r}")
        out.append(Reading(rnd, e.get("turn"), e.get("agent"), lv, fd, ot))
    return out


def sample_counts(r: RunLogs) -> Optional[Dict[str, Dict[str, Dict[str, int]]]]:
    """{agent: {kind: {need: n}}} from the drive status (Drive.status "samples", itself from v2 status), else from v2
    status snapshots (changes[].count); None when neither was logged."""
    if r.drive_status:
        out = {}
        for agent, st in r.drive_status.items():
            if isinstance(st, dict) and isinstance(st.get("samples"), dict):
                out[agent] = {}
                for k, d in st["samples"].items():
                    if not isinstance(d, dict):
                        raise LogError(f"{r.path}: samples of {agent}/{k} must be {{need: n}}, got {d!r}")
                    out[agent][k] = {n: _count(r, c, f"{agent}/{k}/{n}") for n, c in d.items()}
        if out:
            return out
    if r.v2_snapshots:
        out = {}
        for agent, snap in r.v2_snapshots.items():
            d = {}
            for e in snap.get("changes") or snap.get("expectations") or []:
                a, n = e.get("action"), e.get("need")
                c = e.get("count", e.get("sample_count"))
                if isinstance(c, list):
                    c = len(c)
                if a and n and c is not None:
                    d.setdefault(a, {})[n] = _count(r, c, f"{agent}/{a}/{n} (v2 status)")
            out[agent] = d
        return out
    return None


def _count(r: RunLogs, c, where) -> int:
    """A sample count: a non-negative integer (an integral float such as 3.0 is accepted), else LogError."""
    if isinstance(c, bool) or not isinstance(c, (int, float)) or c < 0 or (isinstance(c, float) and not c.is_integer()):
        raise LogError(f"{r.path}: sample count of {where} must be a non-negative integer, got {c!r}")
    return int(c)


def sample_counts_source(r: RunLogs) -> Optional[str]:
    if r.drive_status and any(isinstance(s, dict) and isinstance(s.get("samples"), dict)
                              for s in r.drive_status.values()):
        return r.drive_status_source + ' [agent]["samples"]'
    return r.v2_source


def prediction_pairs(r: RunLogs) -> Optional[List[dict]]:
    """(predicted, realised) need reduction per v2 sample, or None when no v2 status snapshot was logged.

    A v2 sample is one (attempt, need): "expected" is the level change v2 expected for that action and need when the
    sample was taken, "change" the level change observed over the attempt's outcome window. Levels are deficits, so
    a reduction is minus the change: predicted = -expected, realised = -change."""
    if r.v2_snapshots is None:
        return None
    out = []
    for agent, snap in sorted(r.v2_snapshots.items()):
        for s in snap.get("samples") or []:
            e, c = s.get("expected"), s.get("change")
            if isinstance(e, bool) or isinstance(c, bool) or not isinstance(e, (int, float)) \
                    or not isinstance(c, (int, float)):
                continue      # a sample without both numbers is not a pair (never defaulted)
            out.append({"agent": agent, "kind": s.get("action"), "need": s.get("need"), "attempt": s.get("attempt"),
                        "predicted": -float(e), "realised": -float(c)})
    return out
