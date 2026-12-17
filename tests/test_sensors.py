"""D2 need sensors (order t-2026-12-16-omega-collapse-sensor-replay): known-answer and structural checks."""
import pathlib
import re

import numpy as np

from omega_collapse.memgoal.sensors import NEEDS, NeedSensors, SensorParams, drift_step

# switches off: the pre-fix sensor behaviour, which the older unit tests pin
# legacy = switches off and the pre-calibration unit maps (the defaults now carry the B-only calibrated maps)
_LEGACY = dict(novelty_atom="any", rel_window=0, closure_cap=0, open_unify=0.0,
               nov_lo=0.0, nov_hi=1.0, coh_lo=0.0, coh_hi=1.0, upt_lo=0.0, upt_hi=1.0)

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
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    b.observe_turn("a", _u(0, 1))
    rep = b.observe_turn("b", _u(0, 1))["sat"][0]
    new = b.observe_turn("c", _u(0, 0, 1))["sat"][0]
    assert new > rep


def test_coherence_on_topic_beats_off_topic():
    on = NeedSensors(_u(1), SensorParams(**_LEGACY)).observe_turn("a", _u(1, 0.2))["sat"][1]
    off = NeedSensors(_u(1), SensorParams(**_LEGACY)).observe_turn("a", _u(0, 0, 1))["sat"][1]
    assert on > off


def test_uptake_window_is_others_turns_between_own_moves():
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    b.observe_turn("a", _u(0, 1))
    b.observe_turn("b", _u(0, 1, 0.6))          # builds on a's move, adding its own new atom
    hi = b.observe_turn("a", _u(0, 0, 0, 1))["sat"][2]
    c = NeedSensors(_u(1), SensorParams(**_LEGACY))
    c.observe_turn("a", _u(0, 1))
    c.observe_turn("b", _u(0, 0, 0, 0, 1))      # ignores it
    lo = c.observe_turn("a", _u(0, 0, 0, 1))["sat"][2]
    assert hi > lo


def test_closure_open_question_ages_and_answer_closes_it():
    p = SensorParams(**_LEGACY, age_scale=2.0, clo_lo=0.0, clo_hi=1.0)
    b = NeedSensors(_u(1), p)
    q = _u(0, 0, 1)
    b.observe_turn("a", _u(1), [q])
    s1 = b.observe_turn("b", _u(0, 1))["sat"][3]
    s2 = b.observe_turn("c", _u(0, 0, 0, 1))["sat"][3]
    assert s2 < s1                               # older open question weighs more
    b.observe_turn("b", q)                       # another speaker answers it (applied after its own reading)
    assert not b.s.open_atoms
    s3 = b.observe_turn("c", _u(0, 0, 0, 1))["sat"][3]
    assert s3 == 1.0                             # credited at the next reading
    b.observe_turn("a", _u(1), [q])
    for _ in range(p.max_age + 1):
        b.observe_turn("a", _u(1, 1))            # unanswered: ages out
    assert not b.s.open_atoms


def test_levels_stay_in_unit_interval():
    rng = np.random.default_rng(0)
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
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


def test_uptake_repeating_an_existing_atom_earns_nothing():
    """Review 1 finding 1: a move that only restates an existing atom has no new atoms, so no uptake."""
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    x = _u(0, 1)
    b.observe_turn("b", x)                       # x already exists
    b.observe_turn("a", x)                       # a merely repeats it
    b.observe_turn("b", x)                       # b "builds" on it
    assert b.observe_turn("a", _u(0, 0, 0, 1))["sat"][2] == 0.0


def test_uptake_counts_only_new_atoms_of_the_move():
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    old, new = _u(0, 1), _u(0, 0, 1)
    b.observe_turn("b", old)
    b.observe_turn("a", _u(0, 1, 1), atom_vecs=[old, new])
    on_old = b.observe_turn("b", _u(0, 1, 0, 0, 0.6))   # builds on the OLD atom with its own new atom
    assert on_old["n_new_atoms"] == 1
    s_old = b.observe_turn("a", _u(0, 0, 0, 1))["sat"][2]
    c = NeedSensors(_u(1), SensorParams(**_LEGACY))
    c.observe_turn("b", old)
    c.observe_turn("a", _u(0, 1, 1), atom_vecs=[old, new])
    c.observe_turn("b", _u(0, 0, 1, 0.6))        # builds on a's new atom and adds its own (cos .857 < unify)
    s_new = c.observe_turn("a", _u(0, 0, 0, 1))["sat"][2]
    assert s_new > s_old


def test_closure_window_excludes_the_current_move():
    """Review 1 finding 2: the move being read cannot close an atom in its own outcome window."""
    p = SensorParams(**_LEGACY, age_scale=2.0, clo_lo=0.0, clo_hi=1.0)
    b = NeedSensors(_u(1), p)
    q = _u(0, 0, 1)
    b.observe_turn("b", _u(1), [q])
    b.observe_turn("c", _u(0, 0, 0, 1))          # no intervening closure
    r = b.observe_turn("a", q)                   # a's move answers q
    assert r["sat"][3] < 1.0                     # not credited to this reading
    assert not b.s.open_atoms                    # but q is closed afterwards


def test_max_pegged_rounds_known_answer():
    """PROPOSAL s4.3: longest stretch (rounds) one speaker's need stays > 0.9 or < 0.1 over consecutive own moves."""
    from tools.sensor_replay.calibrate import max_pegged_rounds
    run = {"speaker": ["a", "b", "a", "b", "a", "b"], "round": [1, 1, 2, 2, 3, 3]}
    lv = np.full((6, 4), 0.5)
    lv[[0, 2, 4], 0] = 0.95            # a: Novelty > 0.9 on rounds 1-3 -> span 3
    lv[[1], 1] = 0.05                  # b: Coherence < 0.1 on round 1 only -> span 1
    lv[[0, 4], 2] = 0.95               # a: broken by round 2 -> span 1
    mp = max_pegged_rounds(run, lv)
    assert mp["hi"] == [3, 0, 1, 0] and mp["lo"] == [0, 1, 0, 0]


def test_uptake_respondent_exact_repeat_earns_nothing():
    """Review 2 finding 3 (PROPOSAL s3.2): respondents must add their own new atoms; an exact repeat is 0."""
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    n = _u(0, 0, 1)
    b.observe_turn("a", n)                       # a adds a new atom
    r = b.observe_turn("b", n)                   # b repeats it verbatim
    assert r["n_new_atoms"] == 0
    assert b.observe_turn("a", _u(0, 0, 0, 1))["sat"][2] == 0.0


def test_novelty_reads_sentence_atoms_not_the_whole_turn():
    """Review 2 finding 1: Novelty counts new agenda (sentence) atoms, not a new whole-turn vector."""
    old = _u(0, 1)
    turn = _u(0, 0, 0, 0, 0, 1)                  # whole-turn vector unlike anything before
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    b.observe_turn("b", old)
    s_old = b.observe_turn("a", turn, atom_vecs=[old])["sat"][0]          # its only atom restates old
    c = NeedSensors(_u(1), SensorParams(**_LEGACY))
    c.observe_turn("b", old)
    s_new = c.observe_turn("a", turn, atom_vecs=[_u(0, 0, 1)])["sat"][0]  # same turn vector, a new atom
    assert s_new > s_old


def test_drift_applies_to_every_agent_each_turn():
    """Review 2 finding 2: deficits rise each turn for all agents, not only the speaker."""
    b = NeedSensors(_u(1), SensorParams(**_LEGACY))
    b.observe_turn("a", _u(1, 0.2))
    a_before = b.levels["a"].copy()
    b.observe_turn("b", _u(0, 1))
    assert np.all(b.levels["a"] > a_before)


def test_uptake_outcome_enters_the_level_of_the_next_own_move():
    """Review 3 finding 2: the response window closes before the speaker's next move, so its Uptake outcome must
    change the level that decides that move (level_before), not only level_after."""
    def run(reply):
        b = NeedSensors(_u(1), SensorParams(**_LEGACY))
        b.observe_turn("a", _u(0, 0, 1))            # a adds a new atom
        b.observe_turn("b", reply)                  # b builds on it, or ignores it
        return b.observe_turn("a", _u(0, 0, 0, 0, 0, 0, 1))
    built = run(_u(0, 0, 1, 0.6))                   # cos .857 < unify_cos: a new atom close to a's
    ignored = run(_u(0, 0, 0, 0, 1))
    assert built["sat"][2] > ignored["sat"][2]
    assert built["level_before"][2] < ignored["level_before"][2]


# --- sensor-fix switches (order t-2026-12-17-omega-collapse-sensor-fix); each is off by default ---

def test_sensor_fix_defaults_and_legacy_off():
    p = SensorParams()   # defaults chosen by the B-only calibration (results/sensor_calib)
    assert p.novelty_atom == "share" and p.rel_window == 30 and p.closure_cap == 6 and p.open_unify == 0.80
    q = SensorParams(**_LEGACY)
    assert q.novelty_atom == "any" and q.rel_window == 0 and q.closure_cap == 0 and q.open_unify == 0.0


def test_novelty_atom_share_is_graded_not_saturating():
    def nov(mode):
        b = NeedSensors(_u(1), SensorParams(**{**_LEGACY, "novelty_atom": mode}))
        b.observe_turn("a", _u(1), atom_vecs=[_u(0, 1)])
        # one new atom out of four: "any" counts the turn as fully novel, "share" as 1/4
        return b.observe_turn("a", _u(1), atom_vecs=[_u(0, 0, 1), _u(0, 1), _u(0, 1), _u(0, 1)])["sat"][0]
    assert nov("share") < nov("any")


def test_rel_window_reads_raw_relative_to_recent_median():
    b = NeedSensors(_u(1), SensorParams(**{**_LEGACY, "rel_window": 5}))
    first = b._relative(1, 0.9)
    assert first == 0.0                                  # no history: neutral
    for _ in range(5):
        b._relative(1, 0.2)
    assert abs(b._relative(1, 0.9) - 0.7) < 1e-9          # 0.9 minus median 0.2
    assert NeedSensors(_u(1), SensorParams(**_LEGACY))._relative(1, 0.9) == 0.9    # off: unchanged


def test_closure_cap_drops_old_open_atoms_from_the_mass():
    def clo(cap):
        b = NeedSensors(_u(1), SensorParams(**{**_LEGACY, "age_scale": 2.0, "clo_lo": 0.0, "clo_hi": 1.0, "closure_cap": cap}))
        b.observe_turn("a", _u(1), [_u(0, 0, 1)])
        for _ in range(4):
            b.observe_turn("a", _u(1, 1))
        return b._closure(len(b.turns))
    assert clo(0) == 0.0                                 # one unanswered atom aged past age_scale: closure 0
    assert clo(3) == 1.0                                 # capped at 3 turns: it weighs nothing


def test_open_unify_does_not_re_add_a_restated_open_atom():
    q = _u(0, 0, 1)
    restated = _u(0, 0, 1, 0.1)                          # cos ~.995 to q
    other = _u(0, 0, 0, 0, 1)
    off = NeedSensors(_u(1), SensorParams(**_LEGACY))
    on = NeedSensors(_u(1), SensorParams(**{**_LEGACY, "open_unify": 0.9}))
    for b in (off, on):
        b.observe_turn("a", _u(1), [q])
        b.observe_turn("a", _u(1), [restated, other])
    assert len(off.s.open_atoms) == 3
    assert len(on.s.open_atoms) == 2                     # restatement skipped, the distinct one kept


def test_default_params_equal_committed_calibration():
    """sensor-fix review 1: the defaults must be one consistent set (switches and maps) = thresholds.json params."""
    import dataclasses, json
    P = json.loads((ROOT / "results/sensor_calib/thresholds.json").read_text())["params"]
    d = dataclasses.asdict(SensorParams())
    for k, v in P.items():
        assert (list(d[k]) if isinstance(d[k], tuple) else d[k]) == v, k
