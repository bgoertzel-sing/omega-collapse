"""Embedders (docs/INTERFACES.md s4). Rows are L2-normalised so cosine = dot product."""
from __future__ import annotations

import hashlib
import re

import numpy as np

_WORD = re.compile(r"[a-z0-9]+")


class HashEmbedder:
    """Deterministic bag-of-words embedder for tests and mocked smoke runs (no model, no network).

    Each lower-cased word hashes (sha1) to one of `dim` buckets with a +/-1 sign. Texts that share words get a
    positive cosine, so 'related' and 'near-duplicate' behave sensibly in tests.
    """
    name = "hash-bow"

    def __init__(self, dim: int = 256):
        self.dim = dim

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim)
        for w in _WORD.findall(text.lower()):
            h = hashlib.sha1(w.encode()).digest()
            v[int.from_bytes(h[:4], "big") % self.dim] += 1.0 if h[4] & 1 else -1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def embed(self, texts):
        return np.stack([self._vec(t) for t in texts]) if texts else np.zeros((0, self.dim))


_MODELS = {}    # (model name, revision) -> the one SentenceTransformer of this process


def shared_model(model_name: str, revision: str):
    """The local model, loaded once per process and model+revision (each copy costs memory; encoding keeps no state)."""
    key = (model_name, revision)
    if key not in _MODELS:
        from sentence_transformers import SentenceTransformer
        _MODELS[key] = SentenceTransformer(model_name, device="cpu", revision=revision, local_files_only=True)
    return _MODELS[key]


class BgeEmbedder:
    """Local BAAI/bge-small-en-v1.5 (the model WMTM pins). Loaded lazily, local files only: never downloads."""
    name = "bge-small-en-v1.5"

    REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"    # = WMTM embed_index.PINNED_REVISION (docs/PINS.md)

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5", revision: str = REVISION):
        self.model_name, self.revision = model_name, revision
        self._m = None
        self._cache = {}    # text -> vector; same model/CPU/text => same vector, only avoids re-encoding (cos answer-2)

    def embed(self, texts):
        texts = list(texts)
        if not texts:
            return np.zeros((0, 384))
        new = list(dict.fromkeys(t for t in texts if t not in self._cache))
        if new:
            # encode one text per call: BGE output depends on batch composition at ~1e-7
            # (canary 02:55 FAIL), so batch-1 makes each vector a pure function of its text.
            for t in new:
                self._cache[t] = self._encode([t])[0]
        return np.stack([self._cache[t] for t in texts])

    def _encode(self, texts):
        if self._m is None:
            self._m = shared_model(self.model_name, self.revision)
        if not texts:
            return np.zeros((0, 384))
        return np.asarray(self._m.encode(list(texts), normalize_embeddings=True, show_progress_bar=False))


def cos_max(vec: np.ndarray, mat: np.ndarray) -> float:
    """max cosine of one normalised vector against the rows of mat (0.0 if mat is empty)."""
    if mat is None or len(mat) == 0:
        return 0.0
    return float(np.max(mat @ vec))
