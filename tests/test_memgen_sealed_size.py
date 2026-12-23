"""tools/memgen/sealed_size.py: fixed seed reproduces, the independent case matches the binomial, the intercept gives
the stated mean rate, and a group under 20 callbacks cannot pass (docs/MEMGEN_SEALED_SIZE.md)."""
import math

import numpy as np

from tools.memgen import sealed_size as ss


def binom_tail(n, p, k):
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def test_same_seed_same_numbers():
    a = ss.group_pass_b(np.random.default_rng(ss.SEED), 3, 4, 8, 0.45, ss.SCENARIOS_B["strong"], 2000)
    b = ss.group_pass_b(np.random.default_rng(ss.SEED), 3, 4, 8, 0.45, ss.SCENARIOS_B["strong"], 2000)
    assert a == b


def test_independent_case_is_binomial():
    rng = np.random.default_rng(1)
    pp, total = ss.group_pass_b(rng, 3, 2, 8, 0.40, ss.SCENARIOS_B["independent"], 40000)
    assert total == 32
    assert abs(pp - binom_tail(32, 0.40, 16)) < 0.01


def test_intercept_gives_the_mean_rate():
    x, w = np.polynomial.hermite_e.hermegauss(80)
    w = w / w.sum()
    for sds in ss.SCENARIOS_B.values():
        s = math.sqrt(sum(v * v for v in sds))
        for p in (0.3, 0.5, 0.7):
            mu = ss.mu_for(p, s)
            assert abs(float((w * ss.expit(mu + s * x)).sum()) - p) < 1e-6


def test_pilot_inside_the_sizing_ranges():
    # the pilot's measured rates (hive record, t-2026-12-23-omega-collapse-memgen-pilot) leave the sizing unchanged
    chk = ss.pilot_check()
    assert set(chk["groups"]) == {"2", "5"}
    for g in chk["groups"].values():
        assert g["inside_dev6_records_range"] and g["inside_dev6_calls_range"] and g["inside_3_10_s"]
    assert chk["groups"]["2"]["records_per_round"] == 2.2 and chk["groups"]["5"]["records_per_round"] == 7.0
    assert abs(ss.pilot_sec_per_call() - 2568 / 368) < 1e-12


def test_fewer_than_20_callbacks_cannot_pass():
    pp, total = ss.group_pass_b(np.random.default_rng(0), 2, 2, 8, 0.99, ss.SCENARIOS_B["independent"], 100)
    assert total == 16 and pp == 0.0
