"""Deterministic offline stand-in for OpenAI text-embedding-3-large, used only by tests and the reference diff.

Bag-of-words hashing: each lower-cased word token maps to a fixed pseudo-random Gaussian vector (seeded by sha256
of the token); a text's vector is the sum over its tokens. So texts that share words get similar vectors, as real
embeddings roughly do, and the output depends only on the input string. Vectors are NOT unit-normalized, so the
normalization steps of the paper's code are exercised. Same function is served to the paper's scripts through the
stub `openai` package in tools/ref_diff/stub, so both sides see identical raw embeddings.
"""
from __future__ import annotations

import hashlib
import re

import numpy as np

DIM = 3072
_TOK = re.compile(r"\w+")
_cache: dict = {}


def _tok_vec(tok: str, dim: int) -> np.ndarray:
    key = (tok, dim)
    v = _cache.get(key)
    if v is None:
        seed = int.from_bytes(hashlib.sha256(tok.encode("utf-8")).digest()[:8], "little")
        v = np.random.default_rng(seed).standard_normal(dim).astype(np.float64)
        _cache[key] = v
    return v


def fake_embedding(text: str, dim: int = DIM) -> list:
    toks = _TOK.findall(text.lower()) or ["<empty>"]
    v = np.zeros(dim, dtype=np.float64)
    for t in toks:
        v += _tok_vec(t, dim)
    v = v / 7.0 + 0.01           # not unit length; small offset like real embeddings' shared component
    return [float(x) for x in v]


class FakeEmbeddingsClient:
    """Mimics openai.OpenAI().embeddings.create(model=..., input=[...]) -> .data[i].embedding."""

    class _Item:
        def __init__(self, emb):
            self.embedding = emb

    class _Resp:
        def __init__(self, data):
            self.data = data

    def __init__(self, dim: int = DIM):
        self.dim = dim
        self.calls = 0

    def create(self, model=None, input=None, **kw):   # noqa: A002 (openai's parameter name)
        self.calls += 1
        texts = [input] if isinstance(input, str) else list(input)
        return self._Resp([self._Item(fake_embedding(t, self.dim)) for t in texts])
