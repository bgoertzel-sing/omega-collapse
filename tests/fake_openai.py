"""Deterministic offline stand-ins for the OpenAI chat and embedding clients (no network, no key)."""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

import numpy as np

NAMES = ["Hello {o}, shall we build a lighthouse together?",
         "I walk toward the horizon and sketch the stars.",
         "Let us form a group to explore the caves, {o}.",
         "I plant a garden of glass flowers."]


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest()[:12], 16)


def _content(m):
    return m["content"] if isinstance(m, dict) else getattr(m, "content", str(m))


class FakeChat:
    def __init__(self):
        self.calls = []

    def create(self, model, messages, **kw):
        text = "\n".join(_content(m) for m in messages)
        self.calls.append(text)
        self.models = getattr(self, "models", []) + [model]
        if text.startswith("You are Referee"):
            out = json.dumps({"action_name": "Talk", "is_interaction": True, "valence": "positive",
                              "description": "talks", "group_invitation": False,
                              "agree_to_group": False})
        else:
            out = NAMES[_h(text) % len(NAMES)].format(o="friend") + f" ({_h(text) % 997})"
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=out))])


class FakeEmbed:
    def __init__(self, fail=False, zero=False):
        self.fail, self.zero, self.calls = fail, zero, 0

    def create(self, model, input):
        self.calls += 1
        if self.fail:
            raise RuntimeError("forced embedding failure")
        if self.zero:
            v = [0.0] * 3072
        else:
            rng = np.random.default_rng(_h(input))
            v = rng.normal(size=3072)
            v = (v / np.linalg.norm(v)).tolist()
        return SimpleNamespace(data=[SimpleNamespace(embedding=v)])


def install(llm_clients, *, fail=False, zero=False):
    chat = FakeChat()
    emb = FakeEmbed(fail=fail, zero=zero)
    llm_clients.GPT_CLIENT = SimpleNamespace(chat=SimpleNamespace(completions=chat))
    llm_clients.client_embed = SimpleNamespace(embeddings=emb)
    return chat, emb
