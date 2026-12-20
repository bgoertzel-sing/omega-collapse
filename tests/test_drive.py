"""D2 adapter (omega_harness/drive.py) and its GoalChainer v2 domain (gc_domain/omega_d2.metta).

Reference-core tests always run. The v2 cores need the pop-os runtime (GC_V2_PYTHON or the default
path); without it those tests are skipped, never faked."""
import os
import re

import pytest

from omega_harness import drive
from omega_harness.drive import Drive, KINDS, make_core

V2_OK = os.path.exists(os.environ.get("GC_V2_PYTHON", drive.DEFAULT_V2_PYTHON))
LOW = {"novelty": 0.1, "coherence": 0.1, "uptake": 0.1, "closure": 0.1}


def ref(rate=0.0, seed=0, agent="a0"):
    return Drive.from_config(agent, {"core": "reference", "explore_rate": rate, "seed": seed})


# ---------------------------------------------------------------- U1: same menu as arm R
def test_domain_kinds_are_the_moves_menu():
    from omega_collapse.memgoal.moves import MENU
    dom = drive.parse_domain()
    assert set(drive.KIND_IDS) == set(MENU) and len(MENU) == 6
    assert dom["actions"] == [drive.KIND_IDS[m] for m in MENU]


def test_domain_declarations():
    dom = drive.parse_domain()
    text = dom["text"]
    assert len(re.findall(r"^\(gc-goal ", text, re.M)) == 4
    assert set(dom["needs"]) == set(drive.NEEDS)
    for n in drive.NEEDS:  # one need per goal, each with band and drive
        assert dom["needs"][n]["band"] == (0.0, 0.4) and dom["needs"][n]["drive"] == 2.0
    assert len(set(re.findall(r"^\(gc-need \S+ (\S+) ", text, re.M))) == 4
    for k in KINDS:
        assert set(dom["prior"][k]) == set(drive.NEEDS)
    for k in KINDS:
        assert re.search(rf"^\(always \S+ \(signal dead_end_{k}\) \(forbidden \(do {k}\)\)\)", text, re.M)
    assert re.search(r"^\(always \S+ \(signal objection_target_own\) \(forbidden \(do objection\)\)\)", text, re.M)


# ---------------------------------------------------------------- dispositions (reference core)
def test_propose():
    # coherence: connect_clusters has the only -0.15 prior, so v2 has a unique proposal
    d = ref()
    d.observe({**LOW, "coherence": 0.9})
    r = d.review()
    assert (r.disposition, r.kind, r.move, r.chosen_by) == ("propose", "connect_clusters", "ConnectClusters", "v2")


def test_propose_unique():
    d = ref()
    d.observe({**LOW, "closure": 0.9})
    r = d.review(objection_target_own=True)
    assert (r.disposition, r.kind, r.move, r.chosen_by) == ("propose", "revive_stale", "ReviveStale", "v2")


def test_hold_when_all_in_band():
    d = ref(rate=1.0)  # exploration never applies to hold
    d.observe(LOW)
    r = d.review()
    assert (r.disposition, r.kind, r.chosen_by) == ("hold", None, None)


def test_escalate_picks_seeded_among_contested():
    picks = []
    for seed in range(40):
        d = ref(seed=seed)
        d.observe({**LOW, "novelty": 0.9})
        r = d.review()
        assert r.disposition == "escalate" and r.chosen_by == "tie"
        assert sorted(r.contested) == ["develop_neglected", "far_recall"] and r.kind in r.contested
        picks.append(r.kind)
    assert set(picks) == {"develop_neglected", "far_recall"}
    again = []
    for seed in range(40):
        d = ref(seed=seed)
        d.observe({**LOW, "novelty": 0.9})
        again.append(d.review().kind)
    assert again == picks


def test_blocked_when_every_kind_dead_ends():
    d = ref(rate=1.0)
    d.observe({**LOW, "novelty": 0.9})
    r = d.review(dead_ends=KINDS)
    assert (r.disposition, r.kind) == ("blocked", None)
    assert sorted(r.forbidden) == sorted(KINDS)


# ---------------------------------------------------------------- norms
def test_dead_end_veto():
    d = ref(rate=1.0, seed=3)
    for _ in range(50):
        d.observe({**LOW, "novelty": 0.9})
        r = d.review(dead_ends=("DevelopNeglected", "far_recall"))
        assert {"develop_neglected", "far_recall"} <= set(r.forbidden)
        assert r.kind not in ("develop_neglected", "far_recall")


def test_no_objection_against_own_proposal():
    d = ref(rate=1.0, seed=5)
    for _ in range(50):
        d.observe({**LOW, "closure": 0.9})
        r = d.review(objection_target_own=True)
        assert "objection" in r.forbidden and r.kind != "objection"


# ---------------------------------------------------------------- exploration
def _explored(seed, rate, n=2000):
    d = ref(rate=rate, seed=seed)
    out = []
    for _ in range(n):
        d.observe({**LOW, "closure": 0.9})
        r = d.review(objection_target_own=True)
        out.append((r.chosen_by, r.kind))
    return out


def test_exploration_rate_seeded_and_reproducible():
    a = _explored(7, 0.1)
    assert a == _explored(7, 0.1)
    assert a != _explored(8, 0.1)
    share = sum(c == "explore" for c, _ in a) / len(a)
    assert 0.08 <= share <= 0.12
    for c, k in a:
        if c == "explore":  # a random admissible kind v2 did not propose
            assert k not in ("revive_stale", "objection")
        else:
            assert (c, k) == ("v2", "revive_stale")
    assert all(c == "v2" for c, _ in _explored(7, 0.0, 300))


def test_exploration_on_fully_contested_escalate():
    # review 1 finding 2: every admissible kind contested (levels unobserved -> escalate on all 6)
    seen = set()
    for seed in range(30):
        d = ref(rate=1.0, seed=seed)
        r = d.review()
        assert r.disposition == "escalate" and sorted(r.contested) == sorted(KINDS)
        assert r.chosen_by == "explore" and r.kind in r.admissible
        seen.add(r.kind)
    assert len(seen) >= 4
    # at the default rate, the explored share on fully contested escalates is about 10%
    d = ref(rate=0.1, seed=1)
    out = [d.review().chosen_by for _ in range(2000)]
    assert set(out) == {"tie", "explore"}
    assert 0.08 <= out.count("explore") / len(out) <= 0.12


def test_default_explore_rate_is_ten_percent():
    assert Drive.from_config("a", {"core": "reference"}).explore_rate == 0.1


# ---------------------------------------------------------------- outcome window (section 2.3)
def test_outcome_recorded_before_next_attempt():
    d = ref()
    d.observe({**LOW, "novelty": 0.9})
    d.review()
    d.attempt("develop_neglected", "tie")
    # turns of others: several sensor readings; the latest one before the next move counts
    d.observe({"uptake": 0.3})
    d.observe({**LOW, "novelty": 0.5, "uptake": 0.2})
    assert d.status()["samples"] == {}  # buffered, not yet recorded
    d.review()
    assert d.status()["samples"] == {}  # a review never records an outcome
    d.attempt("far_recall")  # recorded just before the next attempt
    assert d.status()["samples"]["develop_neglected"] == {n: 1 for n in drive.NEEDS}
    learned = d.core.streams["a0"].means()["develop_neglected"]
    assert learned["novelty"] == pytest.approx(-0.4) and learned["uptake"] == pytest.approx(0.1)
    d.observe({**LOW, "novelty": 0.2})
    d.attempt("predict")
    assert d.status()["samples"]["far_recall"]["novelty"] == 1


def test_hold_after_attempt_records_no_outcome():
    # review 1 finding 3: in-band levels after an attempt, then a review that holds
    d = ref()
    d.observe({**LOW, "novelty": 0.9})
    d.review()
    d.attempt("develop_neglected", "tie")
    d.observe(LOW)
    r = d.review()
    assert r.disposition == "hold"
    assert d.status()["samples"] == {}
    r = d.review()  # still hold, still nothing recorded
    assert r.disposition == "hold" and d.status()["samples"] == {}
    d.observe({**LOW, "coherence": 0.9})
    r = d.review()
    assert r.disposition == "propose"  # the review sees the current levels
    assert d.status()["samples"] == {}
    d.attempt(r.kind, r.chosen_by)
    # the latest level before the next attempt counts: coherence 0.1 -> 0.9
    assert d.core.streams["a0"].means()["develop_neglected"]["coherence"] == pytest.approx(0.8)


def test_validation():
    d = ref()
    with pytest.raises(ValueError):
        d.observe({"novelty": 1.5})
    with pytest.raises(ValueError):
        d.observe({"boredom": 0.5})
    with pytest.raises(ValueError):
        d.attempt("Shout")
    with pytest.raises(KeyError):
        make_core({"core": "nope"})


# ---------------------------------------------------------------- one script, every available core
SCRIPT_CORES = ["reference"] + (["v2_native", "v2_stateless"] if V2_OK else [])


def _script(core):
    d = Drive.from_config("a0", {"core": core, "explore_rate": 0.0, "seed": 11})
    try:
        out = []
        d.observe({**LOW, "novelty": 0.9})
        r = d.review()
        out.append((r.disposition, sorted(r.contested), r.kind))
        d.attempt(r.kind, r.chosen_by)
        d.observe({**LOW, "novelty": 0.5})
        r = d.review()
        out.append((r.disposition, sorted(r.contested), r.kind))
        d.attempt(r.kind, r.chosen_by)
        d.observe({**LOW, "closure": 0.9})
        r = d.review(objection_target_own=True)
        out.append((r.disposition, r.kind, sorted(r.forbidden)))
        r = d.review(dead_ends=KINDS)
        out.append((r.disposition, r.kind))
        d.observe(LOW)
        r = d.review()
        out.append((r.disposition, r.kind))
        st = d.status()
        out.append(("samples", st["samples"]))
        assert st["core"] == core
        return out
    finally:
        d.close()


@pytest.mark.parametrize("core", SCRIPT_CORES)
def test_same_script_on_each_core(core):
    got = _script(core)
    assert [g[0] for g in got] == ["escalate", "escalate", "propose", "blocked", "hold", "samples"]
    assert got[0][1] == ["develop_neglected", "far_recall"]
    assert got[2][1] == "revive_stale" and got[2][2] == ["objection"]
    assert got == _script("reference")


@pytest.mark.skipif(not V2_OK, reason="GoalChainer v2 runtime not on this host")
def test_v2_native_reports_v2_sample_counts():
    d = Drive.from_config("a1", {"core": "v2_native", "explore_rate": 0.0})
    try:
        d.observe({**LOW, "novelty": 0.9})
        d.review()
        d.attempt("develop_neglected")
        d.observe({**LOW, "novelty": 0.4})
        d.review()
        assert d.status()["samples"] == {}  # a review records no outcome in v2 either
        d.attempt("far_recall")  # the outcome is recorded just before the next attempt
        st = d.status()
        assert st["samples"] == {"develop_neglected": {n: 1 for n in drive.NEEDS}}
        raw = d.core.status("a1", drive._ts(99))["raw"]
        assert raw["snapshot"]["domain_digest"].startswith("sha256:")
    finally:
        d.close()


# ---------------------------------------------------------------- target choice (STI + refractory cooldown)
def _agenda(stis, speaker="b", stale_q=0):
    from omega_collapse.memgoal.agenda import Agenda, Atom
    ag = Agenda()
    for i, sti in enumerate(stis):
        ag.add(Atom("Proposal", ag.new_id("Proposal"), text=f"p{i}", speaker=speaker, sti=sti))
    for i in range(stale_q):
        ag.add(Atom("OpenQuestion", ag.new_id("OpenQuestion"), text=f"q{i}", status="stale"))
    return ag


def test_target_sampled_by_sti():
    ag = _agenda([1.0, 1.0, 8.0])
    tc = drive.TargetChooser("a0", cooldown=0, seed=4)
    picks = [tc.choose("develop_neglected", ag, r)[0] for r in range(3000)]
    share = picks.count("P3") / len(picks)
    assert 0.77 <= share <= 0.83  # 8 / 10
    assert {"P1", "P2"} <= set(picks)
    tc2 = drive.TargetChooser("a0", cooldown=0, seed=4)
    assert picks == [tc2.choose("develop_neglected", ag, r)[0] for r in range(3000)]


def test_target_refractory_cooldown():
    ag = _agenda([1.0, 1.0, 100.0])
    tc = drive.TargetChooser("a0", cooldown=2, seed=0)
    used = []
    for rnd in range(12):
        t = tc.choose("predict", ag, rnd)
        tc.record(t, rnd)
        used.append((rnd, t[0]))
    last = {}
    for rnd, t in used:  # no target is reused within `cooldown` rounds
        assert t not in last or rnd - last[t] > 2
        last[t] = rnd
    assert [t for _, t in used].count("P3") == 4  # the high-STI target returns once cooled down


def test_target_cooldown_never_blocks_a_kind():
    ag = _agenda([1.0])
    tc = drive.TargetChooser("a0", cooldown=5, seed=0)
    tc.record(["P1"], 0)
    assert tc.choose("develop_neglected", ag, 1) == ["P1"]


def test_target_rules_and_dead_kinds():
    ag = _agenda([1.0, 2.0], speaker="a0")
    tc = drive.TargetChooser("a0", seed=0)
    assert tc.eligible("objection", ag) == []  # never the agent's own proposal
    dead = tc.dead_kinds(ag)
    assert "objection" in dead and "revive_stale" in dead and "develop_neglected" not in dead
    t = tc.choose("connect_clusters", ag, 0)
    assert sorted(t) == ["P1", "P2"]
    assert tc.choose("far_recall", ag, 0) == []
    assert "far_recall" in tc.dead_kinds(ag, recall_available=False)


def test_decide_passes_dead_ends_and_picks_targets():
    ag = _agenda([1.0, 3.0], speaker="b", stale_q=1)
    d = Drive.from_config("a0", {"core": "reference", "explore_rate": 0.0, "seed": 2, "cooldown": 1})
    d.observe({**LOW, "closure": 0.9})
    r = d.decide(ag, rnd=1, objection_target_own=True)  # objection forbidden -> revive_stale
    assert r.kind == "revive_stale" and r.targets == ["Q1"]
    d.attempt(r.kind, r.chosen_by, targets=r.targets, rnd=1)
    assert d.targets.last_used == {"Q1": 1}
    d.observe({**LOW, "closure": 0.9})
    r = d.decide(ag, rnd=2)  # objection allowed: another speaker's live proposal is the target
    assert r.kind == "objection" and r.targets[0] in ("P1", "P2")
    ag2 = _agenda([1.0], speaker="a0")  # only an own proposal: objection and connect are dead ends
    d2 = ref(rate=1.0, seed=9)
    d2.observe({**LOW, "closure": 0.9})
    for rnd in range(30):
        r = d2.decide(ag2, rnd)
        assert {"objection", "connect_clusters", "revive_stale"} <= set(r.forbidden)
        assert r.kind not in r.forbidden and r.kind is not None


def test_revive_stale_per_target_cooldown_and_cap():
    """dev-round-2 item 2: one agent revives a stale question at most revive_cap times, revive_cooldown rounds apart;
    with no revivable question revive_stale is a dead kind (D2: dead-end veto; R: dropped from the admissible set)."""
    from omega_harness.drive import TargetChooser
    from omega_collapse.memgoal.agenda import Agenda, Atom
    ag = Agenda()
    ag.add(Atom("OpenQuestion", "q1", "why?", status="stale"))
    tc = TargetChooser("A", revive_cooldown=8, revive_cap=2)
    tc._rnd = 1
    assert [q.id for q in tc.eligible("ReviveStale", ag)] == ["q1"]
    tc.record(["q1"], 1, "revive_stale")
    for r, ok in ((5, False), (9, False), (10, True)):
        tc._rnd = r
        assert bool(tc.eligible("ReviveStale", ag)) is ok
    tc.record(["q1"], 10, "revive_stale")
    tc._rnd = 100
    assert tc.eligible("ReviveStale", ag) == []
    assert "revive_stale" in tc.dead_kinds(ag)
    tc.record(["q1"], 100, "develop_neglected")      # other kinds don't count toward the cap
    assert tc.revived["q1"][0] == 2


def test_topic_gate_predict_and_revive_stale():
    """dev-round-4 row 6: with topic_sim set, predict and revive_stale targets need cos(target, topic) >= TOPIC_CUT
    (dev-round-6: develop_neglected and connect_clusters too); with none left the kind is dead; topic_sim None = no gate."""
    ag = _agenda([1.0, 1.0], stale_q=1)
    tc = drive.TargetChooser("a0", seed=0)
    assert [p.id for p in tc.eligible("predict", ag)] == ["P1", "P2"]          # no gate by default
    sims = {"p0": 0.9, "p1": 0.1, "q0": 0.2}
    calls = []
    tc.topic_sim = lambda t: (calls.append(t), sims[t])[1]
    assert drive.TOPIC_CUT == 0.45
    assert [p.id for p in tc.eligible("predict", ag)] == ["P1"]
    assert [p.id for p in tc.eligible("develop_neglected", ag)] == ["P1"]       # dev-round-6: gated too
    assert [p.id for p in tc.eligible("connect_clusters", ag)] == ["P1"]        # (was: ungated, both proposals)
    tc._rnd = 1
    assert tc.eligible("revive_stale", ag) == []
    dead = tc.dead_kinds(ag)
    assert "revive_stale" in dead and "predict" not in dead
    for r in range(5):
        assert tc.choose("predict", ag, r) == ["P1"]
    assert sorted(set(calls)) == ["p0", "p1", "q0"] and len(calls) == 3     # cached per atom id


def test_topic_gate_objection():
    """dev-round-5 row 6: objection targets pass the same topic gate (cut TOPIC_CUT) as predict/revive_stale, on top
    of the other-speaker and not-yet-objected rules; with none left objection is dead; topic_sim None = no gate."""
    ag = _agenda([1.0, 1.0, 1.0])                       # speaker "b", proposals P1..P3 with texts p0..p2
    tc = drive.TargetChooser("a0", seed=0)
    assert [p.id for p in tc.eligible("objection", ag)] == ["P1", "P2", "P3"]   # no gate by default
    tc.topic_sim = {"p0": 0.9, "p1": 0.44, "p2": 0.45}.get
    assert [p.id for p in tc.eligible("Objection", ag)] == ["P1", "P3"]          # 0.45 kept, 0.44 dropped
    assert {tc.choose("objection", ag, r)[0] for r in range(20)} <= {"P1", "P3"}
    assert "objection" not in tc.dead_kinds(ag)
    tc.topic_sim = {"p0": 0.1, "p1": 0.1, "p2": 0.1}.get
    tc._sim_cache.clear()
    assert tc.eligible("objection", ag) == [] and "objection" in tc.dead_kinds(ag)
    own = drive.TargetChooser("b", seed=0); own.topic_sim = lambda t: 0.9   # own proposals still excluded
    assert own.eligible("objection", ag) == []


def test_topic_gate_develop_neglected():
    """dev-round-6 row 6: develop_neglected targets pass the topic gate (cut TOPIC_CUT); none left = dead end."""
    ag = _agenda([1.0, 1.0, 1.0])
    tc = drive.TargetChooser("a0", seed=0)
    assert [p.id for p in tc.eligible("develop_neglected", ag)] == ["P1", "P2", "P3"]   # no gate by default
    tc.topic_sim = {"p0": 0.9, "p1": 0.44, "p2": 0.45}.get
    assert [p.id for p in tc.eligible("DevelopNeglected", ag)] == ["P1", "P3"]
    assert {tc.choose("develop_neglected", ag, r)[0] for r in range(20)} <= {"P1", "P3"}
    assert "develop_neglected" not in tc.dead_kinds(ag)
    tc.topic_sim = {"p0": 0.1, "p1": 0.1, "p2": 0.1}.get
    tc._sim_cache.clear()
    assert tc.eligible("develop_neglected", ag) == [] and "develop_neglected" in tc.dead_kinds(ag)


def test_topic_gate_connect_clusters():
    """dev-round-6 row 6: both connect_clusters targets must be on topic; fewer than two on-topic = dead end."""
    ag = _agenda([1.0, 1.0, 1.0])
    tc = drive.TargetChooser("a0", seed=0)
    tc.topic_sim = {"p0": 0.9, "p1": 0.2, "p2": 0.5}.get
    assert [p.id for p in tc.eligible("connect_clusters", ag)] == ["P1", "P3"]
    for r in range(10):
        assert sorted(tc.choose("connect_clusters", ag, r)) == ["P1", "P3"]
    assert "connect_clusters" not in tc.dead_kinds(ag)
    tc.topic_sim = {"p0": 0.9, "p1": 0.2, "p2": 0.2}.get
    tc._sim_cache.clear()
    assert "connect_clusters" in tc.dead_kinds(ag)            # one on-topic proposal is not enough


def test_topic_gate_far_recall_text():
    """dev-round-6 row 6: far_recall memory texts pass the gate via on_topic_text (DriveHook filters memory items);
    with no on-topic item recall is unavailable and far_recall is dead-ended; topic_sim None = no gate."""
    ag = _agenda([1.0, 1.0])
    tc = drive.TargetChooser("a0", seed=0)
    assert tc.on_topic_text("anything")                       # no gate by default
    calls = []
    sims = {"m_on": 0.45, "m_off": 0.44, "p0": 0.9, "p1": 0.9}
    tc.topic_sim = lambda t: (calls.append(t), sims[t])[1]
    assert tc.on_topic_text("m_on") and not tc.on_topic_text("m_off")
    assert tc.on_topic_text("m_on") and calls.count("m_on") == 1   # cached per text
    mem = [(t, 1.0) for t in ("m_on", "m_off") if tc.on_topic_text(t)]
    assert mem == [("m_on", 1.0)]
    assert "far_recall" not in tc.dead_kinds(ag, recall_available=bool(mem))
    mem = [(t, 1.0) for t in ("m_off",) if tc.on_topic_text(t)]
    assert "far_recall" in tc.dead_kinds(ag, recall_available=bool(mem))
