"""D2 (drive-led arm) MoveHook: GoalChainer v2 picks the move kind, Python supplies sensors and targets.

Implements the MoveHook of docs/INTERFACES.md s3 (after_utterance / choose_move / check) on top of
omega_harness.drive.Drive (plan 2026-12-16-omega-path-ACCELERATED-GC.md section 2):

  after_utterance(utt)   extract agenda atoms (AgendaExtractor) and score the turn (Scorer)
  choose_move(a, rnd)    1. sensors -> four need levels (deficits in [0, 1]) for agent a
                         2. Drive.decide: v2 review with the agenda's dead-ended kinds; propose -> v2's
                            kind, escalate -> seeded tie pick, explore at the pre-registered rate;
                            hold / blocked -> no move (the harness gives the default user turn)
                         3. TargetChooser picks the target(s) by agenda STI with a refractory cooldown
                         4. Drive.attempt records the move in a's v2 stream (outcomes observed since a's
                            previous move are attributed to that move just before, section 2.3)
  check(a, draft)        always None: D2 has no redo (ThinD's redo is a D-thin feature)

SENSORS (push interface, order answer 2 of 2026-12-16): the controller talks to need sensors through the
NeedSensors interface of omega_collapse/memgoal/sensors.py as of sensor-replay head c7686e4:
    NeedSensors(topic_vec, params); .levels[speaker] -> np.array(4) in NEEDS order
    observe_turn(speaker, vec, open_vecs=(), atom_vecs=None) -> {"speaker", "sat", "level_before",
                                                                 "level_after", "n_new_atoms"}
after_utterance embeds the turn, its new agenda atoms and the open agenda items and calls observe_turn
once per turn, in order. choose_move reads .levels[agent]: the state that will be that turn's level_before.
Which sensors: the `sensors` argument (an object with observe_turn, or a factory topic_vec -> object);
default NeedSensors from .sensors when that module exists (after sensor-replay merges), else StubSensors
below (simple deficits from the Scorer and the agenda, same push interface). Built and tested against
the c7686e4 interface with a test-only stand-in, not against the real sensors.py.

SENSOR LOG (order t-2026-12-17-omega-collapse-health-logging): after every observe_turn the log gets one
"sensor" record (omega_harness.drive_hook.sensor_record, the format tools/health/reader.py reads): the
speaker, its level_before (the level that drives its move, as in the calibration replay), "fired" from the
committed thresholds file (named by sha256 in the record and in run_flags "sensor_thresholds"), the Coherence
sensor's off-topic call (drive_hook.off_topic_call), and sat / level_after. The "observe" event is unchanged.
Logging only reads the sensors' output; no decision depends on it.

mock_run() is the 3-agent mock-LLM driver used for the 200-round determinism check:
    python -m omega_collapse.memgoal.drive_controller --rounds 200 --out runs/d2-mock --core v2_native
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import time
from pathlib import Path

import numpy as np

from omega_harness import drive as DR
from omega_harness import drive_hook as DH

from . import moves as M
from .scores import Scorer


def latency_stats(xs) -> dict:
    """n, mean, median, p95, max of a list of seconds (None when empty)."""
    if not xs:
        return {"n": 0, "mean": None, "median": None, "p95": None, "max": None}
    a = np.asarray(xs, dtype=float)
    return {"n": int(a.size), "mean": float(a.mean()), "median": float(np.median(a)),
            "p95": float(np.percentile(a, 95)), "max": float(a.max())}


NEEDS = ("novelty", "coherence", "uptake", "closure")   # order of the sensors' level vectors


def make_sensors(sensors, topic_vec):
    """Resolve the `sensors` argument: None -> NeedSensors(topic_vec) from .sensors if present, else a
    StubSensors needs a scorer and is built by DriveD2; an object with observe_turn -> as is; a callable ->
    sensors(topic_vec)."""
    if sensors is None:
        try:
            from .sensors import NeedSensors  # noqa: PLC0415 - lands with sensor-replay
        except ImportError:
            return None
        return NeedSensors(topic_vec)
    if hasattr(sensors, "observe_turn"):
        return sensors
    if callable(sensors):
        return sensors(topic_vec)
    raise TypeError(f"sensors must have observe_turn or be a factory, got {type(sensors).__name__}")


class StubSensors:
    """Fallback when sensors.py is absent; NeedSensors push interface (observe_turn, .levels). Need levels are deficits in [0, 1] (1 = need fully unmet).

    novelty    1 - mean(new) over the agent's last `history` turns (new in [0, 2], clipped)
    coherence  share of the agent's last `history` turns that are not related
    uptake     share of the other agents' turns since the agent's last turn that do NOT link to it
               (its T-id or an atom it created)
    closure    share of agenda proposals still open (not objected, predicted or dead)
    With no evidence a level is 0.5. observe_turn ignores the vectors: it recomputes every agent's levels
    from the Scorer (which has already scored the turn) and the agenda."""

    name = "stub"

    def __init__(self, scorer: Scorer, agenda_fn, agents, history: int = 5):
        self.scorer, self.agenda_fn, self.history, self.agents = scorer, agenda_fn, history, list(agents)
        self.levels = {a: self._compute(a) for a in self.agents}

    def observe_turn(self, speaker, vec, open_vecs=(), atom_vecs=None) -> dict:
        before = self.levels.get(speaker, np.full(4, 0.5)).copy()
        for a in set(self.agents) | {speaker}:
            self.levels[a] = self._compute(a)
        return {"speaker": speaker, "sat": 1.0 - self.levels[speaker], "level_before": before,
                "level_after": self.levels[speaker].copy(),
                "n_new_atoms": 1 if atom_vecs is None else len(atom_vecs)}

    def _compute(self, agent) -> np.ndarray:
        sc = self.scorer.scores
        own = [s for s in sc if s.speaker == agent][-self.history:]
        nov = float(np.clip(1 - np.mean([s.new for s in own]), 0, 1)) if own else 0.5
        coh = float(np.mean([1 - s.related for s in own])) if own else 0.5
        up = 0.5
        if own:
            last = own[-1]
            refs = {f"T{last.turn}", *last.created}
            later = [s for s in sc if s.turn > last.turn and s.speaker != agent]
            if later:
                up = 1.0 - sum(bool(refs & set(s.linked_to)) for s in later) / len(later)
        ag = self.agenda_fn()
        props = ag.of("Proposal")
        clo = 0.5
        if props:
            done = {a.target for a in ag.of("Objection")} | {a.target for a in ag.of("Prediction")} | ag.dead_targets()
            clo = sum(p.id not in done for p in props) / len(props)
        return np.array([nov, coh, float(up), float(clo)], dtype=float)


class DriveD2:
    """MoveHook for arm D2. One Drive (one v2 stream) per agent; all share one core instance."""

    def __init__(self, agents, embedder, extractor, *, core_config=None, core=None, scorer: Scorer | None = None,
                 memory=None, sensors=None, topic=None, explore_rate=0.1, seed=0, cooldown=3, thresholds=None):
        self.agents, self.emb, self.x = list(agents), embedder, extractor
        self.thresholds = DH.as_thresholds(thresholds)   # the committed sensor thresholds file ("fired" flags)
        self.scorer = scorer or Scorer(embedder)
        self.memory = memory
        self.topic = topic
        self.topic_vec = embedder.embed([topic])[0] if topic else None
        self.sensors = (make_sensors(sensors, self.topic_vec)
                        or StubSensors(self.scorer, lambda: self.x.agenda, self.agents))
        self.observed = 0
        self.core = core or DR.make_core(dict(core_config or {"core": "v2_native"}))
        self.drives = {a: DR.Drive(a, self.core, explore_rate=explore_rate, seed=seed, cooldown=cooldown)
                       for a in self.agents}
        self.cur_round = 0
        self.snapshot = copy.deepcopy(self.x.agenda)
        self.pending_move = {}
        self.log = []
        self.decide_s = []
        self.failed_turns = 0

    # ── bookkeeping (same round advance as ThinD: tick STI, finalise stim) ──
    def _advance(self, rnd):
        while self.cur_round < rnd:
            done = self.cur_round
            if done >= 1:
                self.x.agenda.tick(done)
                self.scorer.update_stim(done)
                self.log.append({"event": "round_end", "round": done})
            self.cur_round += 1
            self.snapshot = copy.deepcopy(self.x.agenda)

    def after_utterance(self, utt):
        self._advance(utt["round"])
        ex = self.x.extract(utt)
        mem = self.memory.items(utt["speaker"]) if self.memory is not None else ()
        mv = self.pending_move.pop(utt["speaker"], None)
        ts = self.scorer.score(utt, ex, mem, mv)
        self._observe(utt, ex)
        return ts

    def _observe(self, utt, ex):
        """Vector source, then NeedSensors.observe_turn (once per turn, in order). atom_vecs: this turn's new
        agenda atoms (None -> the sensors treat the whole turn as one atom); open_vecs: open proposals and
        open questions on the agenda after this turn."""
        vec = self.scorer.vecs[-1]                     # the turn's embedding, already computed by score()
        new = [a.text for a in (ex.new if ex is not None else []) if a.kind != "Link" and a.text]
        ag = self.x.agenda
        dead = ag.dead_targets()
        opn = [a.text for a in ag.of("Proposal") + ag.of("OpenQuestion")    # of(kind, status): one kind per call
               if a.status == "open" and a.id not in dead and a.text]
        atom_vecs = list(self.emb.embed(new)) if new else None
        open_vecs = list(self.emb.embed(opn)) if opn else []
        o = self.sensors.observe_turn(utt["speaker"], vec, open_vecs=open_vecs, atom_vecs=atom_vecs)
        self.observed += 1
        self.log.append({"event": "observe", "round": utt["round"], "turn": utt["turn"],
                         "speaker": utt["speaker"], "n_new_atoms": int(o["n_new_atoms"]), "n_open": len(open_vecs),
                         "level_before": [float(x) for x in o["level_before"]],
                         "level_after": [float(x) for x in o["level_after"]]})
        self.log.append(DH.sensor_record(utt["round"], utt["turn"], utt["speaker"], o["level_before"], self.thresholds,
                                         off_topic=DH.off_topic_call(o), sat=o.get("sat"),
                                         level_after=o.get("level_after")))

    def levels(self, agent) -> dict:
        """The agent's current need levels (its next turn's level_before) as {need: float}."""
        lv = self.sensors.levels.get(agent)
        if lv is None:                                 # not yet observed and not initialised by the sensors
            return {n: 0.5 for n in NEEDS}
        lv = np.asarray(lv, dtype=float)
        if lv.shape != (4,):
            raise ValueError(f"sensor levels for {agent} must have shape (4,), got {lv.shape}")
        return {n: float(x) for n, x in zip(NEEDS, lv)}

    def _recall_text(self, agent, agenda):
        if self.memory is None:
            return None
        items = self.memory.items(agent)
        props = [p for p in agenda.of("Proposal") if p.id not in agenda.dead_targets()]
        if not items or not props:
            return None
        med = float(np.median([u for _, u in items]))
        good = [(t, u) for t, u in items if u >= med]
        cen = self.emb.embed([p.text for p in props]).mean(0)
        cos = self.emb.embed([t for t, _ in good]) @ cen
        return good[int(np.argmin(cos))][0]

    def choose_move(self, agent, rnd):
        """One logged decision per turn. An engine failure (runner error, v2 refusal, bad review) gives a
        counted no-move turn (disposition "failed"): the harness uses the default user turn."""
        self._advance(rnd)
        ag = self.x.agenda
        d = self.drives[agent]
        recall = self._recall_text(agent, ag)
        t0 = time.perf_counter()
        mv, err, lv = None, None, None
        try:
            lv = self.levels(agent)
            d.observe(lv)
            dec = d.decide(ag, rnd, recall_available=recall is not None)
            if dec.kind is not None:
                texts = [ag.atoms[t].text for t in dec.targets] if dec.targets else [recall]
                mv = M.make(dec.move, dec.targets, texts)
                mv.scores = {"levels": lv, "disposition": dec.disposition, "chosen_by": dec.chosen_by,
                             "proposed": dec.proposed, "contested": dec.contested}
                d.attempt(dec.kind, dec.chosen_by, dec.targets, rnd)
        except Exception as e:  # noqa: BLE001 - any engine failure becomes a counted no-move turn
            mv, err = None, f"{type(e).__name__}: {e}"[:500]
            d._pending = {}
            d._last_decision = None
            dec = DR.Decision("failed", None, None, None)
            self.failed_turns += 1
        if mv is not None:
            self.pending_move[agent] = mv
        self.decide_s.append(round(time.perf_counter() - t0, 4))
        row = {"event": "move", "core": self.core.name, "round": rnd, "agent": agent, "levels": lv,
               "disposition": dec.disposition, "kind": dec.kind, "chosen_by": dec.chosen_by,
               "proposed": dec.proposed, "contested": dec.contested, "forbidden": dec.forbidden,
               "targets": dec.targets, "move": mv.to_dict() if mv else None,
               "decide_s": self.decide_s[-1]}
        if err is not None:
            row["error"] = err
        self.log.append(row)
        return mv

    def check(self, agent, draft):
        return None

    def status(self) -> dict:
        return {a: d.status() for a, d in self.drives.items()}

    def run_flags(self) -> dict:
        st = self.status()
        moves = [x for x in self.log if x["event"] == "move"]
        n = len(moves) or 1
        by = lambda k, v: sum(x[k] == v for x in moves)  # noqa: E731
        return {"d2_core": self.core.name, "d2_sensors": getattr(self.sensors, "name", type(self.sensors).__name__),
                "d2_decisions": len(moves), "d2_sensor_observations": self.observed,
                "d2_share": {"v2": by("chosen_by", "v2") / n, "tie": by("chosen_by", "tie") / n,
                             "explore": by("chosen_by", "explore") / n, "hold": by("disposition", "hold") / n,
                             "blocked": by("disposition", "blocked") / n,
                             "failed": by("disposition", "failed") / n},
                "d2_dispositions": {"proposed": by("disposition", "propose") / n,
                                    "escalated": by("disposition", "escalate") / n,
                                    "held": by("disposition", "hold") / n,
                                    "blocked": by("disposition", "blocked") / n,
                                    "failed": by("disposition", "failed") / n,
                                    "explored": by("chosen_by", "explore") / n},
                "d2_v2_calls": getattr(self.core, "calls", None),
                "d2_v2_failures": getattr(self.core, "failures", None),
                "d2_failed_turns": by("disposition", "failed"),
                "d2_failure_share": by("disposition", "failed") / n,  # failed turns / turns
                "d2_v2_call_failure_share": (self.core.failures / self.core.calls
                                             if getattr(self.core, "calls", 0) else None),
                "d2_runner_peak_rss_mb": dict(getattr(self.core, "peak_rss", {}) or {}) or None,
                "d2_runners": dict(getattr(self.core, "runner_info", {}) or {}) or None,
                "d2_status": st,
                "sensor_thresholds": self.thresholds.ref(),
                "d2_decide_s": latency_stats(self.decide_s)}

    def close(self):
        self.core.close()


class LazyD2:
    """Arm D2 for the harness: one object serving s2 (memory_provider) and s3 (move_hook), like dthin.LazyD."""

    def __init__(self, run_dir, model, llm_factory=None, core_config=None, seed=0, explore_rate=0.1,
                 sensors=None, topic=None):
        """sensors: injection point for the need sensors (an object with the NeedSensors interface, or a
        factory topic_vec -> such an object); None -> NeedSensors from .sensors if present, else StubSensors.
        topic: the run topic; its embedding is the sensors' topic_vec."""
        self.sensors, self.topic = sensors, topic
        self.run_dir, self.model, self.llm_factory = Path(run_dir), model, llm_factory
        self.core_config = dict(core_config or {"core": "v2_native"})
        self.core_config.setdefault("store_dir", str(self.run_dir / "d2" / "v2"))
        self.core_config.setdefault("stderr_dir", str(self.run_dir / "d2"))
        self.seed, self.explore_rate = seed, explore_rate
        self.mem = self.hook = self.llm = None

    def _build(self):
        if self.mem is not None:
            return
        from omega_harness import shared
        from omega_harness.dthin import HiveChatLLM
        from .agenda import Agenda
        from .embed import BgeEmbedder
        from .extractor import AgendaExtractor
        from .wmtm_memory import WMTMMemory
        names = list(shared._STATE["names"])
        if len(names) < 2:
            raise RuntimeError(f"agent names unknown at first call: {names}")
        Path(self.core_config["store_dir"]).mkdir(parents=True, exist_ok=True)
        emb = BgeEmbedder()
        self.llm = self.llm_factory(self.model) if self.llm_factory else HiveChatLLM(self.model)
        self.mem = WMTMMemory(self.run_dir / "d2", names)
        self.hook = DriveD2(names, emb, AgendaExtractor(self.llm, Agenda(), embedder=emb), memory=self.mem,
                            core_config=self.core_config, seed=self.seed, explore_rate=self.explore_rate,
                            sensors=self.sensors, topic=self.topic)

    def observe(self, agent, utt):
        self._build(); self.mem.observe(agent, utt)

    def context_for(self, agent, prompt, hide_round=None):
        self._build(); return self.mem.context_for(agent, prompt, hide_round=hide_round)

    def run_flags(self):
        f = dict(self.mem.run_flags() or {}) if self.mem is not None and hasattr(self.mem, "run_flags") else {}
        if self.hook is not None:
            f.update(self.hook.run_flags())
        if self.llm is not None:
            f.update(extractor_model=self.model, extractor_calls=self.llm.calls, extractor_usage=self.llm.usage)
        return f

    def choose_move(self, agent, rnd):
        self._build(); return self.hook.choose_move(agent, rnd)

    def check(self, agent, draft):
        self._build(); return self.hook.check(agent, draft)

    def after_utterance(self, utt):
        self._build(); self.hook.after_utterance(utt)

    def close(self):
        if self.hook is not None:
            (self.run_dir / "d2").mkdir(parents=True, exist_ok=True)
            (self.run_dir / "d2" / "controller_log.jsonl").write_text(
                "".join(json.dumps(x, default=str) + "\n" for x in self.hook.log))
            self.hook.close()
        if self.mem is not None and hasattr(self.mem, "close"):
            self.mem.close()


# ---------------------------------------------------------------- mock end-to-end driver
def mock_run(rounds=10, out="runs/d2-mock", seed=0, agents=("ada", "bo", "cy"), core_config=None,
             explore_rate=0.1, sensors=None):
    """The smoke.py loop (same prompt template, mock agent LLM, mock extractor, HashEmbedder) with DriveD2."""
    from .agenda import Agenda
    from .embed import HashEmbedder
    from .extractor import AgendaExtractor, MockLLM
    from .smoke import DEFAULT_USER, SYSTEM_B, TOPIC, MockAgentLLM, build_prompt
    from .wmtm_memory import WMTMMemory
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cc = dict(core_config or {"core": "v2_native"})
    if cc["core"] == "v2_native":
        (out / "v2").mkdir(exist_ok=True)
        cc.setdefault("store_dir", str(out / "v2"))
        cc.setdefault("stderr_dir", str(out))
    emb = HashEmbedder()
    mem = WMTMMemory(out, agents, embedder=emb)
    hook = DriveD2(agents, emb, AgendaExtractor(MockLLM(), Agenda(), embedder=emb), memory=mem,
                   core_config=cc, seed=seed, explore_rate=explore_rate,
                   sensors=sensors, topic=TOPIC)
    llm, rng, transcript, turn = MockAgentLLM(), random.Random(seed), [], 0
    t_start = time.time()
    with (out / "progress.log").open("a") as pf:
        pf.write(f"core {hook.core.name}\n")
        for line in getattr(hook.core, "runner_log", []):
            pf.write(line + "\n")
    try:
        with (out / "transcript.jsonl").open("w") as tf:
            for rnd in range(1, rounds + 1):
                order = list(agents)
                rng.shuffle(order)
                for a in order:
                    system = SYSTEM_B.format(name=a, topic=TOPIC)
                    mv = hook.choose_move(a, rnd)
                    vis = mv.model_visible() if mv else {"task": DEFAULT_USER, "context_items": []}
                    mctx = mem.context_for(a, vis["task"] if mv else (transcript[-1]["text"] if transcript else TOPIC))
                    tail = transcript[-6:]
                    ctx = "\n".join(x for x in [mctx or ""] + vis["context_items"] if x)
                    text = llm.complete(build_prompt(system, ctx, tail, vis["task"]), a, turn)
                    utt = {"run_id": out.name, "arm": "D2", "round": rnd, "turn": turn, "speaker": a, "text": text,
                           "move": mv.to_dict() if mv else None, "redo_of": None}
                    transcript.append(utt)
                    tf.write(json.dumps(utt) + "\n")
                    tf.flush()
                    mem.observe_all(utt)
                    hook.after_utterance(utt)
                    turn += 1
                if rnd % 10 == 0:
                    with (out / "progress.log").open("a") as pf:
                        pf.write(f"round {rnd}/{rounds} turns {turn} elapsed {time.time() - t_start:.1f}s "
                                 f"rss {hook.core.rss_mb() if hasattr(hook.core, 'rss_mb') else None}\n")
        flags = {"arm": "D2", "rounds": rounds, "seed": seed, "agents": list(agents), "core": cc["core"],
                 "elapsed_s": round(time.time() - t_start, 1), **hook.run_flags()}
        if hasattr(hook.core, "timing"):
            flags["v2_call_s"] = {s: {**latency_stats(v), "last50_mean": float(np.mean(v[-50:]))}
                                  for s, v in hook.core.timing.items()}
        (out / "controller_log.jsonl").write_text("".join(json.dumps(x, default=str) + "\n" for x in hook.log))
        (out / "flags.json").write_text(json.dumps(flags, indent=1, default=str))
    finally:
        hook.close()
        mem.close()
    return {"transcript": transcript, "hook": hook, "flags": flags}


def decision_digest(log) -> str:
    """sha256 over the decision-relevant fields of a controller log (timings excluded)."""
    keep = ("round", "agent", "levels", "disposition", "kind", "chosen_by", "proposed", "contested", "targets")
    rows = [{k: x.get(k) for k in keep} for x in log if x.get("event") == "move"]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--core", default="v2_native", choices=sorted(DR.CORES))
    ap.add_argument("--explore-rate", type=float, default=0.1)
    a = ap.parse_args()
    r = mock_run(a.rounds, a.out, a.seed, core_config={"core": a.core}, explore_rate=a.explore_rate)
    kinds = [u["move"]["kind"] for u in r["transcript"] if u["move"]]
    print(json.dumps({"turns": len(r["transcript"]), "moves": {k: kinds.count(k) for k in sorted(set(kinds))},
                      "digest": decision_digest(r["hook"].log), "share": r["flags"]["d2_share"]}))
