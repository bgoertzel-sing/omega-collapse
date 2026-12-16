"""D2 need sensors (PROPOSAL s3.2; ACCELERATED-GC s2.3): Novelty, Coherence, Uptake, Closure.

Each sensor turns one agent's recent outcome into a satisfaction in [0, 1]. Each need is a DEFICIT level in [0, 1]
that drifts up by a declared rate every one of the agent's turns and falls on outcomes:

    L <- L + rate * (1 - L) - gain * sat * L        (stays in [0, 1]; equilibrium rate / (rate + gain * sat))

A need fires when its level is >= its calibrated threshold. Inputs are local bge vectors (unit rows, so
cos = dot) and agenda atoms only. This module never computes or imports an evaluation metric (no Vendi,
no interval distance). Novelty and Coherence are separate needs and are never added together.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

NEEDS = ("novelty", "coherence", "uptake", "closure")


@dataclass(frozen=True)
class SensorParams:
    unify_cos: float = 0.90       # an atom "unifies" with an earlier atom at cos >= this (Agenda default)
    region_cos: float = 0.85      # visited-regions map: a turn joins its nearest region at cos >= this
    novelty_window: int = 3       # the agent's recent turns counted for the novel-atom share
    echo_cos: float = 0.95        # Coherence: cos to a recent turn above this is echo
    answer_cos: float = 0.80      # Closure: a later turn by someone else at cos >= this answers an open atom
    age_scale: float = 6.0        # Closure: an open atom weighs min(1, age_in_turns / age_scale)
    max_age: int = 40             # Closure: an open atom unanswered this many turns leaves the agenda
    # fixed affine maps raw -> [0, 1] (calibrated once, pooled over all replay runs)
    nov_lo: float = 0.0
    nov_hi: float = 1.0
    coh_lo: float = 0.0
    coh_hi: float = 1.0
    upt_lo: float = 0.0
    upt_hi: float = 1.0
    clo_lo: float = 0.0           # Closure raw = aged open mass; satisfaction = 1 - map(raw)
    clo_hi: float = 3.0
    rate: tuple = (0.10, 0.10, 0.10, 0.10)   # drift per agent turn: novelty, coherence, uptake, closure
    gain: tuple = (0.30, 0.30, 0.30, 0.30)   # discharge per unit satisfaction


def _unit(x: float, lo: float, hi: float) -> float:
    return float(np.clip((x - lo) / (hi - lo), 0.0, 1.0)) if hi > lo else 0.0


def drift_step(level: float, sat: float, rate: float, gain: float) -> float:
    """One deficit update: rise by rate toward 1, fall by gain*sat toward 0."""
    return float(np.clip(level + rate * (1.0 - level) - gain * sat * level, 0.0, 1.0))


@dataclass
class OpenAtom:
    vec: np.ndarray
    speaker: str
    born: int          # global turn index


@dataclass
class DialogueState:
    """Shared run state the sensors read: topic root, all atoms so far, visited regions, open questions/objections."""
    topic: np.ndarray
    atoms: list = field(default_factory=list)       # (turn_idx, speaker, vec)
    regions: list = field(default_factory=list)     # region centre vectors
    open_atoms: list = field(default_factory=list)  # OpenAtom
    t: int = 0


def _maxcos(v: np.ndarray, mats: list) -> float:
    return float(np.max(np.stack(mats) @ v)) if mats else 0.0


class NeedSensors:
    """Per-run sensor bank. Call observe_turn() for every turn in order; it returns the speaker's
    raw readings and need levels (levels BEFORE this turn's update = the state that drove the move)."""

    def __init__(self, topic_vec: np.ndarray, params: SensorParams = SensorParams()):
        self.p = params
        self.s = DialogueState(topic=np.asarray(topic_vec, dtype=np.float32))
        self.levels: dict = {}        # speaker -> np.array(4)
        self.novel_hist: dict = {}    # speaker -> list[bool] of own turns adding an un-unified atom
        self.last_own: dict = {}      # speaker -> (turn_idx, vec) of their previous move
        self.turns: list = []         # (speaker, vec)

    # --- raw readings, each in [0, 1] after the fixed affine map ---
    def _novelty(self, speaker: str, v: np.ndarray) -> float:
        prior = [a[2] for a in self.s.atoms]
        novel = _maxcos(v, prior) < self.p.unify_cos
        hist = self.novel_hist.setdefault(speaker, [])
        hist.append(novel)
        share = float(np.mean(hist[-self.p.novelty_window:]))
        dist = 1.0 - _maxcos(v, self.s.regions) if self.s.regions else 1.0
        raw = 0.5 * share + 0.5 * dist   # two parts of the one Novelty need
        return _unit(raw, self.p.nov_lo, self.p.nov_hi)

    def _coherence(self, v: np.ndarray) -> float:
        topic = float(self.s.topic @ v)
        agenda = _maxcos(v, [o.vec for o in self.s.open_atoms]) if self.s.open_atoms else topic
        recent = [t[1] for t in self.turns[-3:]]
        echo = max(0.0, _maxcos(v, recent) - self.p.echo_cos) / (1.0 - self.p.echo_cos) if recent else 0.0
        raw = 0.5 * topic + 0.5 * agenda - 0.5 * echo
        return _unit(raw, self.p.coh_lo, self.p.coh_hi)

    def _uptake(self, speaker: str, idx: int) -> float:
        """Window = others' turns between this speaker's previous move and now (ACCELERATED-GC s2.3)."""
        prev = self.last_own.get(speaker)
        if prev is None:
            return 0.0
        pidx, pvec = prev
        others = [vec for (spk, vec) in self.turns[pidx + 1:idx] if spk != speaker]
        if not others:
            return 0.0
        build = np.stack(others) @ pvec
        raw = float(np.mean(build))
        return _unit(raw, self.p.upt_lo, self.p.upt_hi)

    def _closure(self, speaker: str, v: np.ndarray, idx: int) -> float:
        # this turn answers open atoms raised by others
        keep = []
        for o in self.s.open_atoms:
            if o.speaker != speaker and float(o.vec @ v) >= self.p.answer_cos:
                continue                      # answered by someone else
            if idx - o.born > self.p.max_age:
                continue                      # aged out of the agenda
            keep.append(o)
        self.s.open_atoms = keep
        mass = sum(min(1.0, (idx - o.born) / self.p.age_scale) for o in self.s.open_atoms)
        return 1.0 - _unit(mass, self.p.clo_lo, self.p.clo_hi)

    def observe_turn(self, speaker: str, vec: np.ndarray, open_vecs: list = ()) -> dict:
        idx = len(self.turns)
        v = np.asarray(vec, dtype=np.float32)
        lv = self.levels.setdefault(speaker, np.full(4, 0.5))
        before = lv.copy()
        sat = np.array([self._novelty(speaker, v), self._coherence(v),
                        self._uptake(speaker, idx), self._closure(speaker, v, idx)])
        for k in range(4):
            lv[k] = drift_step(lv[k], sat[k], self.p.rate[k], self.p.gain[k])
        # update shared state after reading
        self.s.atoms.append((idx, speaker, v))
        if not self.s.regions or _maxcos(v, self.s.regions) < self.p.region_cos:
            self.s.regions.append(v)
        for q in open_vecs:
            self.s.open_atoms.append(OpenAtom(np.asarray(q, dtype=np.float32), speaker, idx))
        self.turns.append((speaker, v))
        self.last_own[speaker] = (idx, v)
        return {"speaker": speaker, "sat": sat, "level_before": before, "level_after": lv.copy()}
