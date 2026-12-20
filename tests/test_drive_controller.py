"""D2 MoveHook (omega_collapse/memgoal/drive_controller.py) on the reference core: no network, no v2 runtime."""
import json
import os

import pytest

WMTM = os.environ.get("WMTM_PATH") or "/home/openclaw/research-agent/projects/omegaclaw/d2/deps/wmtm"
pytestmark = pytest.mark.skipif(not os.path.isdir(WMTM), reason="pinned WMTM checkout not on this host")


@pytest.fixture(autouse=True)
def _wmtm(monkeypatch):
    monkeypatch.setenv("WMTM_PATH", WMTM)


def _run(tmp_path, name, seed=3, rounds=6, rate=0.1):
    from omega_collapse.memgoal.drive_controller import mock_run
    return mock_run(rounds, str(tmp_path / name), seed, core_config={"core": "reference"}, explore_rate=rate)


def test_same_seed_same_decisions(tmp_path):
    from omega_collapse.memgoal.drive_controller import decision_digest
    a, b = _run(tmp_path, "a"), _run(tmp_path, "b")
    assert decision_digest(a["hook"].log) == decision_digest(b["hook"].log)
    assert [u["text"] for u in a["transcript"]] == [u["text"] for u in b["transcript"]]


def test_every_turn_has_a_logged_decision(tmp_path):
    r = _run(tmp_path, "c", rounds=5)
    moves = [x for x in r["hook"].log if x["event"] == "move"]
    assert len(moves) == len(r["transcript"]) == 15
    for x, u in zip(moves, r["transcript"]):
        assert x["agent"] == u["speaker"] and x["round"] == u["round"]
        assert set(x["levels"]) == {"novelty", "coherence", "uptake", "closure"}
        assert all(0.0 <= v <= 1.0 for v in x["levels"].values())
        if x["kind"] is None:
            assert x["disposition"] in ("hold", "blocked") and u["move"] is None
        else:
            assert x["disposition"] in ("propose", "escalate")
            assert x["chosen_by"] in ("v2", "tie", "explore")
            assert u["move"]["target_ids"] == x["targets"]


def test_flags_report_shares_and_samples(tmp_path):
    r = _run(tmp_path, "d", rounds=4)
    f = json.loads((tmp_path / "d" / "flags.json").read_text())
    sh = f["d2_share"]
    assert abs(sh["v2"] + sh["tie"] + sh["explore"] + sh["hold"] + sh["blocked"] - 1.0) < 1e-9
    # main since the sensor-replay merge (PR 18): the default sensors are sensors.NeedSensors with the calibrated
    # params of the committed thresholds file (sensor-wiring), not the StubSensors fallback
    assert f["d2_sensors"] == "NeedSensors" and f["d2_core"] == "reference"
    assert f["sensor_params"]["sha256"] == f["sensor_thresholds"]["sha256"]
    assert set(f["d2_status"]) == {"ada", "bo", "cy"}


def test_no_redo(tmp_path):
    r = _run(tmp_path, "e", rounds=2)
    assert r["hook"].check("ada", "anything at all") is None


def test_explore_zero_never_explores(tmp_path):
    r = _run(tmp_path, "f", rounds=5, rate=0.0)
    assert not any(x.get("chosen_by") == "explore" for x in r["hook"].log)


def test_d2_arm_registered():
    from omega_harness.config import arm_config
    assert arm_config("D2", topic="t").arm == "D2"


def test_engine_failure_gives_counted_no_move_turn(tmp_path, monkeypatch):
    """Do 4: a runner/refusal failure is a logged, counted no-move turn; the run goes on."""
    from omega_harness import drive as DR
    real = DR.ReferenceCore.review
    calls = {"n": 0}

    def flaky(self, stream, review_id, as_of, signals):
        calls["n"] += 1
        if calls["n"] % 4 == 0:
            raise RuntimeError("injected runner failure")
        return real(self, stream, review_id, as_of, signals)

    monkeypatch.setattr(DR.ReferenceCore, "review", flaky)
    r = _run(tmp_path, "g", rounds=4)
    moves = [x for x in r["hook"].log if x["event"] == "move"]
    assert len(moves) == len(r["transcript"]) == 12
    failed = [(x, u) for x, u in zip(moves, r["transcript"]) if x["disposition"] == "failed"]
    assert len(failed) == 3
    for x, u in failed:
        assert x["kind"] is None and x["move"] is None and u["move"] is None
        assert "injected runner failure" in x["error"]
    f = r["flags"]
    assert f["d2_failed_turns"] == 3 and abs(f["d2_failure_share"] - 3 / 12) < 1e-9
    assert abs(f["d2_dispositions"]["failed"] - 3 / 12) < 1e-9


def test_latency_has_median_and_p95(tmp_path):
    from omega_collapse.memgoal.drive_controller import latency_stats
    s = latency_stats([1.0, 2.0, 3.0, 4.0, 100.0])
    assert s["median"] == 3.0 and s["n"] == 5 and 4.0 < s["p95"] <= 100.0
    f = _run(tmp_path, "h", rounds=2)["flags"]
    assert set(f["d2_decide_s"]) >= {"mean", "median", "p95", "max"}


# ---- Do 3 (order answer 2): push interface NeedSensors.observe_turn, c7686e4 signature, test-only stand-in

def _standin_run(tmp_path, name, rounds=4, via="object"):
    from omega_collapse.memgoal.drive_controller import mock_run
    from tests._needsensors_standin import NeedSensors
    made = []

    def factory(topic_vec):
        s = NeedSensors(topic_vec)
        made.append(s)
        return s
    sensors = factory if via == "factory" else None
    if via == "object":
        from omega_collapse.memgoal.embed import HashEmbedder
        from omega_collapse.memgoal.smoke import TOPIC
        sensors = factory(HashEmbedder().embed([TOPIC])[0])
    r = mock_run(rounds, str(tmp_path / name), 3, core_config={"core": "reference"}, sensors=sensors)
    return r, made[0]


@pytest.mark.parametrize("via", ["object", "factory"])
def test_standin_sensors_observed_once_per_turn_in_order(tmp_path, via):
    r, s = _standin_run(tmp_path, "s_" + via, via=via)
    tr = r["transcript"]
    assert [c[0] for c in s.calls] == [u["speaker"] for u in tr]          # once per turn, in order
    obs = [x for x in r["hook"].log if x["event"] == "observe"]
    assert [x["turn"] for x in obs] == [u["turn"] for u in tr]
    assert r["flags"]["d2_sensors"] == s.name and r["flags"]["d2_sensor_observations"] == len(tr)


def test_move_levels_are_the_sensors_level_before(tmp_path):
    """choose_move reads .levels[agent]; that state is the next observe_turn's level_before for that agent."""
    from omega_collapse.memgoal.drive_controller import NEEDS
    r, s = _standin_run(tmp_path, "lb")
    log = r["hook"].log
    for i, x in enumerate(log):
        if x["event"] != "move":
            continue
        nxt = next(o for o in log[i + 1:] if o["event"] == "observe")
        assert nxt["speaker"] == x["agent"]
        assert [x["levels"][n] for n in NEEDS] == pytest.approx(nxt["level_before"])


def test_other_agents_drift_and_levels_change(tmp_path):
    r, s = _standin_run(tmp_path, "dr", rounds=5)
    moves = [x for x in r["hook"].log if x["event"] == "move"]
    by_agent = {}
    for x in moves:
        by_agent.setdefault(x["agent"], []).append(tuple(x["levels"].values()))
    assert all(len(set(v)) > 1 for v in by_agent.values())      # levels move between an agent's turns


def test_atom_and_open_vectors_are_passed(tmp_path):
    r, s = _standin_run(tmp_path, "av", rounds=5)
    assert any(c[1] > 0 for c in s.calls)                  # open agenda items reach the sensors
    assert any(c[2] for c in s.calls)                      # some turns carry their own new atoms
    obs = [x for x in r["hook"].log if x["event"] == "observe"]
    assert all(x["n_new_atoms"] >= 1 for x in obs)


def test_lazyd2_has_sensors_injection_point(tmp_path):
    import inspect
    from omega_collapse.memgoal.drive_controller import LazyD2
    p = inspect.signature(LazyD2).parameters
    assert "sensors" in p and "topic" in p
    sentinel = object()
    assert LazyD2(tmp_path, "m", sensors=sentinel, topic="t").sensors is sentinel


def test_s1_run_passes_topic_to_lazyd2():
    """The D2 builder moved from s1_run.py to the side-effect-free omega_harness/arms.py (shared by s1_run and s1_oa)."""
    src = open(os.path.join(os.path.dirname(__file__), "..", "omega_harness", "arms.py")).read()
    assert "LazyD2(out, a.model, seed=a.seed, topic=a.topic" in src


def test_default_sensors_are_the_sensors_module(tmp_path):
    """sensors.py reached main with sensor-replay (PR 18): with no sensors argument DriveD2 uses its NeedSensors (not
    the StubSensors fallback, which is left for a checkout without sensors.py)."""
    import omega_collapse.memgoal as mg
    from omega_collapse.memgoal.drive_controller import StubSensors
    from omega_collapse.memgoal.sensors import NeedSensors
    assert os.path.exists(os.path.join(os.path.dirname(mg.__file__), "sensors.py"))
    s = _run(tmp_path, "ns", rounds=1)["hook"].sensors
    assert isinstance(s, NeedSensors) and not isinstance(s, StubSensors)


def test_bad_sensor_levels_give_counted_failed_turn(tmp_path):
    from omega_collapse.memgoal.drive_controller import mock_run

    class Bad:
        name = "bad"
        levels = {"ada": [0.1, 0.2]}

        def observe_turn(self, speaker, vec, open_vecs=(), atom_vecs=None):
            return {"speaker": speaker, "sat": [0] * 4, "level_before": [0] * 4, "level_after": [0] * 4,
                    "n_new_atoms": 1}
    r = mock_run(2, str(tmp_path / "bad"), 3, core_config={"core": "reference"}, sensors=Bad())
    ada = [x for x in r["hook"].log if x["event"] == "move" and x["agent"] == "ada"]
    assert ada and all(x["disposition"] == "failed" and "shape" in x["error"] for x in ada)


def test_d2_topic_gate_wired_like_drivehook():
    """dev-round-4 Do5 fix: DriveD2 builds its own Drives, so it must set the same topic gate as DriveHook
    (e3138ff wired it only there, and D2_s0/D2_s1 ran ungated). Gate only with a topic and the bge-small embedder."""
    from omega_collapse.memgoal.drive_controller import DriveD2
    from omega_collapse.memgoal.embed import HashEmbedder
    from omega_harness.drive_hook import TOPIC_GATE_EMBEDDER

    class FakeBge(HashEmbedder):
        name = TOPIC_GATE_EMBEDDER
    import types
    x = types.SimpleNamespace(agenda=[])   # DriveD2 only snapshots extractor.agenda at init
    agents = ["A", "B"]
    d = DriveD2(agents, FakeBge(), x, core_config={"core": "reference"}, topic="living compass")
    assert d.topic_gate and all(d.drives[a].targets.topic_sim is not None for a in agents)
    sim = d.drives["A"].targets.topic_sim
    assert abs(sim("living compass") - 1.0) < 1e-5
    h = DriveD2(agents, HashEmbedder(), x, core_config={"core": "reference"}, topic="living compass")
    assert not h.topic_gate and all(h.drives[a].targets.topic_sim is None for a in agents)


def test_d2_far_recall_topic_gate_production_path():
    """dev-round-6 review 2: D2 picks its far_recall text in DriveD2._recall_text (not DriveHook), so the topic
    gate must apply there too: off-topic memory items are never recalled; none on topic -> recall unavailable."""
    import types
    from omega_collapse.memgoal.agenda import Agenda, Atom
    from omega_collapse.memgoal.drive_controller import DriveD2
    from omega_collapse.memgoal.embed import HashEmbedder
    from omega_harness.drive_hook import TOPIC_GATE_EMBEDDER

    class FakeBge(HashEmbedder):
        name = TOPIC_GATE_EMBEDDER

    class Mem:
        def __init__(self, items):
            self._items = items

        def items(self, agent):
            return list(self._items)

    ag = Agenda()
    ag.add(Atom("Proposal", ag.new_id("Proposal"), text="p0", speaker="B", sti=1.0))
    x = types.SimpleNamespace(agenda=ag)
    sims = {"m_on": 0.45, "m_off": 0.44, "m_off2": 0.10}
    mem = Mem([("m_on", 0.5), ("m_off", 1.0), ("m_off2", 1.0)])
    d = DriveD2(["A", "B"], FakeBge(), x, core_config={"core": "reference"}, topic="living compass", memory=mem)
    assert d.topic_gate
    for a in d.drives:
        d.drives[a].targets.topic_sim = lambda t: sims[t]
    assert d._recall_text("A", ag) == "m_on"           # the only on-topic item, though below the off ones' utility
    mem._items = [("m_off", 1.0), ("m_off2", 1.0)]
    assert d._recall_text("A", ag) is None             # none on topic -> far_recall unavailable this round
    for a in d.drives:
        d.drives[a].targets.topic_sim = None           # no gate (non-bge / no topic): unchanged behaviour
    assert d._recall_text("A", ag) in ("m_off", "m_off2")
