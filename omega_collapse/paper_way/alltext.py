"""Embed ALL of a text with an embedder that reads only its first 512 tokens (docs/PAPER_WAY_PLAN.md).

Rule: cut the text at word boundaries into consecutive pieces of at most PIECE_TOKENS tokens, embed each piece,
scale each piece vector to length 1, average them weighted by their token counts, scale the average to length 1.
The same rule serves 10-round windows and single messages; a text that fits in one piece is embedded as it is.
"""
from __future__ import annotations

import re
from typing import Callable, List, Sequence, Tuple

import numpy as np

PIECE_TOKENS = 480          # below the model's 512, which include two special tokens
BATCH_TEXTS, BATCH_TOKENS = 256, 19000  # per request; the endpoint limits requests per minute, so send few large ones


def load_counter(tokenizer_json: str) -> Callable[[Sequence[str]], List[int]]:
    """Token counts without the special tokens, from a local tokenizer.json of the BERT uncased vocabulary."""
    from tokenizers import Tokenizer
    t = Tokenizer.from_file(str(tokenizer_json))
    t.no_truncation()
    t.no_padding()
    return lambda texts: [len(e.ids) for e in t.encode_batch(list(texts), add_special_tokens=False)]


def pieces(text: str, count, limit: int = PIECE_TOKENS) -> List[Tuple[str, int]]:
    """[(piece, tokens)]. Joining the pieces gives the text back exactly; no piece is over the limit."""
    words = re.findall(r"\s*\S+\s*$|\s*\S+", text)
    if not words:
        return [(" ", 1)]
    units = []
    for w, n in zip(words, count(words)):
        if n <= limit:
            units.append((w, n))
        else:                                   # one "word" over the limit: cut it by characters (1 char <= 1 token)
            cut = [w[i:i + limit] for i in range(0, len(w), limit)]
            units += list(zip(cut, count(cut)))
    out, cur, n = [], [], 0
    for w, k in units:
        if cur and n + k > limit:
            out.append(("".join(cur), n))
            cur, n = [], 0
        cur.append(w)
        n += k
    out.append(("".join(cur), n))
    real = count([p for p, _ in out])
    if "".join(p for p, _ in out) != text or max(real) > limit:
        raise ValueError("pieces do not cover the text or are over the limit")
    return [(p, max(1, k)) for (p, _), k in zip(out, real)]


def batches(sizes: Sequence[int]) -> List[Tuple[int, int]]:
    """Consecutive [start, stop) ranges within both request limits (a single text always fits)."""
    out, start, total = [], 0, 0
    for i, n in enumerate(sizes):
        if i > start and (i - start >= BATCH_TEXTS or total + n > BATCH_TOKENS):
            out.append((start, i))
            start, total = i, 0
        total += n
    return out + [(start, len(sizes))] if len(sizes) else out


def embed_all(create, texts: Sequence[str], count, limit: int = PIECE_TOKENS) -> np.ndarray:
    """create(list of str) -> rows. One unit row per text, every piece read in full."""
    cut = [pieces(t, count, limit) for t in texts]
    flat = [p for c in cut for p, _ in c]
    rows = []
    for a, b in batches([n for c in cut for _, n in c]):
        v = np.asarray(create(flat[a:b]), dtype=np.float64)
        if v.ndim != 2 or len(v) != b - a or not np.isfinite(v).all():
            raise ValueError("bad embedding response")
        rows.append(v)
    e = np.vstack(rows)
    norm = np.linalg.norm(e, axis=1, keepdims=True)
    if (norm <= 0).any():
        raise ValueError("all-zero embedding")
    e = e / norm
    out, i = [], 0
    for c in cut:
        w = np.array([k for _, k in c], dtype=float)
        m = (w[:, None] * e[i:i + len(c)]).sum(axis=0) / w.sum()
        out.append(m / np.linalg.norm(m))
        i += len(c)
    return np.vstack(out)
