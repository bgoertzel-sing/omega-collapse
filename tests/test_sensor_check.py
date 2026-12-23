"""F1 marks and verdict on made-up data only (docs/SENSOR_CHECK_PLAN.md)."""
import random

import pytest

from tools.sensor_check import judge as j

KINDS = ["DevelopNeglected", "ConnectClusters", "Predict", "Objection", "ReviveStale", "FarRecall"]


def made_up(need, level, twin=None, runs=j.RUNS, turns=300, seed=0, allowed=lambda x: KINDS):
    """level(rng, kind, x, k) -> next level; twin: the same for the twin, default a noisy level blind to the kind."""
    out = []
    for run in range(runs):
        rng = random.Random(f"{seed}-{run}-{need}")
        x = tx = 0.5
        for k in range(turns):
            kind = rng.choice(allowed(x))
            y = level(rng, kind, x, k)
            ty = twin(rng, kind, tx, k) if twin else blind(rng, kind, tx, k)
            out.append({"run": f"r{run}", "agent": "A", "round": k, "kind": kind, "allowed": allowed(x), "need": need,
                        "before": x, "after": y, "twin_before": tx, "twin_after": ty})
            x, tx = y, ty
    return out


def clip(x):
    return min(0.99, max(0.01, x))


def blind(rng, kind, x, k):
    return clip(0.5 + 0.6 * (x - 0.5) + rng.gauss(0, 0.08))


def responds(need, size=0.15):
    return lambda rng, kind, x, k: clip(blind(rng, kind, x, k) - (size if kind == j.OWN[need] else 0))


def flips(rng, kind, x, k):
    return float(rng.random() < 0.5)


def flips_and_responds(need):
    return lambda rng, kind, x, k: 0.0 if kind == j.OWN[need] else float(rng.random() < 0.6)


def all_equal(rng, kind, x, k):
    """Every move lowers the need by 0.10; it is topped up in between, so it stays inside 0-1."""
    return clip(x - 0.10 + rng.gauss(0, 0.02)) if x > 0.2 else 0.9


def time_only(rng, kind, x, k):
    return clip(0.5 + 0.4 * ((k % 40) / 20 - 1))


def length_only(need):
    """The intended move draws longer messages and the level follows length alone: the twin moves just the same."""
    return lambda rng, kind, x, k: clip(0.7 - (0.3 if kind == j.OWN[need] else 0) + ((k * 37) % 41 - 20) / 200)


@pytest.mark.parametrize("need", j.NEEDS)
def test_gradual_and_responding_passes(need):
    r = j.judge_need(made_up(need, responds(need)), need)
    assert r["pass"], r["response"]


@pytest.mark.parametrize("need", j.NEEDS)
@pytest.mark.parametrize("level", [blind, all_equal, time_only])
def test_kind_blind_sensors_fail_on_response(need, level):
    r = j.judge_need(made_up(need, level, twin=level), need)
    assert not r["pass"] and not r["response"]["pass"]


@pytest.mark.parametrize("need", j.NEEDS)
def test_all_moves_equal_fails_even_if_the_twin_is_still(need):
    r = j.judge_need(made_up(need, all_equal, twin=lambda rng, kind, x, k: 0.5), need)
    assert not r["pass"] and not r["response"]["gap"]["pass"]


@pytest.mark.parametrize("need", j.NEEDS)
def test_flipping_sensor_fails_on_spread(need):
    rows = made_up(need, flips)
    assert 0.45 < j.mean([r["after"] for r in rows]) < 0.55
    assert not j.spread(rows)["pass"] and not j.judge_need(rows, need)["pass"]
    # even one that responds to the right move
    r = j.judge_need(made_up(need, flips_and_responds(need)), need)
    assert r["response"]["pass"] and not r["spread"]["pass"] and not r["pass"]


@pytest.mark.parametrize("need", j.NEEDS)
def test_length_only_sensor_fails_only_because_of_the_twin(need):
    f = length_only(need)
    r = j.judge_need(made_up(need, f, twin=f), need)
    assert r["spread"]["pass"] and r["response"]["own"]["pass"] and r["response"]["gap"]["pass"]
    assert not r["response"]["net"]["pass"] and not r["pass"]


def test_clear_rise_and_too_small_an_effect_fail():
    up = j.judge_need(made_up("closure", responds("closure", -0.15)), "closure")
    assert up["response"]["clear_rise"] and not up["pass"]
    small = j.judge_need(made_up("closure", responds("closure", 0.03), turns=3000), "closure")
    assert small["response"]["own"]["t"] <= -small["response"]["crit"] and not small["pass"]


def test_verdicts_end_to_end_and_refusals():
    frozen = {n: {"candidate": "x", "half": 2} for n in j.NEEDS}
    good = {n: made_up(n, responds(n)) for n in j.NEEDS}
    bad = {n: made_up(n, blind) for n in j.NEEDS}
    flat = lambda d: [r for v in d.values() for r in v]
    assert j.judge(flat(good), frozen)["verdict"] == "yes"
    assert j.judge(flat({**good, "uptake": bad["uptake"]}), frozen)["verdict"] == "partly"
    assert j.judge(flat(bad), frozen)["verdict"] == "no"
    assert j.judge(flat(good), {**frozen, "closure": None})["verdict"] == "partly"
    with pytest.raises(ValueError):
        j.judge([r for r in flat(good) if r["run"] != "r0"], frozen)


@pytest.mark.parametrize("need", j.NEEDS)
def test_a_move_only_allowed_when_its_need_is_high_does_not_pass_by_falling_back(need):
    """The level ignores the moves, but the intended one is only allowed above 0.6, so a fall follows it by itself."""
    level = lambda rng, kind, x, k: clip(0.5 + rng.gauss(0, 0.12))
    rows = made_up(need, level, turns=1500, allowed=lambda x: [k for k in KINDS if k != j.OWN[need] or x > 0.6])
    r = j.response(rows, need)
    assert r["own"]["pass"] and not r["gap"]["pass"] and not r["pass"]
    # comparing with all turns instead would have passed it
    assert j.response([{**r, "allowed": KINDS} for r in rows], need)["pass"]
