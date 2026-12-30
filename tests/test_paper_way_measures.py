import itertools
import random

import numpy as np
import pytest

from omega_collapse.paper_way import measures as M


def talk(seed, rounds=80, per_round=4):
    g = random.Random(seed)
    return [{"round": r, "speaker": "ABC"[(r + j) % 3], "text": " ".join(f"w{g.choice('abcdefgh')}{g.choice('klmnop')}"
             for _ in range(g.randint(5, 40)))} for r in range(1, rounds + 1) for j in range(per_round + (seed + r) % 2)]


def test_views_are_exactly_equal():
    eq = M.equal_utterance({"x": talk(1), "y": talk(2)})
    ln = M.equal_length(eq)
    assert len({len(ix) for r in eq.values() for ix in M.by_window(r).values()}) == 1
    assert len({sum(M.words(r[i]) for i in ix) for r in ln.values() for ix in M.by_window(r).values()}) == 1
    assert all(a["text"].startswith(b["text"]) for n in eq for a, b in zip(eq[n], ln[n]))


def test_expected_nearest_matches_all_subsets():
    s = np.random.default_rng(0).random(8)
    for k in (1, 3, 8):
        assert M.expected_nearest(s, k) == pytest.approx(np.mean([max(c) for c in itertools.combinations(s, k)]))


def test_fixed_pool_does_not_shrink_with_more_history():
    recs = M.equal_utterance({"x": talk(1)})["x"]
    E = np.random.default_rng(1).normal(size=(len(recs), 16))
    d = M.nearest_earlier(recs, E / np.linalg.norm(E, axis=1, keepdims=True))
    assert d["nearest_raw"][-1] < d["nearest_raw"][1] - 0.05
    assert abs(d["nearest_fixed_pool"][-1] - d["nearest_fixed_pool"][1]) < 0.04


def test_uptake_needs_another_speaker():
    recs = [{"round": r, "speaker": s, "text": t} for r, s, t in
            [(1, "A", "tulip fern"), (2, "A", "fern"), (3, "B", "tulip"), (15, "C", "moss")]]
    u = M.uptake(recs)
    assert u["taken_up"][0] == 0.5 and np.isnan(u["taken_up"][1])
