"""Embedding access for S0c metrics: disk cache + structural checks.

Everything that embeds (semantic.py window docs, Vendi utterances) talks to
an object with the OpenAI shape ``create(model=..., input=[...]) -> resp``
where ``resp.data[i].embedding`` is a list of floats. Real use: an
``openai.OpenAI().embeddings``; tests: ``fake_embed.FakeEmbeddingsClient``.

CachedEmbeddings wraps such a client:
- key = sha256(model + "\\0" + text); one .npy per key under cache_dir/<k[:2]>/
  (raw vector as returned, so cached and live runs are byte-identical);
- only cache misses go to the API (one request per call, order kept);
- refuses (raises) on an all-zero or non-finite vector or a wrong dimension,
  so a failing API can never silently become zero diversity (sanity gate);
- counts calls/texts/chars for cost reporting (3-large $0.13 / M tokens,
  ~4 chars per token).
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

import numpy as np

MODEL = "text-embedding-3-large"
DIM = 3072
USD_PER_MTOK = 0.13
# Paper (compute_embedding_diversity_vendi.py) utterance batching:
BATCH_SIZE = 64
MAX_BATCH_CHARS = 180_000
CHUNK_CHARS = 25_000
MAX_PARTS = 15


@dataclass
class _Item:
    embedding: List[float]


@dataclass
class _Resp:
    data: List[_Item]


class CachedEmbeddings:
    def __init__(self, client, cache_dir: os.PathLike | str, dim: int = DIM, model: str = MODEL,
                 served_model: Optional[str] = None):
        """served_model: answer requests for `model` with another embedding model
        (cross-check, e.g. a local bge or the hive endpoint); cache keys use it."""
        self.client = client
        self.cache_dir = Path(cache_dir)
        self.dim = dim
        self.model = model
        self.served_model = served_model or model
        self.api_calls = 0
        self.api_texts = 0
        self.api_chars = 0
        self.hits = 0

    def _path(self, model: str, text: str) -> Path:
        k = hashlib.sha256((model + "\0" + text).encode("utf-8")).hexdigest()
        return self.cache_dir / k[:2] / (k + ".npy")

    def _check(self, v: np.ndarray, text: str) -> None:
        if v.shape != (self.dim,):
            raise ValueError(f"embedding dim {v.shape} != ({self.dim},)")
        if not np.all(np.isfinite(v)) or not np.any(v):
            raise ValueError(f"all-zero or non-finite embedding for text starting {text[:40]!r}")

    def create(self, model: str, input: Sequence[str], **kw) -> _Resp:
        if model != self.model:
            raise ValueError(f"model {model!r} != {self.model!r}")
        texts = list(input)
        model = self.served_model
        out: List[Optional[np.ndarray]] = [None] * len(texts)
        miss = []
        for i, t in enumerate(texts):
            p = self._path(model, t)
            if p.exists():
                v = np.load(p)
                self._check(v, t)
                out[i] = v
                self.hits += 1
            else:
                miss.append(i)
        if miss:
            resp = self.client.create(model=model, input=[texts[i] for i in miss], **kw)
            if len(resp.data) != len(miss):
                raise ValueError(f"API returned {len(resp.data)} vectors for {len(miss)} inputs")
            self.api_calls += 1
            self.api_texts += len(miss)
            self.api_chars += sum(len(texts[i]) for i in miss)
            for i, item in zip(miss, resp.data):
                v = np.asarray(item.embedding, dtype=np.float64)
                self._check(v, texts[i])
                p = self._path(model, texts[i])
                p.parent.mkdir(parents=True, exist_ok=True)
                tmp = p.with_name(p.name + f".{os.getpid()}.tmp")
                with open(tmp, "wb") as fh:
                    np.save(fh, v)
                os.replace(tmp, p)
                out[i] = v
        return _Resp([_Item(v.tolist()) for v in out])  # type: ignore[union-attr]

    def est_cost_usd(self) -> float:
        return self.api_chars / 4.0 / 1e6 * USD_PER_MTOK


def _l2(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return (v / n).astype(np.float32) if n else v.astype(np.float32)


def embed_utterances(embedder, texts: Sequence[str], model: str = MODEL) -> np.ndarray:
    """Port of the paper's embed_unique_texts batching: texts longer than
    CHUNK_CHARS are chunked (<= MAX_PARTS) and mean-pooled; others go in
    batches of <= BATCH_SIZE texts / MAX_BATCH_CHARS chars. Rows L2-normalized."""
    res: List[Optional[np.ndarray]] = [None] * len(texts)
    normal = []
    for i, t in enumerate(texts):
        if len(t) > CHUNK_CHARS:
            s = t or " "
            parts = [s[j:j + CHUNK_CHARS] for j in range(0, len(s), CHUNK_CHARS)][:MAX_PARTS] or [" "]
            r = embedder.create(model=model, input=parts)
            res[i] = _l2(np.mean([np.asarray(d.embedding, dtype=np.float32) for d in r.data], axis=0))
        else:
            normal.append(i)
    bi: List[int] = []
    bt: List[str] = []
    bc = 0

    def flush() -> None:
        nonlocal bi, bt, bc
        if bi:
            r = embedder.create(model=model, input=bt)
            for i, d in zip(bi, r.data):
                res[i] = _l2(np.asarray(d.embedding, dtype=np.float32))
        bi, bt, bc = [], [], 0
    for i in normal:
        t = texts[i] or " "
        if bi and (len(bi) >= BATCH_SIZE or bc + len(t) > MAX_BATCH_CHARS):
            flush()
        bi.append(i)
        bt.append(t)
        bc += len(t)
    flush()
    if any(v is None for v in res):
        raise RuntimeError("embedding response did not cover every utterance")
    return np.vstack(res).astype(np.float32) if res else np.zeros((0, DIM), np.float32)  # type: ignore[arg-type]
