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
    novelty_atom: str = "share"    # atom term per turn: "any" = 1 if any atom is new (saturates, sensor-fix Do 2),
                                  # "share" = fraction of the turn's atoms that are new
    rel_window: int = 30          # sensor-fix Do 3: >0 makes Novelty/Coherence raw relative to the median of the
                                  # run's previous rel_window raw readings of that need (0 = off)
    clo_relative: bool = True    # dev-round-3 Do 2: Closure raw = aged open mass minus the median of the run's
                                  # previous rel_window masses (as Novelty/Coherence), so a run's base rate of opens
                                  # (live turns open 2-3x more than B) does not peg Closure (False = off; default True = thresholds 68bbfee20869)
    upt_relative: bool = True    # dev-round-3 Do 2: Uptake raw = mean build cosine minus the median of the run's
                                  # previous rel_window raws (as Novelty/Coherence), so a run's base paraphrase
                                  # level (live LLM-extracted atoms build ~.8-.9 vs B) does not peg Uptake (False = off)
    closure_cap: int = 6          # sensor-fix Do 4: >0 = one open atom weighs nothing after this many turns (0 = off)
    open_unify: float = 0.80      # sensor-fix Do 4b: >0 = a new open atom at cos >= this to an atom already open is
                                  # a restatement and is not added again (0 = off). The comparison is against every
                                  # atom still in open_atoms, including ones past closure_cap that no longer weigh
                                  # in Closure (they stay until max_age), so a question re-asked after closure_cap
                                  # turns is neither counted nor re-opened until the old atom ages out.
    echo_cos: float = 0.95        # Coherence: cos to a recent turn above this is echo
    answer_cos: float = 0.80      # Closure: a later turn by someone else at cos >= this answers an open atom
    age_scale: float = 6.0        # Closure: an open atom weighs min(1, age_in_turns / age_scale)
    max_age: int = 40             # Closure: an open atom unanswered this many turns leaves the agenda
    no_reopen: bool = True        # dev-round-2 Do 1: an open atom that left the agenda (max_age) is never re-opened by
                                  # a restatement at cos >= open_unify; live D2/R pass the whole open agenda each turn,
                                  # which re-opened every aged-out item with a fresh age (Closure pegged, round-1 r2)
    # fixed affine maps raw -> [0, 1]; defaults = the B-only calibration in results/sensor_calib/thresholds.json
    # (sensor-fix review 1: with rel_window on, N/C raw is centred on 0, so the maps must be the calibrated ones)
    nov_lo: float = -0.10092753981672394
    nov_hi: float = 0.05956455064943722
    coh_lo: float = -0.0652797669172287
    coh_hi: float = 0.06526078581809996
    upt_lo: float = -0.07867389867703134
    upt_hi: float = 0.07892111465334886
    clo_lo: float = -0.5           # Closure raw = aged open mass; satisfaction = 1 - map(raw)
    clo_hi: float = 1.0
    rate: tuple = (0.10, 0.10, 0.10, 0.10)   # drift per dialogue turn, applied to every agent: novelty, coherence, uptake, closure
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
    atom_pool: list = field(default_factory=list)   # every agenda-atom vector so far (Uptake: what is new)
    ever_open: list = field(default_factory=list)   # every open-atom vector ever opened (dev-round-2 Do 1, no_reopen)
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
        self.last_own: dict = {}      # speaker -> (turn_idx, new atom vecs) of their previous move
        self.turns: list = []         # (speaker, vec, atom vecs, new atom vecs)
        self.raw_hist: dict = {}      # need index -> raw readings so far (rel_window only)

    # --- raw readings, each in [0, 1] after the fixed affine map ---
    def _relative(self, k: int, raw: float) -> float:
        """Do 3: raw minus the median of the run's previous rel_window raw readings of need k (all speakers)."""
        if self.p.rel_window <= 0:
            return raw
        hist = self.raw_hist.setdefault(k, [])
        rel = raw - float(np.median(hist[-self.p.rel_window:])) if hist else 0.0
        hist.append(raw)
        return rel

    def _novelty(self, speaker: str, v: np.ndarray, new_atoms: list, n_atoms: int = 1) -> float:
        """PROPOSAL s3 table: share of the agent's recent turns that add at least one agenda (sentence) atom that
        unifies with no earlier atom (new_atoms, judged against the whole atom pool), plus the turn's distance
        from the run's visited-regions map."""
        if self.p.novelty_atom == "share":
            novel = len(new_atoms) / max(1, n_atoms)
        else:
            novel = float(len(new_atoms) > 0)
        hist = self.novel_hist.setdefault(speaker, [])
        hist.append(novel)
        share = float(np.mean(hist[-self.p.novelty_window:]))
        dist = 1.0 - _maxcos(v, self.s.regions) if self.s.regions else 1.0
        raw = 0.5 * share + 0.5 * dist   # two parts of the one Novelty need
        return _unit(self._relative(0, raw), self.p.nov_lo, self.p.nov_hi)

    def _coherence(self, v: np.ndarray) -> float:
        topic = float(self.s.topic @ v)
        agenda = _maxcos(v, [o.vec for o in self.s.open_atoms]) if self.s.open_atoms else topic
        recent = [t[1] for t in self.turns[-3:]]
        echo = max(0.0, _maxcos(v, recent) - self.p.echo_cos) / (1.0 - self.p.echo_cos) if recent else 0.0
        raw = 0.5 * topic + 0.5 * agenda - 0.5 * echo
        return _unit(self._relative(1, raw), self.p.coh_lo, self.p.coh_hi)

    def _uptake(self, speaker: str, idx: int) -> float:
        """ACCELERATED-GC s2.3: how much OTHERS' turns between this speaker's previous move and now build on the
        NEW atoms that previous move added (atoms that unified with no earlier atom). Recorded just before the
        speaker's next move. A move that added no new atom earns 0 (restating an existing atom is not uptake)."""
        prev = self.last_own.get(speaker)
        if prev is None:
            return 0.0
        pidx, new_atoms = prev
        if not new_atoms:
            return 0.0
        # PROPOSAL s3.2: others must build on these atoms AND add their own: only a respondent's atoms that were
        # themselves new when said count; a restated (unified) atom, e.g. an exact repeat, counts for nothing.
        others = [own_new for (spk, _v, _atoms, own_new) in self.turns[pidx + 1:idx] if spk != speaker]
        if not others:
            return 0.0
        new = np.stack(new_atoms)
        build = [float(np.max(np.stack(a) @ new.T)) if a else 0.0 for a in others]
        raw = float(np.mean(build))
        if self.p.upt_relative:
            raw = self._relative(2, raw)
        return _unit(raw, self.p.upt_lo, self.p.upt_hi)

    def _closure(self, idx: int) -> float:
        """ACCELERATED-GC s2.3: the Closure outcome is read from the agenda as it stands just before this move,
        so only turns up to idx-1 (the window since the speaker's previous move) can have closed atoms; this
        move's own answers are applied afterwards by _resolve() and count for the NEXT reading."""
        live = [o for o in self.s.open_atoms if idx - o.born <= self.p.max_age
                and (self.p.closure_cap <= 0 or idx - o.born <= self.p.closure_cap)]
        mass = sum(min(1.0, (idx - o.born) / self.p.age_scale) for o in live)
        if self.p.clo_relative:
            mass = self._relative(3, mass)
        return 1.0 - _unit(mass, self.p.clo_lo, self.p.clo_hi)

    def _resolve(self, speaker: str, v: np.ndarray, idx: int) -> None:
        """After reading: this move answers open atoms raised by others; atoms past max_age leave the agenda."""
        keep = []
        for o in self.s.open_atoms:
            if o.speaker != speaker and float(o.vec @ v) >= self.p.answer_cos:
                continue
            if idx - o.born > self.p.max_age:
                continue
            keep.append(o)
        self.s.open_atoms = keep

    def observe_turn(self, speaker: str, vec: np.ndarray, open_vecs: list = (), atom_vecs: list = None) -> dict:
        """atom_vecs: this move's agenda atoms (default: the whole turn is one atom)."""
        idx = len(self.turns)
        v = np.asarray(vec, dtype=np.float32)
        atoms = [np.asarray(a, dtype=np.float32) for a in (atom_vecs if atom_vecs is not None else [v])]
        lv = self.levels.setdefault(speaker, np.full(4, 0.5))
        # this move's new atoms: unify (cos >= unify_cos) with no earlier atom of the run
        pool = np.stack(self.s.atom_pool) if self.s.atom_pool else None
        new_atoms = [a for a in atoms if pool is None or float(np.max(pool @ a)) < self.p.unify_cos]
        sat = np.array([self._novelty(speaker, v, new_atoms, len(atoms)), self._coherence(v),
                        self._uptake(speaker, idx), self._closure(idx)])
        # drift: every agent's deficits rise each turn; only the speaker's fall, by this turn's outcomes
        for spk, other in self.levels.items():
            if spk == speaker:
                continue
            for k in range(4):
                other[k] = drift_step(other[k], 0.0, self.p.rate[k], self.p.gain[k])
        # Uptake and Closure read the window that closed just before this move (ACCELERATED-GC s2.3), so their
        # outcomes enter the level that decides this move; Novelty and Coherence are outcomes of this move itself
        # and enter afterwards (review 3, finding 2: no one-own-move lag).
        for k in (2, 3):
            lv[k] = drift_step(lv[k], sat[k], self.p.rate[k], self.p.gain[k])
        before = lv.copy()
        for k in (0, 1):
            lv[k] = drift_step(lv[k], sat[k], self.p.rate[k], self.p.gain[k])
        # update shared state after reading
        self.s.atom_pool.extend(atoms)
        self._resolve(speaker, v, idx)
        self.s.atoms.append((idx, speaker, v))
        if not self.s.regions or _maxcos(v, self.s.regions) < self.p.region_cos:
            self.s.regions.append(v)
        for q in open_vecs:
            q = np.asarray(q, dtype=np.float32)
            ref = self.s.ever_open if self.p.no_reopen else [o.vec for o in self.s.open_atoms]
            if self.p.open_unify > 0 and ref and float(np.max(np.stack(ref) @ q)) >= self.p.open_unify:
                continue
            self.s.open_atoms.append(OpenAtom(q, speaker, idx))
            self.s.ever_open.append(q)
        self.turns.append((speaker, v, atoms, new_atoms))
        self.last_own[speaker] = (idx, new_atoms)
        return {"speaker": speaker, "sat": sat, "level_before": before, "level_after": lv.copy(),
                "n_new_atoms": len(new_atoms)}
