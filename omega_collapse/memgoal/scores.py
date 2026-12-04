"""Per-turn scores and the collapse detector (scoping-design-v2 s2: D loop step 2 and the scores new/related/stim).

All scores use local embeddings (bge; HashEmbedder in tests) and agenda atoms, no LLM judge, so the controller cannot
be tuned to the evaluation metrics (3-large, judge).

- new(t)     = 1 - max cos(t, {a's WMTM active working set} U {all earlier turns}) + fraction of t's extracted atoms that unify
               with no existing atom (0 when t yields no atoms). Range [0, 2].
- related(t) = 1 if t has an explicit Link to an earlier turn or proposal, or if max cos(t, turns of the last 3
               rounds) lies in the band [0.35, 0.80]; else 0.
- stim(t)    = number of turns by OTHER agents within the next 2 rounds that Link to t (to t's T-id or to an atom
               created by t) and have new >= the run median, capped at 2. Lagged: final once 2 rounds have passed.
- Detector   : rolling normalised Vendi over the utterances of the last 3 rounds, and divergence degree = cosine
               distance between the centroid of the last 3 rounds and of the 3 rounds before (the paper's "distance
               between consecutive intervals", on a rolling window). Collapse is flagged when either falls below its
               threshold; thresholds are the arm-A pilot medians (config; None = that test is off).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

BAND = (0.35, 0.80)


def normalized_vendi(emb: np.ndarray) -> float:
    """exp(eigen-entropy of the cosine Gram / n) / n, in [1/n, 1]. Rows must be L2-normalised."""
    n = len(emb)
    if n == 0:
        return 0.0
    k = emb @ emb.T / n
    ev = np.clip(np.linalg.eigvalsh(k), 0, None)
    ev = ev[ev > 1e-12]
    ev = ev / ev.sum()
    return float(np.exp(-(ev * np.log(ev)).sum()) / n)


def divergence(prev: np.ndarray, cur: np.ndarray) -> float:
    if len(prev) == 0 or len(cur) == 0:
        return 0.0
    a, b = prev.mean(0), cur.mean(0)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(1 - a @ b / (na * nb)) if na and nb else 0.0


@dataclass
class TurnScore:
    turn: int
    round: int
    speaker: str
    new: float
    new_sem: float
    new_atoms: float
    related: int
    linked_to: list = field(default_factory=list)      # T-ids / atom ids this turn links to
    created: list = field(default_factory=list)        # atom ids this turn created
    move: str | None = None                            # move kind that produced the turn (D)
    stim: int = 0
    stim_final: bool = False


class Scorer:
    def __init__(self, embedder, band=BAND, vendi_threshold=None, div_threshold=None, window=3):
        self.emb, self.band, self.window = embedder, band, window
        self.vendi_threshold, self.div_threshold = vendi_threshold, div_threshold
        self.texts, self.vecs, self.rounds, self.speakers = [], [], [], []
        self.scores: list[TurnScore] = []

    def _mat(self, idx):
        return np.stack([self.vecs[i] for i in idx]) if idx else np.zeros((0, 1))

    def score(self, utt, extracted, memory_items=(), move=None) -> TurnScore:
        v = self.emb.embed([utt["text"]])[0]
        earlier = list(range(len(self.vecs)))
        pool = [self.vecs[i] for i in earlier]
        if memory_items:
            pool += list(self.emb.embed([t for t, *_ in memory_items]))
        new_sem = 1.0 - (float(np.max(np.stack(pool) @ v)) if pool else 0.0)
        n_atoms = extracted.n if extracted is not None else 0
        new_atoms = (len(extracted.new) / n_atoms) if n_atoms else 0.0
        links = list(getattr(extracted, "links", None) or
                     [a.target for a in (extracted.new if extracted else []) if a.kind == "Link"])
        recent = [i for i in earlier if self.rounds[i] >= utt["round"] - (self.window - 1)]
        mc = float(np.max(self._mat(recent) @ v)) if recent else None
        related = int(bool(links) or (mc is not None and self.band[0] <= mc <= self.band[1]))
        ts = TurnScore(turn=utt["turn"], round=utt["round"], speaker=utt["speaker"], new=new_sem + new_atoms,
                       new_sem=new_sem, new_atoms=new_atoms, related=related, linked_to=links,
                       created=[a.id for a in (extracted.new if extracted else []) if a.kind != "Link"],
                       move=(move or {}).get("kind") if isinstance(move, dict) else getattr(move, "kind", None))
        self.texts.append(utt["text"]); self.vecs.append(v); self.rounds.append(utt["round"])
        self.speakers.append(utt["speaker"]); self.scores.append(ts)
        return ts

    def median_new(self):
        return float(np.median([s.new for s in self.scores])) if self.scores else 0.0

    def update_stim(self, current_round):
        """Recompute stim for every not-yet-final turn; returns the turns that became final this call."""
        med, done = self.median_new(), []
        for s in self.scores:
            if s.stim_final:
                continue
            refs = {f"T{s.turn}", *s.created}
            later = [o for o in self.scores if o.turn > s.turn and o.speaker != s.speaker
                     and o.round <= s.round + 2 and refs & set(o.linked_to) and o.new >= med]
            s.stim = min(len(later), 2)
            if current_round >= s.round + 2:
                s.stim_final = True
                done.append(s)
        return done

    def detector(self, current_round):
        """(collapsed, vendi, div) over the last `window` complete rounds up to current_round."""
        lo = current_round - self.window + 1
        cur = [i for i, r in enumerate(self.rounds) if lo <= r <= current_round]
        prev = [i for i, r in enumerate(self.rounds) if lo - self.window <= r < lo]
        if not cur:
            return False, None, None
        vd = normalized_vendi(self._mat(cur))
        dv = divergence(self._mat(prev), self._mat(cur)) if prev else None
        flag = (self.vendi_threshold is not None and vd < self.vendi_threshold) or \
               (self.div_threshold is not None and dv is not None and dv < self.div_threshold)
        return bool(flag), vd, dv
