"""Moves of the thin D controller (scoping-design-v2 s2, D loop step 3) and their literal tasks.

A move is a one-turn task tied to named agenda items. Only `task` (the user turn) and `context_items` (the context
slot) ever reach the model (docs/INTERFACES.md s3). Task templates never ask for novelty, diversity or creativity:
the goal acts only through WHICH item is chosen (tests/test_controller.py checks the wording).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

# menu order = deterministic tie-break order
MENU = ("DevelopNeglected", "ConnectClusters", "Predict", "Objection", "ReviveStale", "FarRecall")
GOALS = ("New", "Related", "Stimulate")

# (Predicts (Move m) g s) priors; updated online from outcomes (contextual bandit). Only DevelopNeglected/New = 0.6
# is given in the scoping note; the rest are this implementation's priors, logged per run.
PRIORS = {
    "DevelopNeglected": {"New": 0.6, "Related": 0.7, "Stimulate": 0.5},
    "ConnectClusters":  {"New": 0.7, "Related": 0.6, "Stimulate": 0.6},
    "Predict":          {"New": 0.5, "Related": 0.8, "Stimulate": 0.6},
    "Objection":        {"New": 0.5, "Related": 0.9, "Stimulate": 0.7},
    "ReviveStale":      {"New": 0.4, "Related": 0.8, "Stimulate": 0.5},
    "FarRecall":        {"New": 0.8, "Related": 0.4, "Stimulate": 0.5},
}

TEMPLATES = {
    "DevelopNeglected": "Develop {a}: {ta} Work out one concrete mechanism or consequence of it.",
    "ConnectClusters":  "Connect {a} and {b}: say one concrete way that \"{ta}\" bears on \"{tb}\".",
    "Predict":          "State a testable prediction of {a}: {ta}",
    "Objection":        "State one counterexample to {a}: {ta}",
    "ReviveStale":      "Answer the open question {a}: {ta}",
    "FarRecall":        "Relate this earlier point to the current discussion: {ta}",
}

BANNED_WORDS = ("novel", "new idea", "creative", "creativity", "divers", "original", "different", "surpris",
                "interesting", "fresh", "unusual", "be bold")


@dataclass
class Move:
    kind: str
    target_ids: list
    task: str
    context_items: list
    scores: dict = field(default_factory=dict)        # logged only, never shown to the model
    hide_current_round: bool = False                  # collapse mode: harness withholds others' current-round turns

    def to_dict(self):
        return asdict(self)

    def model_visible(self):
        """Exactly what may reach the model."""
        return {"task": self.task, "context_items": list(self.context_items)}


def make(kind, targets, texts, context_items=None, **kw):
    a = targets[0] if targets else ""
    b = targets[1] if len(targets) > 1 else ""
    ta = texts[0] if texts else ""
    tb = texts[1] if len(texts) > 1 else ""
    task = TEMPLATES[kind].format(a=a, b=b, ta=ta.rstrip(".") + ".", tb=tb.rstrip("."))
    task = task.replace("..", ".").replace(".\".", "\".")
    return Move(kind=kind, target_ids=list(targets), task=task, context_items=list(context_items or texts), **kw)


# ───────────────────────── S2 shared move layer and arm R (t-2026-12-16-omega-collapse-arm-r-eval) ─────────────────────────
# ACCELERATED-GC.md s2/s4: D2 and arm R share the sensors, the agenda, the move menu (MENU above), the norms and the
# target sampling; they differ ONLY in how the move kind is chosen (D2: GoalChainer v2's review; R: a seeded uniform
# draw). The norm filter (admissible_targets) and the target sampler (TargetSampler) below are that shared layer:
# D2's adapter should call these two functions so the two arms cannot drift apart. Nothing above this line changed.
#
# Norms (the deontic rules of the D2 domain, ACCELERATED-GC.md s2 "Norms"):
#   dead-end veto  a kind is forbidden when it has no live target (no target that is not a DeadEnd / dead proposal);
#   no self-object Objection is forbidden against the agent's own proposal.
# Live targets per kind (the same sources ThinD.candidates draws from, all of them instead of one each):
#   DevelopNeglected  every live Proposal                 ConnectClusters  every pair of live Proposals
#   Predict           every live Proposal not predicted   Objection        every live Proposal of another speaker,
#   ReviveStale       every stale OpenQuestion                             not yet objected
#   FarRecall         the agent's memory items with utility >= the median (needs a memory and >= 1 live Proposal)

import math as _math
import random as _random
import statistics as _statistics


def admissible_targets(agent, agenda, memory_items=None):
    """kind -> list of (target_ids, texts, sti) for every kind the norms admit; kinds without a live target are absent.

    Deterministic and order-stable (agenda ids, then memory order), so a seeded sampler gives reproducible runs."""
    dead = agenda.dead_targets()
    props = sorted((p for p in agenda.of("Proposal") if p.id not in dead), key=lambda a: _id_key(a.id))
    out = {k: [] for k in MENU}
    for p in props:
        out["DevelopNeglected"].append(([p.id], [p.text], p.sti))
    for i in range(len(props)):
        for j in range(i + 1, len(props)):
            a, b = props[i], props[j]
            out["ConnectClusters"].append(([a.id, b.id], [a.text, b.text], (a.sti + b.sti) / 2.0))
    predicted = {a.target for a in agenda.of("Prediction")}
    out["Predict"] = [([p.id], [p.text], p.sti) for p in props if p.id not in predicted]
    objected = {a.target for a in agenda.of("Objection")}
    out["Objection"] = [([p.id], [p.text], p.sti) for p in props if p.speaker != agent and p.id not in objected]
    stale = sorted(agenda.of("OpenQuestion", "stale"), key=lambda a: _id_key(a.id))
    out["ReviveStale"] = [([q.id], [q.text], q.sti) for q in stale if q.id not in dead]
    if memory_items and props:
        items = list(memory_items)
        med = _statistics.median(u for _, u in items)          # = np.median, as ThinD.candidates
        out["FarRecall"] = [([], [t], 0.0) for t, u in items if u >= med]
    return {k: v for k, v in out.items() if v}


def _id_key(i):
    head = i.rstrip("0123456789")
    tail = i[len(head):]
    return (head, int(tail) if tail else -1, i)


class TargetSampler:
    """Target choice for a given kind: sample by agenda STI with a refractory cooldown (ACCELERATED-GC.md s2).

    weight = exp(-sti / tau) for the kinds that seek neglected material (DevelopNeglected, ConnectClusters, Predict,
    ReviveStale), exp(+sti / tau) for Objection (it answers what is being attended to), uniform for FarRecall.
    A target used (by any agent) within the last `cooldown` rounds gets weight 0 unless every target of the kind is
    in cooldown; then the plain weights apply. The refractory trace never changes which kinds are admissible."""

    ATTEND = ("Objection",)

    def __init__(self, seed=0, cooldown=3, tau=1.0):
        self.rng = _random.Random(f"S2-target:{seed}")
        self.cooldown, self.tau = cooldown, tau
        self.last_used = {}                     # target id -> round last used

    def weights(self, kind, cands, rnd):
        if kind == "FarRecall":
            w = [1.0] * len(cands)
        else:
            sgn = 1.0 if kind in self.ATTEND else -1.0
            w = [_math.exp(sgn * float(sti) / self.tau) for _, _, sti in cands]
        cool = [all(rnd - self.last_used.get(t, -10 ** 9) > self.cooldown for t in ids) for ids, _, _ in cands]
        if any(cool):
            w = [x if ok else 0.0 for x, ok in zip(w, cool)]
        return w

    def sample(self, kind, cands, rnd):
        w = self.weights(kind, cands, rnd)
        ids, texts, _ = cands[self.rng.choices(range(len(cands)), weights=w, k=1)[0]]
        for t in ids:
            self.last_used[t] = rnd
        return list(ids), list(texts)


def choose_kind_uniform(admissible, rng):
    """Arm R's whole decision: a uniform draw over the admissible kinds (in MENU order). It is given nothing else:
    no needs, no sensors, no scores, no history, no agenda (order Useless-if 2)."""
    kinds = [k for k in MENU if k in set(admissible)]
    return rng.choice(kinds) if kinds else None


class ArmR:
    """MoveHook (docs/INTERFACES.md s3) for arm R, the S2 random-choice control.

    Per main turn: the agenda (filled by the same AgendaExtractor as D2) and the agent's memory items give the
    admissible kinds and their live targets (admissible_targets: the norm filter); the kind is
    choose_kind_uniform(admissible kinds, the kind RNG); the target is TargetSampler.sample. No kind admissible:
    no move (the vendored user turn), logged as a hold. No redo check and no collapse mode (thin D2 has neither).
    Every decision is logged (event "move") with the admissible set and a 'failed' flag; an exception while deciding
    is caught, logged as failed and answered with no move, so S2's engine-failure rule can count it.
    """

    def __init__(self, agents, extractor, memory=None, seed=0, cooldown=3, tau=1.0):
        self.agents, self.x, self.memory, self.seed = list(agents), extractor, memory, seed
        self.kind_rng = _random.Random(f"S2-R-kind:{seed}")
        self.targets = TargetSampler(seed=seed, cooldown=cooldown, tau=tau)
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
        except Exception as e:                  # extractor failure: logged, the run goes on (counted by S2 eval)
            self.log.append({"event": "extract_failed", "round": utt["round"], "turn": utt.get("turn"),
                             "error": f"{type(e).__name__}: {e}"})

    def choose_move(self, agent, rnd):
        self._advance(rnd)
        rec = {"event": "move", "round": rnd, "agent": agent, "failed": False, "chooser": "uniform"}
        try:
            mem = self.memory.items(agent) if self.memory is not None and hasattr(self.memory, "items") else None
            adm = admissible_targets(agent, self.x.agenda, mem)
            rec["admissible"] = {k: len(v) for k, v in adm.items()}
            kind = choose_kind_uniform(tuple(adm), self.kind_rng)
            mv = None
            if kind is not None:
                ids, texts = self.targets.sample(kind, adm[kind], rnd)
                mv = make(kind, ids, texts)
                mv.scores = {"chooser": "uniform", "n_admissible": len(adm)}
            rec["move"] = mv.to_dict() if mv else None
            rec["hold"] = mv is None
        except Exception as e:
            mv = None
            rec.update(failed=True, error=f"{type(e).__name__}: {e}", move=None, hold=False)
        self.log.append(rec)
        return mv

    def check(self, agent, draft):
        return None

    def controller_turns(self):
        moves = [r for r in self.log if r["event"] == "move"]
        return {"turns": len(moves), "failed": sum(bool(r.get("failed")) for r in moves),
                "holds": sum(bool(r.get("hold")) for r in moves)}
