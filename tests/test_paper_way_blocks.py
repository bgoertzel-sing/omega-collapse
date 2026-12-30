import importlib.util
import re
import sys
from pathlib import Path

import numpy as np
import pytest

from omega_collapse.paper_way import blocks as B
from omega_collapse.paper_way import rules as R

V = Path(__file__).resolve().parents[1] / "vendor/semantic-collapse-replication/vendi_analysis"


class Enc:
    """Tokens are words with the space before them, single marks and newlines: both interfaces, no download."""
    def __init__(self):
        self.vocab = {}

    def _split(self, s):
        return [(m.group(), m.span()) for m in re.finditer(r" ?\w+|\s|[^\w\s]", s)]

    def encode(self, s, disallowed_special=()):
        return [self.vocab.setdefault(t, len(self.vocab)) for t, _ in self._split(s)]

    def decode_single_token_bytes(self, i):
        return list(self.vocab)[i].encode()

    def encode_ordinary_batch(self, texts, num_threads=1):
        return [self.encode(t) for t in texts]

    def ours(self, texts):
        return [(self.encode(t), [p for _, p in self._split(t)]) for t in texts]


@pytest.fixture
def vendored(monkeypatch):
    for m in ("pandas", "tiktoken"):
        pytest.importorskip(m)
    if importlib.util.find_spec("zstandard") is None:
        monkeypatch.setitem(sys.modules, "zstandard", type(sys)("zstandard"))
    monkeypatch.syspath_prepend(str(V))
    for m in ("config", "src", "src.preprocessing", "src.vendi"):
        monkeypatch.delitem(sys.modules, m, raising=False)
    import src.preprocessing as p
    import src.vendi as v
    yield p, v
    for m in ("config", "src", "src.preprocessing", "src.vendi"):
        sys.modules.pop(m, None)


def test_same_numbers_as_the_papers_code(vendored, monkeypatch):
    import pandas as pd
    p, v = vendored
    monkeypatch.setattr(v, "EMBEDDING_DIMENSION", 32)
    g = np.random.default_rng(3)
    texts = [" ".join(f"w{g.integers(60)}" for _ in range(g.integers(5, 40))) + "." for _ in range(90)]
    enc, vec = Enc(), {}

    def embed(xs):
        for x in xs:
            vec.setdefault(x, np.random.default_rng(abs(hash(x)) % 2**32).normal(size=32))
        return np.array([vec[x] for x in xs])

    pools = {("run", ph): p.strict_token_blocks(texts[a:b], enc) for ph, (a, b) in p.phase_slices(90).items()}
    assert {ph: B.token_blocks(texts[a:b], enc.ours) for ph, (a, b) in B.phase_slices(90).items()} == \
        {ph: q for (_, ph), q in pools.items()}
    for q in pools.values():
        embed(q)
    want = v.score_block_pools(pools, pd.DataFrame([{"unit_id": "run", "family": "f"}]), vec).iloc[0]
    got = B.equal_token_vendi("run", texts, enc.ours, embed)
    for k in ("early", "middle", "late", "late_minus_early"):
        assert got[k] == pytest.approx(want[k], abs=1e-12)


def test_contrast_needs_both_gaps():
    up, zero = R.welch([.5, .52, .48, .51], [.1, .12, .09, .1]), R.welch([.1, .11, .1, .1], [.1, .1, .11, .1])
    down = R.welch([.1, .12, .09, .1], [.5, .52, .48, .51])
    assert R.label_contrast(up, up) == R.DIFFERS_LESS
    assert R.label_contrast(down, down) == R.DIFFERS_MORE
    assert R.label_contrast(up, zero) == R.UNCLEAR == R.label_contrast(up, down)
    assert R.label_contrast(zero, zero) == R.SAME


def test_welch_interval_known_value():
    w = R.welch([1, 2, 3, 4], [2, 3, 4, 5], 0.95)        # df 6, t 2.4469, se 0.9129
    assert (w["low"], w["high"]) == (pytest.approx(-3.2337, abs=1e-3), pytest.approx(1.2337, abs=1e-3))
