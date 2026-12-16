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
