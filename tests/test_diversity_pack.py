"""Arm P unit tests: one test per SI 2.5 rule, citing the sentence it checks."""
from types import SimpleNamespace

import numpy as np
import pytest

from omega_harness import diversity_pack as dp

CFG = SimpleNamespace(B_MAX=1000, T_OVERHEAD_PCT=0.0)


def e(*xs):
    v = np.zeros(8); v[: len(xs)] = xs
    return v.tolist()


def basis(i):
    v = np.zeros(8); v[i] = 1.0
    return v.tolist()


def cand(i, rnd, emb, rel=0.5, typ="main_output", tok=50, used=0):
    return {"id": f"m{i}", "round": rnd, "emb": emb, "rel": rel, "type": typ,
            "tokens_est": tok, "used_count": used, "content": "x"}


def test_layer_boundaries():
    # [SI 2.5 para 3] near delta<=4, mid 5..15, far >=16
    assert [dp.layer_of(d) for d in (1, 4, 5, 15, 16, 40)] == ["near", "near", "mid", "mid", "far", "far"]


def test_layer_shares():
    # [SI 2.5 para 3] 45% / 30% / 25%
    assert dp.SHARES == {"near": 0.45, "mid": 0.30, "far": 0.25}


def test_dedup_093_keeps_stronger():
    # [SI 2.5 para 4] greedy near-duplicate removal, threshold 0.93, stronger rerank score wins
    a = cand(1, 5, e(1, 0.01), rel=0.9)
    b = cand(2, 6, e(1, 0.0), rel=0.4)       # cos ~ 0.99995 with a
    c = cand(3, 7, e(1, 0.5), rel=0.3)       # cos ~ 0.894 < 0.93 -> kept
    kept = [x["id"] for x in dp.dedup([b, a, c], cur_round=10)]
    assert kept == ["m1", "m3"]


def test_maxsim_080_filter():
    # [SI 2.5 para 4] exclude candidates with max cosine > 0.80 to the already-selected set
    p = dp.DiversityPacker()
    a = cand(1, 2, e(1, 0), rel=0.9)
    b = cand(2, 9, e(1, 0.6), rel=0.8)       # cos ~0.857 > 0.80, < 0.93 (survives dedup)
    c = cand(3, 15, basis(2), rel=0.1)
    out = p.pack_context("A", 20, [a, b, c], CFG, None)
    assert "m1" in out["selected_ids"] and "m2" not in out["selected_ids"]
    assert "m3" in out["selected_ids"]


def test_one_item_per_historical_round():
    # [SI 2.5 para 3] at most one item from any historical round (mid/far)
    p = dp.DiversityPacker()
    cs = [cand(1, 5, basis(0), typ="main_output"), cand(2, 5, basis(1), typ="reaction_output")]
    out = p.pack_context("A", 20, cs, CFG, None)   # delta 15 -> mid
    assert len(out["selected_ids"]) == 1


def test_near_layer_two_complementary_same_round():
    # [SI 2.5 para 3] relaxed only in near layer: up to two complementary (different type) items
    p = dp.DiversityPacker()
    cs = [cand(1, 18, basis(0), typ="main_output"), cand(2, 18, basis(1), typ="reaction_output"),
          cand(3, 18, basis(2), typ="incoming_msg"), cand(4, 18, basis(3), typ="main_output")]
    out = p.pack_context("A", 20, cs, CFG, None)
    types = sorted(c["type"] for c in out["selected"])
    assert len(types) == 2 and len(set(types)) == 2


def test_quota_respected():
    # [SI 2.5 para 3] near layer capped at 45% of the retrieval budget (no backfill into near, I4)
    p = dp.DiversityPacker()
    cs = [cand(i, 20 - i, basis(i), tok=200) for i in range(1, 5)]   # deltas 1..4: all near, 4 x 200
    out = p.pack_context("A", 20, cs, CFG, None)
    assert out["stats"]["time_layers"]["near"] == 2                  # 2 x 200 <= 450 < 3 x 200
    assert out["stats"]["pack_tokens"] <= 450


def test_cooldown_after_two_consecutive_rounds():
    # [SI 2.5 para 5] selected in two successive rounds -> ineligible for the next two rounds
    p = dp.DiversityPacker()
    mk = lambda: [cand(1, 2, basis(0), rel=0.9), cand(2, 3, basis(1), rel=0.1)]
    picks = [set(p.pack_context("A", r, mk(), CFG, None)["selected_ids"]) for r in (20, 21, 22, 23, 24)]
    assert "m1" in picks[0] and "m1" in picks[1]
    assert "m1" not in picks[2] and "m1" not in picks[3]
    assert "m1" in picks[4]


def test_farthest_first_clusters_separates():
    # [SI 2.5 para 6] farthest-first seeds + 2 Lloyd rounds on normalized embeddings
    embs = np.array([e(1, 0.05), e(1, -0.05), e(0, 0, 1, 0.05), e(0, 0, 1, -0.05)])
    lab = dp.farthest_first_clusters(embs, 2)
    assert lab[0] == lab[1] and lab[2] == lab[3] and lab[0] != lab[2]
    assert dp.LLOYD_ITERS == 2


def test_one_representative_per_cluster_first():
    # [SI 2.5 para 6] stage 1 picks a representative per topic cluster before backfill
    p = dp.DiversityPacker()
    cs = [cand(1, 2, e(1, 0.3), rel=0.9), cand(2, 8, e(1, 0.2), rel=0.8),
          cand(3, 3, basis(4), rel=0.05)]   # low-relevance, distinct topic
    out = p.pack_context("A", 30, cs, CFG, None)
    assert "m3" in out["selected_ids"]


def test_budget_never_exceeded():
    # [SI 2.5] total pack within T_RETR = B_MAX * (1 - T_OVERHEAD_PCT) (I5)
    p = dp.DiversityPacker()
    rng = np.random.default_rng(0)
    cs = [cand(i, int(rng.integers(1, 60)), rng.normal(size=8).tolist(), rel=float(rng.random()),
               tok=int(rng.integers(20, 300))) for i in range(60)]
    cfg = SimpleNamespace(B_MAX=800, T_OVERHEAD_PCT=0.15)
    out = p.pack_context("A", 61, cs, cfg, None)
    assert out["stats"]["pack_tokens"] <= int(800 * 0.85)
    assert all("emb" not in c for c in out["selected"])


def test_missing_embeddings_without_lookup_raises():
    p = dp.DiversityPacker()
    with pytest.raises(RuntimeError):
        p.pack_context("A", 5, [{"id": "x", "round": 1, "rel": 1, "tokens_est": 5}], CFG, None)


def test_cooldown_streak_counts_rounds_with_same_round_reaction_call():
    # [SI 2.5 para 5] "selected in two successive rounds": a round's picks are the union of its main
    # and reaction calls (S1 fix 2c). Round 20 main picks m1, a round-20 reaction call picks only m2,
    # round 21 picks m1 again -> m1 was selected in rounds 20 and 21 -> ineligible in 22 and 23.
    p = dp.DiversityPacker()
    mk = lambda: [cand(1, 2, basis(0), rel=0.9), cand(2, 3, basis(1), rel=0.1)]
    assert "m1" in p.pack_context("A", 20, mk(), CFG, None)["selected_ids"]
    assert p.pack_context("A", 20, [cand(2, 3, basis(1), rel=0.1)], CFG, None)["selected_ids"] == ["m2"]
    assert "m1" in p.pack_context("A", 21, mk(), CFG, None)["selected_ids"]
    assert "m1" not in p.pack_context("A", 22, mk(), CFG, None)["selected_ids"]
    assert "m1" not in p.pack_context("A", 23, mk(), CFG, None)["selected_ids"]
    assert "m1" in p.pack_context("A", 24, mk(), CFG, None)["selected_ids"]


def test_same_round_repeat_is_not_a_streak():
    # Two calls in ONE round are one selection round, not two successive rounds.
    p = dp.DiversityPacker()
    mk = lambda: [cand(1, 2, basis(0), rel=0.9), cand(2, 3, basis(1), rel=0.1)]
    for _ in range(3):
        assert "m1" in p.pack_context("A", 30, mk(), CFG, None)["selected_ids"]
    assert "m1" in p.pack_context("A", 31, mk(), CFG, None)["selected_ids"]  # 2nd round of streak
    assert "m1" not in p.pack_context("A", 32, mk(), CFG, None)["selected_ids"]


def test_cooldown_starts_next_round_not_rest_of_current():
    # "ineligible for the next two rounds": a reaction call later in the round that completes the streak
    # may still use the item.
    p = dp.DiversityPacker()
    mk = lambda: [cand(1, 2, basis(0), rel=0.9), cand(2, 3, basis(1), rel=0.1)]
    p.pack_context("A", 40, mk(), CFG, None)
    p.pack_context("A", 41, mk(), CFG, None)
    assert "m1" in p.pack_context("A", 41, mk(), CFG, None)["selected_ids"]
