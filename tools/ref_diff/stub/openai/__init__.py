"""Offline stub of the `openai` package for running the paper's metric scripts UNCHANGED in the reference diff.

OpenAI(api_key=...).embeddings.create(model=..., input=[...]) returns omega_collapse.metrics.fake_embed vectors, the
same ones our port sees, so any difference in output comes from the metric code and not from the embeddings.
"""
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient


class OpenAI:
    def __init__(self, *a, **kw):
        self.embeddings = FakeEmbeddingsClient()
