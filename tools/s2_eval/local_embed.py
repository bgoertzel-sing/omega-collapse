"""Local sentence-transformers embeddings with the OpenAI embeddings surface (create(model, input) -> .data[i].embedding).

Used when the evaluation embedder's endpoint is not reachable from the host (order t-2026-12-16-omega-collapse-arm-r-eval:
the provisional on-topic margin m on the DeepSeek S1 transcripts). S1-DS scored with WhereIsAI/UAE-Large-V1 served by
the hive endpoint; this runs the same model id locally on CPU (CLS pooling per the model's sentence-transformers config,
max 512 tokens, rows L2-normalised). Numbers are close to, not byte-identical with, the endpoint's. The model is read
from the local Hugging Face cache only (HF_HUB_OFFLINE=1); it never downloads.
"""
from __future__ import annotations

import os


class _Item:
    def __init__(self, e):
        self.embedding = e


class _Resp:
    def __init__(self, data):
        self.data = data


class LocalSTEmbeddings:
    def __init__(self, model: str, batch_size: int = 32):
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from sentence_transformers import SentenceTransformer
        self.model_name, self.batch_size = model, batch_size
        self.model = SentenceTransformer(model, device="cpu")
        self.dim = int(self.model.get_sentence_embedding_dimension())
        self.calls = 0

    def create(self, model=None, input=None, **kw):   # noqa: A002 (openai's parameter name)
        texts = [input] if isinstance(input, str) else list(input)
        self.calls += 1
        v = self.model.encode(texts, batch_size=self.batch_size, normalize_embeddings=True, convert_to_numpy=True,
                              show_progress_bar=False)
        return _Resp([_Item([float(x) for x in row]) for row in v])
