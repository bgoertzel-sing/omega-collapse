import tempfile
import unittest

import numpy as np

from omega_collapse.metrics.embed import CachedEmbeddings, embed_utterances
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient


class Zero:
    def create(self, model, input, **kw):
        return FakeEmbeddingsClient._Resp([FakeEmbeddingsClient._Item([0.0] * 3072) for _ in input])


class Cache(unittest.TestCase):
    def test_hits_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            c = CachedEmbeddings(FakeEmbeddingsClient(), d)
            a = c.create(model="text-embedding-3-large", input=["x y", "z"])
            b = c.create(model="text-embedding-3-large", input=["z", "x y", "new"])
            self.assertEqual(c.api_calls, 2)
            self.assertEqual(c.api_texts, 3)
            self.assertEqual(c.hits, 2)
            self.assertEqual(a.data[0].embedding, b.data[1].embedding)
            live = FakeEmbeddingsClient().create(model="text-embedding-3-large", input=["x y"]).data[0].embedding
            self.assertEqual(a.data[0].embedding, live)

    def test_refuses_zero_vectors(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                CachedEmbeddings(Zero(), d).create(model="text-embedding-3-large", input=["a"])

    def test_refuses_wrong_model(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                CachedEmbeddings(FakeEmbeddingsClient(), d).create(model="text-embedding-3-small", input=["a"])

    def test_embed_utterances_batches_and_normalizes(self):
        with tempfile.TemporaryDirectory() as d:
            c = CachedEmbeddings(FakeEmbeddingsClient(), d)
            texts = [f"utt {i}" for i in range(130)] + ["long " * 6000]
            E = embed_utterances(c, texts)
            self.assertEqual(E.shape, (131, 3072))
            self.assertTrue(np.allclose(np.linalg.norm(E, axis=1), 1.0, atol=1e-5))
            self.assertEqual(c.api_calls, 4)  # 1 chunked long text + 3 batches of <=64


if __name__ == "__main__":
    unittest.main()
