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
    assert f["d2_sensors"] == "stub" and f["d2_core"] == "reference"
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
