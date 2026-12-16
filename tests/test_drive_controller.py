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
