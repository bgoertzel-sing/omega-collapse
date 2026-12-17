"""TEST-ONLY stand-in for omega_collapse/memgoal/sensors.py NeedSensors, with the exact interface of
sensor-replay head c7686e4 (order answer 2, 2026-12-16). Not the real sensors: simple cosine-based levels so
the push wiring can be tested. Needs order: novelty, coherence, uptake, closure.
Do not move this into omega_collapse/memgoal/ (sensors.py belongs to the sensor-replay task)."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SensorParams:
    rise: float = 0.05        # per-turn drift of every other agent's levels towards 1 (unmet)
    relief: float = 0.5       # share of a level removed by full satisfaction


class NeedSensors:
    name = "needsensors-standin-c7686e4"

    def __init__(self, topic_vec: np.ndarray, params: SensorParams = SensorParams()):
        self.topic_vec = np.asarray(topic_vec, dtype=float)
        self.params = params
        self.levels: dict = {}              # speaker -> np.array(4)
        self.seen: list = []                # earlier turn vectors
        self.calls: list = []               # (speaker, n_open, n_atoms) per call, for tests

    def _lv(self, s):
        return self.levels.setdefault(s, np.full(4, 0.5))

    def observe_turn(self, speaker: str, vec: np.ndarray, open_vecs: list = (), atom_vecs: list = None) -> dict:
        vec = np.asarray(vec, dtype=float)
        atoms = [vec] if atom_vecs is None else [np.asarray(a, dtype=float) for a in atom_vecs]
        self.calls.append((speaker, len(open_vecs), None if atom_vecs is None else len(atom_vecs)))
        before = self._lv(speaker).copy()
        nov = 1.0 - (max(float(v @ vec) for v in self.seen) if self.seen else 0.0)
        coh = float(np.clip(self.topic_vec @ vec, 0, 1))
        upt = float(np.clip(max((float(v @ vec) for v in self.seen[-3:]), default=0.0), 0, 1))
        clo = float(np.clip(max((float(o @ a) for o in open_vecs for a in atoms), default=0.0), 0, 1))
        sat = np.clip(np.array([nov, coh, upt, clo]), 0, 1)
        after = np.clip(before * (1 - self.params.relief * sat), 0, 1)
        self.levels[speaker] = after
        for s, lv in self.levels.items():
            if s != speaker:
                self.levels[s] = np.clip(lv + self.params.rise * (1 - lv), 0, 1)
        self.seen.append(vec)
        return {"speaker": speaker, "sat": sat, "level_before": before, "level_after": after.copy(),
                "n_new_atoms": len(atoms)}
