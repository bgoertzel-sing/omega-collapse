"""Zero-embedding guard (S0a Do 3).

The vendored llm_clients._get_embedding swallows every error and returns [0.0]*3072;
MemoryStore.add then only warns and silently skips indexing, and retrieval runs on a
zero query vector. A run with a missing/invalid key would therefore "succeed" with no
long-term memory at all. strict_embedding() wraps the original so any failure, empty
or all-zero vector raises EmbeddingFailure and the run stops loudly.
"""
from __future__ import annotations

import warnings


class EmbeddingFailure(RuntimeError):
    pass


def strict_embedding(orig):
    def _strict(text, *args, **kwargs):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            emb = orig(text, *args, **kwargs)
        failed = [str(w.message) for w in caught if "Embedding failed" in str(w.message)]
        if failed:
            raise EmbeddingFailure("embedding call failed: " + failed[0][:300])
        return check_vector(emb, text or "")
    _strict.__wrapped__ = orig
    return _strict


def check_vector(emb, text: str = ""):
    """Raise EmbeddingFailure on an empty, non-finite or all-zero vector; else return it as list[float].

    Accepts any 1-D sequence (list, tuple, numpy array from a local embedder) and normalizes it to
    list[float], the type the vendored MemoryStore/chromadb path expects."""
    import math
    if emb is None:
        raise EmbeddingFailure(f"no embedding (None) for text[:60]={text[:60]!r}")
    if hasattr(emb, "tolist"):
        emb = emb.tolist()
    try:
        emb = [float(x) for x in emb]
    except (TypeError, ValueError) as e:
        raise EmbeddingFailure(f"embedding is not a 1-D numeric vector: {e}") from None
    if not emb:
        raise EmbeddingFailure(f"empty embedding for text[:60]={text[:60]!r}")
    if not all(math.isfinite(float(x)) for x in emb):
        raise EmbeddingFailure("non-finite embedding")
    if not any(float(x) != 0.0 for x in emb):
        raise EmbeddingFailure(f"all-zero embedding for text[:60]={text[:60]!r}")
    return emb
