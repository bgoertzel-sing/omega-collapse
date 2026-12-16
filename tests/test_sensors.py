"""D2 need sensors (order t-2026-12-16-omega-collapse-sensor-replay): known-answer and structural checks."""
import pathlib
import re

import numpy as np

from omega_collapse.memgoal.sensors import NEEDS, NeedSensors, SensorParams, drift_step

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _u(*xs):
    v = np.zeros(8, dtype=np.float32)
    for i, x in enumerate(xs):
        v[i] = x
    return v / np.linalg.norm(v)


def test_drift_rises_without_outcome_and_falls_with_it():
    assert drift_step(0.5, 0.0, 0.1, 0.3) > 0.5
    assert drift_step(0.5, 1.0, 0.1, 0.3) < 0.5
    lv = 0.5
    for _ in range(200):
        lv = drift_step(lv, 1.0, 0.1, 0.3)
    assert abs(lv - 0.1 / 0.4) < 1e-6          # equilibrium rate / (rate + gain*sat)
    assert drift_step(1.0, 0.0, 0.1, 0.3) == 1.0 and drift_step(0.0, 1.0, 0.1, 0.3) >= 0.0


def test_novelty_repeat_is_lower_than_new_region():
    b = NeedSensors(_u(1))
    b.observe_turn("a", _u(0, 1))
    rep = b.observe_turn("b", _u(0, 1))["sat"][0]
    new = b.observe_turn("c", _u(0, 0, 1))["sat"][0]
    assert new > rep


def test_coherence_on_topic_beats_off_topic():
    on = NeedSensors(_u(1)).observe_turn("a", _u(1, 0.2))["sat"][1]
    off = NeedSensors(_u(1)).observe_turn("a", _u(0, 0, 1))["sat"][1]
    assert on > off


def test_uptake_window_is_others_turns_between_own_moves():
    b = NeedSensors(_u(1))
    b.observe_turn("a", _u(0, 1))
    b.observe_turn("b", _u(0, 1, 0.1))          # builds on a's move
    hi = b.observe_turn("a", _u(0, 0, 0, 1))["sat"][2]
    c = NeedSensors(_u(1))
    c.observe_turn("a", _u(0, 1))
    c.observe_turn("b", _u(0, 0, 0, 0, 1))      # ignores it
    lo = c.observe_turn("a", _u(0, 0, 0, 1))["sat"][2]
    assert hi > lo


def test_closure_open_question_ages_and_answer_closes_it():
    p = SensorParams(age_scale=2.0, clo_lo=0.0, clo_hi=1.0)
    b = NeedSensors(_u(1), p)
    q = _u(0, 0, 1)
    b.observe_turn("a", _u(1), [q])
    s1 = b.observe_turn("b", _u(0, 1))["sat"][3]
    s2 = b.observe_turn("c", _u(0, 0, 0, 1))["sat"][3]
    assert s2 < s1                               # older open question weighs more
    s3 = b.observe_turn("b", q)["sat"][3]        # another speaker answers it
    assert s3 == 1.0 and not b.s.open_atoms
    b.observe_turn("a", _u(1), [q])
    for _ in range(p.max_age + 1):
        b.observe_turn("a", _u(1, 1))            # unanswered: ages out
    assert not b.s.open_atoms


def test_levels_stay_in_unit_interval():
    rng = np.random.default_rng(0)
    b = NeedSensors(_u(1))
    for i in range(300):
        v = rng.normal(size=8).astype(np.float32)
        r = b.observe_turn("abc"[i % 3], v / np.linalg.norm(v), [v / np.linalg.norm(v)] if i % 7 == 0 else [])
        assert np.all((0 <= r["sat"]) & (r["sat"] <= 1))
        assert np.all((0 <= r["level_after"]) & (r["level_after"] <= 1))
    assert len(NEEDS) == 4


def test_sensors_do_not_touch_evaluation_metrics():
    src = (ROOT / "omega_collapse/memgoal/sensors.py").read_text()
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert not re.search(r"vendi|interval|scores|controller|judge|metric", code, re.I)


def test_novelty_and_coherence_never_summed():
    for p in [ROOT / "omega_collapse/memgoal/sensors.py", *(ROOT / "tools/sensor_replay").glob("*.py")]:
        code = re.sub(r'""".*?"""|#.*', "", p.read_text(), flags=re.S)
        assert not re.search(r"_novelty\([^)]*\)\s*\+\s*self\._coherence|nov\w*\s*\+\s*coh\w*|coh\w*\s*\+\s*nov\w*", code), p
