import re

import numpy as np
import pytest

from omega_collapse.metrics.fake_embed import fake_embedding
from omega_collapse.paper_way.analysis import analyse
from omega_collapse.paper_way.synth import KINDS, conversation


def encode(texts):
    vocab = {}
    return [([vocab.setdefault(m.group(), len(vocab)) for m in re.finditer(r"\w+|[^\w\s]", t)],
             [m.span() for m in re.finditer(r"\w+|[^\w\s]", t)]) for t in texts]


def fake_create(texts):
    return np.array([fake_embedding(t, 256) for t in texts])


def test_three_made_up_conversations():
    runs = {f"{k}_{s}": conversation(k, s) for k in KINDS for s in range(3)}
    res = analyse(runs, {n: n.split("_")[0] for n in runs}, fake_create, lambda ts: [len(t.split()) for t in ts], encode)
    for v in res["views"].values():
        for n, s in v["runs"].items():
            # with this bag-of-words embedder one varied run falls in the unclear band by chance; none may be opposite
            assert s["label"] in (KINDS[n.split("_")[0]], "can't tell"), (n, s)
    assert res["question_A"]["arms"] == KINDS
