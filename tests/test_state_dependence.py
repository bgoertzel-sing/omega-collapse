"""Tests for results/state_dependence (synthetic data only)."""
import importlib.util
import os
import sys

import numpy as np
import pytest

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "state_dependence")


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(D, name))
    m = importlib.util.module_from_spec(spec)
    sys.modules[alias] = m
    spec.loader.exec_module(m)
    return m


C = _load("core.py", "core")
R = _load("run.py", "state_dependence_run")


def fake_runs(seed=0, n=150, state_effect=0.0, time_effect=0.0):
    rng = np.random.default_rng(seed)
    w = np.array([1.5, -1.5, 0.5, -0.5, 1.0, -1.0])
    runs = []
    for f in range(1, 7):
        for _ in range(2):
            adm = rng.random((n, 6)) < 0.9
            adm[:, :2] = True
            kind = np.where(adm, rng.random((n, 6)), -1).argmax(1)
            t = np.c_[np.arange(n) / n, rng.integers(0, 21, n)].astype(float)
            s = rng.normal(size=(n, 3))
            y = rng.normal(size=n) + state_effect * w[kind] * s[:, 0] + time_effect * w[kind] * (t[:, 0] - 0.5)
            runs.append({"fold": f, "kind": kind, "adm": adm, "t": t, "s": s, "y": C.zscore(y)})
    return C.scaled(runs)


def unit(n, d=8, seed=0):
    E = np.random.default_rng(seed).normal(size=(n, d))
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def test_state_uses_only_the_ten_utterances_before_the_turn():
    E, topic = unit(40), unit(1, seed=9)[0]
    base = C.state_features(E, topic, 25)
    later = E.copy()
    later[25:] = unit(15, seed=5)                       # the turn itself and everything after it
    assert C.state_features(later, topic, 25) == base
    assert C.state_features(later, topic, 25, C.novelty(later)) == pytest.approx(base)
    before = E.copy()
    before[24] = unit(1, seed=6)[0]
    assert C.state_features(before, topic, 25) != base
    assert C.state_features(E, topic, 9) is None and C.state_features(E, topic, 10) is not None


def test_state_values_by_hand():
    E, topic = unit(30), unit(1, seed=9)[0]
    s1, s2, s3 = C.state_features(E, topic, 20)
    assert s1 == pytest.approx(np.mean([1 - max(E[j] @ E[i] for j in range(i)) for i in range(10, 20)]))
    assert s2 == pytest.approx(np.mean([E[i] @ topic for i in range(10, 20)]))
    assert s3 == pytest.approx(np.mean([E[i] @ E[j] for i in range(10, 20) for j in range(i + 1, 20)]))


def test_since_recall():
    moves = [(1, "predict"), (2, "far_recall"), (2, "predict"), (5, "revive_stale"), (6, "predict"), (40, "predict")]
    assert C.since_recall(moves) == [20, 20, 0, 3, 1, 20]


def test_gains_match_a_plain_refit_scaled_on_the_training_runs():
    runs = fake_runs(state_effect=0.3)
    got = C.Problem(runs).gains()
    for i, r in enumerate(runs):
        tr = [q for q in runs if q["fold"] != r["fold"]]
        m = {k: (np.vstack([q[k] for q in tr]).mean(0), np.vstack([q[k] for q in tr]).std(0)) for k in "ts"}

        def X(q, kind, state):
            o = np.eye(6)[kind]
            t, s = ((q[k] - m[k][0]) / m[k][1] for k in "ts")
            cols = [o, o * t[:, [0]], o * t[:, [1]]]
            cols += [o * s[:, [j]] for j in range(3)] if state else [s]
            return np.hstack(cols)
        pred = {}
        for state in (False, True):
            b = np.linalg.lstsq(np.vstack([X(q, q["kind"], state) for q in tr]),
                                np.concatenate([q["y"] for q in tr]), rcond=None)[0]
            pred[state] = np.stack([X(r, np.full(len(r["y"]), k), state) @ b for k in range(6)], 1)
        v = {}
        for state in (False, True):
            tot = 0.0
            for n in range(len(r["y"])):
                a = max(np.flatnonzero(r["adm"][n]), key=lambda k: pred[state][n, k])
                tot += pred[False][n, a]
                if a == r["kind"][n]:
                    tot += (r["y"][n] - pred[False][n, a]) * r["adm"][n].sum()
            v[state] = tot / len(r["y"])
        assert got[i] == pytest.approx(v[True] - v[False], abs=1e-9)


def test_left_out_round_does_not_reach_its_own_models():
    runs = fake_runs()
    pr = C.Problem(runs)
    Y = [r["y"].copy() for r in runs]
    base = pr.gains(Y=Y)
    Y[0] = -Y[0]                                        # dev 1: other rounds change, dev 1's partner run doesn't
    new = pr.gains(Y=Y)
    assert new[1] == pytest.approx(base[1], abs=1e-12)
    assert not np.allclose(new[2:], base[2:])


def test_state_effect_is_found_and_a_timetable_effect_is_not():
    rng = np.random.default_rng(1)
    yes = C.test_state(C.Problem(fake_runs(state_effect=0.5)), rng, 60)
    assert yes["verdict"] == "YES" and yes["G"] > 0.2
    timed = C.test_state(C.Problem(fake_runs(time_effect=3.0)), rng, 60)
    assert timed["verdict"] == "NO" and abs(timed["G"]) < 0.05


def test_shift_is_a_circle_of_at_least_twenty():
    rng = np.random.default_rng(0)
    s = np.arange(90.0).reshape(30, 3)
    with pytest.raises(ValueError):
        C.shift_states([s], rng)
    s = np.arange(300.0).reshape(100, 3)
    offs = set()
    for _ in range(600):
        q = C.shift_states([s], rng)[0]
        k = int(np.flatnonzero(q[:, 0] == 0)[0])
        assert np.array_equal(q, np.roll(s, k, axis=0))
        offs.add(k)
    assert min(offs) == 20 and max(offs) == 80


def test_verdict_needs_all_three():
    assert C.verdict(0.05, 0.049, 8) == "YES"
    assert C.verdict(0.049, 0.01, 12) == C.verdict(0.1, 0.05, 12) == C.verdict(0.1, 0.01, 7) == "NO"


def test_planted_gain_is_the_size_asked_for():
    pr = C.Problem(fake_runs())
    rng = np.random.default_rng(3)
    S = C.shift_states([r["s"] for r in pr.runs], rng)
    w = C.random_weights(rng)
    amps = [C.plant(pr, S, w, g)[1] for g in (0.05, 0.10, 0.20)]
    assert 0 < amps[0] < amps[1] < amps[2]
    Y, a = C.plant(pr, S, w, 0.10)
    for y, r, s in zip(Y, pr.runs, S):
        assert np.allclose(y - r["y"], a * w[r["kind"]] * s[:, 0])


def test_combined_outcome_is_scaled():
    y = C.combine(*np.random.default_rng(0).normal(size=(3, 50)))
    assert y.mean() == pytest.approx(0, abs=1e-12) and y.std() == pytest.approx(1)


def test_build_run_drops_turns_and_checks_the_log():
    names = ["A", "B", "C"]
    recs = [{"round": 1 + i // 3, "speaker": names[i % 3], "text": "x", "move": {"kind": "FarRecall" if i % 2 else "Predict"}}
            for i in range(45)]
    log = [{"round": r["round"], "agent": r["speaker"], "kind": R.snake(r["move"]["kind"]), "admissible": C.KINDS}
           for r in recs]
    log[20]["admissible"] = None
    run, every = R.build_run(recs, log, unit(45), unit(1, seed=9)[0])
    assert len(every) == 45
    assert len(run["y"]) == 45 - 10 - 3 - 1             # first ten, last round (no uptake), no admissible list
    log[3]["agent"] = "Z"
    with pytest.raises(SystemExit):
        R.build_run(recs, log, unit(45), unit(1, seed=9)[0])
