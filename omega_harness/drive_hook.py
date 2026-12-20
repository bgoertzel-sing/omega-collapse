"""The S2 move hook shared by D2 and arm R, and arm R's drive (order t-2026-12-16-omega-collapse-arm-r-eval).

Arm R must match D2 except for how the move kind is chosen (ACCELERATED-GC.md s4). So R is not a second controller: it
is D2's adapter (omega_harness/drive.py, accepted at 3d7eb20) with ONE method replaced.

- RandomKindDrive(drive.Drive) overrides only review(): it records the buffered need levels and asks D2's core for its
  review exactly as Drive.review does (same signals, same core, same stream), takes the core's admissible set (the
  deontic filter of omega_d2.metta: dead-end veto, no objection against the agent's own proposal), and draws the kind
  with choose_kind_uniform(admissible, rng). The core's own disposition and proposal are logged, never used. Every
  other step is Drive's code, inherited unchanged: observe() (the sensors' levels), the outcome window of s2.3,
  decide() (dead kinds from the agenda, then TargetChooser: per-agent state, STI-proportional weights, refractory
  cooldown, least-recently-used target when all are cooling), attempt() (the core's learning and the cooldown record).
  R has no exploration (a uniform draw needs none) and never holds unless no kind is admissible ("blocked"); a hold
  would need the core's need evaluation, which R must not see.
- DriveHook is the move hook (docs/INTERFACES.md s3) for both arms; the arm only selects the drive class
  (ARM_DRIVES). Per utterance: the agenda extractor, then the sensors (if given) for every agent, then Drive.observe.
  Per main turn: Drive.decide, the move from the targets, Drive.attempt. Both arms therefore run the same extractor,
  the same sensors, the same core, the same target chooser and the same failure accounting.

Sensors: no sensor module exists on main at c48162f (drive.py takes levels in observe()). DriveHook takes the sensor
function as a parameter, sensors(agent, utterance, agenda) -> {need: level in [0, 1]}, and calls it identically for
both arms; whoever wires D2's sensors passes the same function to R through the same arm config.

Push sensors (order t-2026-12-17-omega-collapse-sensor-wiring): `sensors` may instead be an object with D2's NeedSensors
push interface (observe_turn, .levels; omega_collapse/memgoal/sensors.py), which is what dthin.LazyD2 / LazyR build by
default (omega_collapse.memgoal.drive_controller.make_sensors: NeedSensors with the calibrated params of the thresholds
file). Then the hook does exactly what D2's controller (drive_controller.DriveD2) does: once per utterance it embeds the
turn, its new agenda atoms and the open agenda items (sensor_inputs) and calls observe_turn once, logging the same
"observe" and "sensor" records (observe_records); at each main turn it reads .levels[agent] (levels_for) and passes
them to Drive.observe before Drive.decide. For R that is sensing only: RandomKindDrive's kind choice is still
choose_kind_uniform(admissible, rng) and sees no level.

Sensor log (order t-2026-12-17-omega-collapse-health-logging; read by tools/health/reader.py): every successful
sensor call adds one controller-log record, built by sensor_record() and shared with D2's controller
(omega_collapse/memgoal/drive_controller.DriveD2) and the arm-B replay (tools/health/replay_b.py):
    {"event": "sensor", "round", "turn", "agent", "levels": {need: level}, "fired": {need: bool},
     "off_topic": bool (only when the sensors give the Coherence call), "thresholds_sha256", ...}
"fired" is level >= threshold from the committed thresholds file (SensorThresholds, default
results/sensor_calib/thresholds.json), named by its sha256 in every record and in the run flags
("sensor_thresholds"). A sensor function may return "off_topic" (and "sat") next to the need levels; they are logged
and never passed to the drive. off_topic_call() is the rule used when the sensors give per-turn satisfactions but no
explicit call. Logging reads the levels after the drive has accepted them and changes no decision.

Failure accounting (S2 engine-failure rule, count_controller_turns): one controller turn per main-turn decision. A turn
is failed when the decision raised, or when any extractor or sensor call failed since the previous decision (the
decision then ran on an incomplete agenda or stale levels). Failures after the last decision count as one more failed
turn. omega_harness.s2_eval applies the same function to controller_log.jsonl.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import statistics
import numpy as np

from omega_collapse.memgoal.moves import make
from . import drive as D

TOPIC_GATE_EMBEDDER = "bge-small-en-v1.5"   # dev-round-4 row 6: the embedder the topic cut was chosen on

THRESHOLDS_PATH = os.path.join(D._ROOT, "results", "sensor_calib", "thresholds.json")
SENSOR_EXTRA_KEYS = ("off_topic", "sat")     # keys a sensor function may return besides the need levels


class SensorThresholds:
    """The committed sensor thresholds file (whatever is committed: definitions may change, the file is read as is).
    fired(levels) -> {need: level >= threshold}; ref() names the file by path and sha256 for the run metadata."""

    def __init__(self, path=THRESHOLDS_PATH):
        self.path = os.path.abspath(path)
        with open(self.path, "rb") as fh:
            raw = fh.read()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        cfg = json.loads(raw)
        self.fire_if = cfg.get("fire_if", "level >= threshold")
        if self.fire_if != "level >= threshold":
            raise ValueError(f"{path}: unsupported fire rule {self.fire_if!r}")
        thr = cfg.get("threshold") or {}
        missing = [n for n in D.NEEDS if n not in thr]
        if missing:
            raise ValueError(f"{path}: no threshold for {missing}")
        self.threshold = {n: float(thr[n]) for n in D.NEEDS}
        self.params = cfg.get("params")
        self.config = cfg                          # the whole file (e.g. an "embedder" entry naming the calibration model)

    def fired(self, levels: dict) -> dict:
        return {n: bool(float(levels[n]) >= self.threshold[n]) for n in D.NEEDS if n in levels}

    def ref(self) -> dict:
        rel = os.path.relpath(self.path, D._ROOT)
        return {"path": rel if not rel.startswith("..") else self.path, "sha256": self.sha256,
                "fire_if": self.fire_if, "threshold": dict(self.threshold)}


def as_thresholds(t):
    """None -> the committed file; a path -> that file; a SensorThresholds -> as is."""
    if t is None:
        return SensorThresholds()
    return t if isinstance(t, SensorThresholds) else SensorThresholds(t)


def off_topic_call(obs: dict):
    """The Coherence sensor's off-topic call for one NeedSensors.observe_turn result: the sensors' own "off_topic" when
    they give one; else True iff the turn's Coherence satisfaction is 0, i.e. its raw coherence (topic, agenda, echo)
    is at or below the sensors' calibrated low end coh_lo (the 5th percentile of the baseline A/B turns in the
    committed thresholds file). None when the result has neither."""
    if obs.get("off_topic") is not None:
        return bool(obs["off_topic"])
    sat = obs.get("sat")
    if sat is None:
        return None
    return bool(float(sat[D.NEEDS.index("coherence")]) <= 0.0)


def sensor_record(rnd, turn, agent, levels, thresholds, off_topic=None, **extra) -> dict:
    """One "sensor" record (module docstring). levels: {need: level} or a sequence in NEEDS order."""
    if not isinstance(levels, dict):
        levels = {n: x for n, x in zip(D.NEEDS, list(levels))}
    lv = {n: float(levels[n]) for n in D.NEEDS if n in levels}
    rec = {"event": "sensor", "round": rnd, "turn": turn, "agent": agent, "levels": lv,
           "fired": thresholds.fired(lv), "thresholds_sha256": thresholds.sha256}
    if off_topic is not None:
        rec["off_topic"] = bool(off_topic)
    for k, v in extra.items():
        if v is not None:
            rec[k] = [float(x) for x in v] if hasattr(v, "__len__") and not isinstance(v, (str, dict)) else v
    return rec

def turn_open_texts(text) -> list:
    """The open atoms one turn raises: its own question and objection sentences (tools/sensor_replay/units), exactly
    the input the B replay (tools/health/replay_b.py) and the sensor calibration gave the sensors (dev-round-3 Do 1)."""
    from tools.sensor_replay import units as U
    return U.questions(text or "") + U.objections(text or "")


def sensor_inputs(emb, ex, agenda, text=None):
    """The vectors D2's push sensors get for one turn besides the turn's own embedding: (atom_vecs, open_vecs).
    atom_vecs: this turn's new agenda atoms (non-Link, with text; None -> the sensors treat the whole turn as one atom);
    open_vecs: the open atoms THIS turn raises (turn_open_texts: its own questions and objections, as in the B replay
    the thresholds come from). dev-round-3 Do 1: no longer the whole open agenda after the turn, which re-fed every
    still-open agenda item each turn and pegged Closure (round-2 row 2). The same open_vecs feed Coherence's agenda
    term (NeedSensors.open_atoms), so it gets the same change. `agenda` is kept for the callers' signature."""
    new = [a.text for a in (ex.new if ex is not None else []) if a.kind != "Link" and a.text]
    opn = turn_open_texts(text)
    atom_vecs = list(emb.embed(new)) if new else None
    open_vecs = list(emb.embed(opn)) if opn else []
    return atom_vecs, open_vecs


def observe_records(utt, obs, n_open, thresholds) -> list:
    """The two log records of one NeedSensors.observe_turn call: "observe" (as D2 always logged it) and "sensor"
    (sensor_record: the speaker's level_before, fired flags, off-topic call, sat, level_after)."""
    return [{"event": "observe", "round": utt["round"], "turn": utt["turn"], "speaker": utt["speaker"],
             "n_new_atoms": int(obs["n_new_atoms"]), "n_open": int(n_open),
             "level_before": [float(x) for x in obs["level_before"]],
             "level_after": [float(x) for x in obs["level_after"]]},
            sensor_record(utt["round"], utt["turn"], utt["speaker"], obs["level_before"], thresholds,
                          off_topic=off_topic_call(obs), sat=obs.get("sat"), level_after=obs.get("level_after"))]


def levels_for(sensors, agent) -> dict:
    """{need: level} from push sensors' .levels[agent] (0.5 each before the sensors know the agent)."""
    lv = sensors.levels.get(agent)
    if lv is None:
        return {n: 0.5 for n in D.NEEDS}
    lv = [float(x) for x in lv]
    if len(lv) != len(D.NEEDS):
        raise ValueError(f"sensor levels for {agent} must have shape ({len(D.NEEDS)},), got ({len(lv)},)")
    return dict(zip(D.NEEDS, lv))


def is_push_sensors(sensors) -> bool:
    return sensors is not None and hasattr(sensors, "observe_turn")


# D2's adapter settings, used by both arms (drive.Drive.from_config keys). R ignores explore_rate.
D2_DRIVE_DEFAULTS = {"core": "v2_native", "explore_rate": 0.1, "cooldown": 3}
FAIL_EVENTS = ("extract_failed", "sensor_failed")


def choose_kind_uniform(admissible, rng):
    """Arm R's whole decision: a uniform draw over the admissible kinds (gc-action ids, in drive.KINDS order). It is
    given nothing else: no needs, no sensor levels, no learned expectations, no agenda, no history (Useless-if 2)."""
    kinds = [k for k in D.KINDS if k in set(admissible)]
    return rng.choice(kinds) if kinds else None


class RandomKindDrive(D.Drive):
    """drive.Drive with the kind choice replaced by choose_kind_uniform (see module docstring)."""

    def __init__(self, agent, core, *, explore_rate=0.0, seed=0, cooldown=3):
        super().__init__(agent, core, explore_rate=0.0, seed=seed, cooldown=cooldown)
        self._kind_rng = random.Random(f"{seed}:{agent}:R-kind")
        self.counts["uniform"] = 0

    def review(self, dead_ends=(), objection_target_own=False):
        self._record_current()
        rid = f"{self.agent}-r{self._tick + 1}"
        r = self.core.review(self.agent, rid, self._now(), D.signals_for(dead_ends, objection_target_own))
        disp = r["disposition"]
        if disp not in D.DISPOSITIONS:
            raise RuntimeError(f"unknown disposition {disp!r}")
        self.counts[disp] += 1                                   # the core's disposition: logged only
        adm = list(r.get("admissible") or [])
        d = D.Decision("blocked", None, None, None, r.get("proposal"), list(r.get("contested") or []), adm,
                       list(r.get("forbidden") or []), r.get("fingerprint"))
        d.core_disposition = disp
        kind = choose_kind_uniform(tuple(adm), self._kind_rng)
        if kind is not None:
            d.disposition, d.kind, d.chosen_by, d.move = "uniform", kind, "uniform", D.KIND_NAMES[kind]
            self.counts["uniform"] += 1
        self._last_decision = d
        return d


ARM_DRIVES = {"D2": D.Drive, "R": RandomKindDrive}


def count_controller_turns(events) -> dict:
    """{"turns", "failed", "holds", "upstream_failures"} from controller-log events (rule in the module docstring)."""
    turns = failed = holds = upstream = 0
    pending = False
    for e in events:
        ev = e.get("event")
        if ev in FAIL_EVENTS:
            pending = True
            upstream += 1
        elif ev == "move":
            turns += 1
            failed += bool(e.get("failed")) or pending
            holds += bool(e.get("hold"))
            pending = False
    if pending:
        turns += 1
        failed += 1
    return {"turns": turns, "failed": failed, "holds": holds, "upstream_failures": upstream}


class DriveHook:
    """MoveHook for arm D2 or arm R (module docstring). agents: names; extractor: AgendaExtractor (its .agenda is the
    agenda); memory: provider with items(agent) -> [(text, utility)] (FarRecall); drive_config: drive.Drive.from_config
    keys (core, explore_rate, cooldown; the seed is the seed argument); core: optional shared core object (one runner
    for all agents' streams) instead of one per agent; sensors: sensors(agent, utt, agenda) -> {need: level} (plus
    optional "off_topic" and "sat", logged only), or push sensors (NeedSensors interface, module docstring), or None;
    thresholds: the sensor thresholds file for the "fired" flags (path or SensorThresholds; None = the committed
    results/sensor_calib/thresholds.json); embedder: the vector source of push sensors (default: the extractor's)."""

    def __init__(self, agents, extractor, memory=None, *, arm="D2", seed=0, drive_config=None, sensors=None,
                 core=None, thresholds=None, embedder=None):
        if arm not in ARM_DRIVES:
            raise ValueError(f"arm must be one of {sorted(ARM_DRIVES)}, got {arm!r}")
        self.agents, self.x, self.memory, self.arm, self.seed = list(agents), extractor, memory, arm, seed
        self.sensors = sensors
        self.thresholds = as_thresholds(thresholds) if sensors is not None else None
        self.push = is_push_sensors(sensors)
        self.emb = embedder if embedder is not None else getattr(extractor, "embedder", None)
        if self.push and self.emb is None:
            raise ValueError("push sensors need an embedder (embedder= or the extractor's)")
        self.observed = 0
        self.drive_config = {**D2_DRIVE_DEFAULTS, **(drive_config or {}), "seed": seed}
        cls = ARM_DRIVES[arm]
        self.drives = {a: cls.from_config(a, self.drive_config, core=core) for a in self.agents}
        # dev-round-4 row 6: gate predict / revive_stale targets on cos(target, run topic) (drive.TargetChooser).
        # Only with push sensors that carry the topic (NeedSensors .s.topic) and the bge-small embedder: the cut is a
        # bge cosine (chosen on bge vectors), so other embedders (HashEmbedder in mock runs) get no gate.
        topic = getattr(getattr(sensors, "s", None), "topic", None) if self.push else None
        self.topic_gate = (topic is not None and self.emb is not None
                           and getattr(self.emb, "name", None) == TOPIC_GATE_EMBEDDER)
        if self.topic_gate:
            tv = np.asarray(topic, dtype=np.float32)
            tv = tv / (np.linalg.norm(tv) or 1.0)
            emb = self.emb

            def topic_sim(text, _tv=tv, _emb=emb):
                v = np.asarray(_emb.embed([text])[0], dtype=np.float32)
                return float(v @ _tv / (np.linalg.norm(v) or 1.0))
            for d in self.drives.values():
                d.targets.topic_sim = topic_sim
        self._recall_rng = random.Random(f"{seed}:far_recall")
        self.cur_round = 0
        self.log = []

    def _advance(self, rnd):
        while self.cur_round < rnd:
            if self.cur_round >= 1:
                self.x.agenda.tick(self.cur_round)
            self.cur_round += 1

    def after_utterance(self, utt):
        self._advance(utt["round"])
        ex = None
        try:
            ex = self.x.extract(utt)
        except Exception as e:
            self.log.append({"event": "extract_failed", "round": utt["round"], "turn": utt.get("turn"),
                             "error": f"{type(e).__name__}: {e}"})
        if self.sensors is None:
            return
        if self.push:
            self._observe_push(utt, ex)
            return
        for a in self.agents:
            try:
                out = dict(self.sensors(a, utt, self.x.agenda))
                extra = {k: out.pop(k) for k in SENSOR_EXTRA_KEYS if k in out}
                self.drives[a].observe(out)
                self.log.append(sensor_record(utt["round"], utt.get("turn"), a, out, self.thresholds,
                                              off_topic=extra.get("off_topic"), sat=extra.get("sat")))
            except Exception as e:
                self.log.append({"event": "sensor_failed", "round": utt["round"], "turn": utt.get("turn"),
                                 "agent": a, "error": f"{type(e).__name__}: {e}"})

    def _observe_push(self, utt, ex):
        """Push sensors: one observe_turn per utterance, as DriveD2._observe (same inputs, same records)."""
        try:
            vec = self.emb.embed([utt["text"]])[0]
            atom_vecs, open_vecs = sensor_inputs(self.emb, ex, self.x.agenda, utt["text"])
            o = self.sensors.observe_turn(utt["speaker"], vec, open_vecs=open_vecs, atom_vecs=atom_vecs)
            self.observed += 1
            self.log.extend(observe_records(utt, o, len(open_vecs), self.thresholds))
        except Exception as e:
            self.log.append({"event": "sensor_failed", "round": utt["round"], "turn": utt.get("turn"),
                             "agent": utt.get("speaker"), "error": f"{type(e).__name__}: {e}"})

    def levels(self, agent):
        """Push sensors: the agent's current levels (its next turn's level_before); else None."""
        return levels_for(self.sensors, agent) if self.push else None

    def sensors_ref(self) -> dict:
        """Run metadata on the sensors: their class, interface, observations, and the params they were built with."""
        if self.sensors is None:
            return None
        return {"sensors": getattr(self.sensors, "name", None) or getattr(self.sensors, "__name__", None)
                or type(self.sensors).__name__, "interface": "push" if self.push else "function",
                "observations": self.observed if self.push else None,
                "params": getattr(self.sensors, "params_ref", None)}

    def _memory_items(self, agent):
        if self.memory is None or not hasattr(self.memory, "items"):
            return []
        return list(self.memory.items(agent))

    def _recall_text(self, items):
        med = statistics.median(u for _, u in items)
        return self._recall_rng.choice([t for t, u in items if u >= med])

    def choose_move(self, agent, rnd):
        self._advance(rnd)
        rec = {"event": "move", "round": rnd, "agent": agent, "arm": self.arm, "failed": False}
        mv = None
        try:
            mem = self._memory_items(agent)
            drv = self.drives[agent]
            # dev-round-6 row 6: far_recall texts pass the same topic gate (cut drive.TOPIC_CUT) as agenda targets; with
            # no on-topic memory item recall is unavailable, so far_recall is dead-ended like any gated kind.
            mem = [(t, u) for t, u in mem if drv.targets.on_topic_text(t)]
            if self.push:                              # as DriveD2.choose_move: current levels, then decide
                lv = self.levels(agent)
                rec["levels"] = lv
                drv.observe(lv)
            d = drv.decide(self.x.agenda, rnd, recall_available=bool(mem))
            rec.update(disposition=d.disposition, core_disposition=getattr(d, "core_disposition", d.disposition),
                       core_proposal=d.proposed, chosen_by=d.chosen_by, kind=d.kind, admissible=sorted(d.admissible),
                       forbidden=sorted(d.forbidden), targets=list(d.targets))
            if d.kind is not None:
                if d.kind == "far_recall":
                    texts = [self._recall_text(mem)]
                else:
                    texts = [self.x.agenda.atoms[t].text for t in d.targets]
                mv = make(d.move, list(d.targets), texts)
                mv.scores = {"arm": self.arm, "chosen_by": d.chosen_by, "disposition": d.disposition}
                drv.attempt(d.kind, d.chosen_by, d.targets, rnd)
            rec["move"] = mv.to_dict() if mv else None
            rec["hold"] = mv is None
        except Exception as e:
            mv = None
            rec.update(failed=True, error=f"{type(e).__name__}: {e}", move=None, hold=False)
        self.log.append(rec)
        return mv

    def check(self, agent, draft):
        return None                                   # thin D2 has no redo check, so neither has R

    def controller_turns(self):
        return count_controller_turns(self.log)

    def status(self):
        return {a: d.status() for a, d in self.drives.items()}

    def thresholds_ref(self):
        """The thresholds file the run's "fired" flags come from (run metadata), or None without sensors."""
        return self.thresholds.ref() if self.thresholds is not None else None

    def close(self):
        seen = set()
        for d in self.drives.values():
            if id(d.core) not in seen:
                seen.add(id(d.core))
                d.close()
