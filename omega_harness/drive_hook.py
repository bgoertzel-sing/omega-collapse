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

Failure accounting (S2 engine-failure rule, count_controller_turns): one controller turn per main-turn decision. A turn
is failed when the decision raised, or when any extractor or sensor call failed since the previous decision (the
decision then ran on an incomplete agenda or stale levels). Failures after the last decision count as one more failed
turn. omega_harness.s2_eval applies the same function to controller_log.jsonl.
"""
from __future__ import annotations

import random
import statistics

from omega_collapse.memgoal.moves import make
from . import drive as D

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
    for all agents' streams) instead of one per agent; sensors: sensors(agent, utt, agenda) -> {need: level} or None."""

    def __init__(self, agents, extractor, memory=None, *, arm="D2", seed=0, drive_config=None, sensors=None,
                 core=None):
        if arm not in ARM_DRIVES:
            raise ValueError(f"arm must be one of {sorted(ARM_DRIVES)}, got {arm!r}")
        self.agents, self.x, self.memory, self.arm, self.seed = list(agents), extractor, memory, arm, seed
        self.sensors = sensors
        self.drive_config = {**D2_DRIVE_DEFAULTS, **(drive_config or {}), "seed": seed}
        cls = ARM_DRIVES[arm]
        self.drives = {a: cls.from_config(a, self.drive_config, core=core) for a in self.agents}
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
        try:
            self.x.extract(utt)
        except Exception as e:
            self.log.append({"event": "extract_failed", "round": utt["round"], "turn": utt.get("turn"),
                             "error": f"{type(e).__name__}: {e}"})
        if self.sensors is None:
            return
        for a in self.agents:
            try:
                self.drives[a].observe(self.sensors(a, utt, self.x.agenda))
            except Exception as e:
                self.log.append({"event": "sensor_failed", "round": utt["round"], "turn": utt.get("turn"),
                                 "agent": a, "error": f"{type(e).__name__}: {e}"})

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

    def close(self):
        seen = set()
        for d in self.drives.values():
            if id(d.core) not in seen:
                seen.add(id(d.core))
                d.close()
