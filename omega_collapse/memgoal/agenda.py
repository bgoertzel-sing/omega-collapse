"""Agenda atoms with provenance and STI (scoping-design-v2 s2, D loop step 1).

Atom kinds (s2 step 1): (Proposal p a t), (OpenQuestion q), (Objection o p), (Prediction r p), (Link t1 t2), (DeadEnd p).
Every atom carries provenance: speaker, turn_id, round. STI: set to 1.0 on creation, +0.5 whenever a later atom
refers to it, multiplied by `decay` once per round (an ECAN-style decay kept in Python for the thin controller;
GoalChainer/WMTM attention replace it in S2).
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

KINDS = ("Proposal", "OpenQuestion", "Objection", "Prediction", "Link", "DeadEnd")
_PREFIX = {"Proposal": "P", "OpenQuestion": "Q", "Objection": "O", "Prediction": "R", "Link": "L", "DeadEnd": "D"}


def norm_text(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (s or "").lower()))


@dataclass
class Atom:
    kind: str
    id: str
    text: str = ""
    target: str | None = None          # Objection/Prediction/DeadEnd: proposal id; Link: earlier turn or proposal id
    speaker: str = ""
    turn_id: str = ""
    round: int = 0
    sti: float = 1.0
    status: str = "open"               # Proposal: open | objected | dead; OpenQuestion: open | stale
    last_round: int = 0                # last round the atom was created or referred to
    novel: bool = True                 # unified with no existing atom when extracted

    def to_dict(self):
        return asdict(self)

    def metta(self) -> str:
        k = self.kind
        if k == "Proposal":
            return f"(Proposal {self.id} {self.speaker} {self.turn_id})"
        if k == "OpenQuestion":
            return f"(OpenQuestion {self.id})"
        if k in ("Objection", "Prediction"):
            return f"({k} {self.id} {self.target})"
        if k == "Link":
            return f"(Link {self.turn_id} {self.target})"
        return f"(DeadEnd {self.target})"


@dataclass
class Agenda:
    decay: float = 0.9
    unify_cos: float = 0.9
    atoms: dict = field(default_factory=dict)
    _n: dict = field(default_factory=lambda: {k: 0 for k in KINDS})

    def new_id(self, kind):
        self._n[kind] += 1
        return f"{_PREFIX[kind]}{self._n[kind]}"

    def of(self, kind, status=None):
        return [a for a in self.atoms.values() if a.kind == kind and (status is None or a.status == status)]

    def unifies(self, kind, text, embedder=None, target=None) -> str | None:
        """id of an existing atom this one repeats, else None (S0d: every atom kind unifies).

        Proposal / OpenQuestion: same kind and same normalised text (or cos >= unify_cos).
        Link / DeadEnd: same kind and same target (they carry no claim of their own).
        Objection / Prediction: same kind, same target, and same normalised text (or cos >= unify_cos);
        a different objection or prediction about the same target is still new.
        """
        if kind in ("Link", "DeadEnd"):
            for a in self.atoms.values():
                if a.kind == kind and a.target == target:
                    return a.id
            return None
        nt = norm_text(text)
        same = [a for a in self.atoms.values() if a.kind == kind and a.text
                and (kind not in ("Objection", "Prediction") or a.target == target)]
        for a in same:
            if norm_text(a.text) == nt and nt:
                return a.id
        if embedder is not None and same and nt:
            import numpy as np
            m = embedder.embed([a.text for a in same])
            sims = m @ embedder.embed([text])[0]
            i = int(np.argmax(sims))
            if sims[i] >= self.unify_cos:
                return same[i].id
        return None

    def add(self, atom: Atom):
        self.atoms[atom.id] = atom
        if atom.target and atom.target in self.atoms:
            t = self.atoms[atom.target]
            t.sti += 0.5
            t.last_round = atom.round
            if atom.kind == "DeadEnd" and t.kind == "Proposal":
                t.status = "dead"
            elif atom.kind == "Objection" and t.kind == "Proposal" and t.status == "open":
                t.status = "objected"
            elif t.kind == "OpenQuestion" and t.status == "stale":
                t.status = "open"                    # a revived question is open again
        return atom

    def tick(self, round_no: int, stale_after: int = 3):
        """End of a round: STI decay; open questions not touched for `stale_after` rounds become stale."""
        for a in self.atoms.values():
            a.sti *= self.decay
            if a.kind == "OpenQuestion" and a.status == "open" and round_no - a.last_round >= stale_after:
                a.status = "stale"

    def dead_targets(self):
        return {a.target for a in self.of("DeadEnd")} | {a.id for a in self.of("Proposal", "dead")}
