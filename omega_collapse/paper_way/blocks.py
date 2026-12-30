"""Port of the paper's equal-token Vendi (vendor/semantic-collapse-replication/vendi_analysis, MIT, Kong & Lai).

Each third of a run's messages is cut into 16-token blocks; 200 draws of 10 blocks give the normalized Vendi score.
Departure: the tokenizer is passed in (ours is the embedder's own BERT vocabulary, the paper's is cl100k_base).
"""
from __future__ import annotations

import hashlib
from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np

BLOCK_SIZE, M, DRAWS, SEED_BASE = 16, 10, 200, 20260804
PHASES = ("early", "middle", "late")
EPS = 1e-12
Encode = Callable[[Sequence[str]], List[Tuple[List[int], List[Tuple[int, int]]]]]


def load_encoder(tokenizer_json: str) -> Encode:
    from tokenizers import Tokenizer
    t = Tokenizer.from_file(str(tokenizer_json))
    t.no_truncation()
    t.no_padding()
    return lambda texts: [(e.ids, e.offsets) for e in t.encode_batch(list(texts), add_special_tokens=False)]


def phase_slices(n: int) -> Dict[str, Tuple[int, int]]:
    return {"early": (0, n // 3), "middle": (n // 3, (2 * n) // 3), "late": ((2 * n) // 3, n)}


def token_blocks(texts: Sequence[str], encode: Encode) -> List[str]:
    """Consecutive 16-token blocks; a block is kept only if it encodes to the same 16 tokens on its own."""
    stream = "\n".join(texts)
    if not stream:
        return []
    ids, spans = encode([stream])[0]
    cand = []
    for i in range(0, len(ids) // BLOCK_SIZE * BLOCK_SIZE, BLOCK_SIZE):
        s = stream[spans[i][0]:spans[i + BLOCK_SIZE - 1][1]]
        if s:
            cand.append((s, list(ids[i:i + BLOCK_SIZE])))
    again = encode([s for s, _ in cand]) if cand else []
    return [s for (s, want), (got, _) in zip(cand, again) if list(got) == want]


def _seed(*parts: object) -> int:
    payload = "|".join(str(p) for p in (SEED_BASE, *parts)).encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big") % (2 ** 32)


def normalized_vendi_batch(vectors: np.ndarray) -> np.ndarray:
    v = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(v, axis=2, keepdims=True)
    if np.any(norms <= 0) or not np.isfinite(norms).all():
        raise ValueError("invalid embedding norm")
    v = v / norms
    g = np.clip(np.matmul(v, np.swapaxes(v, 1, 2)).astype(np.float64), -1.0, 1.0)
    g /= np.trace(g, axis1=1, axis2=2)[:, None, None]
    eig = np.linalg.eigvalsh(g)
    if float(eig.min()) < -1e-6:
        raise ValueError("negative Gram eigenvalue")
    eig = np.clip(eig, 0.0, None)
    eig /= eig.sum(axis=1, keepdims=True)
    return np.exp(-np.sum(np.where(eig > 0, eig * np.log(eig + EPS), 0.0), axis=1)) / M


def equal_token_vendi(name: str, texts: Sequence[str], encode: Encode, embed) -> Dict[str, float]:
    """embed(list of str) -> rows. Only the blocks that are drawn are embedded."""
    out = {}
    for phase, (a, b) in phase_slices(len(texts)).items():
        pool = token_blocks(texts[a:b], encode)
        if len(pool) < M:
            raise ValueError(f"{name} {phase}: only {len(pool)} blocks")
        g = np.random.default_rng(_seed("rarefaction", name, phase))
        pick = np.vstack([g.choice(len(pool), size=M, replace=False) for _ in range(DRAWS)])
        used, where = np.unique(pick, return_inverse=True)
        E = np.asarray(embed([pool[i] for i in used]), dtype=np.float32)
        out[phase] = float(normalized_vendi_batch(E[where.reshape(pick.shape)]).mean())
    out["late_minus_early"] = out["late"] - out["early"]
    return out
