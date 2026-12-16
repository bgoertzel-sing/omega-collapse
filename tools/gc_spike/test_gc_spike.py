"""Tests for the GoalChainer v2 spike tools (tools/gc_spike) and the long-lived runner (omega_harness/gc_runner.py).

The runner round trip needs the pinned v2 runtime; it is skipped where the runtime is not installed.
"""
import os
import tempfile

import pytest

from omega_harness import gc_runner
from tools.gc_spike import world as W
from tools.gc_spike import analyze as A
from tools.gc_spike.driver import V2_PYTHON, Clock, observation, readings


def test_domain_declares_four_needs_six_kinds_one_norm():
    t = W.domain_text()
    assert t.count("(gc-need ") == 4
    assert t.count("(gc-action ") == 6
    assert t.count("(gc-need-expectation ") == 24
    assert t.count("forbidden (do ") == 1
    for e in ("deterministic", "measured", "human-asserted", "model-proposed", "receipt-calibrated"):
        assert "(gc-estimator-ceiling %s advisory)" % e in t


def test_learning_cannot_pass_on_the_prior():
    k, n = W.PLANTED
    assert abs(W.DECLARED[k][n] - W.PLANTED_MEAN) > 0.05
    assert W.PLANTED_MEAN == pytest.approx(W.window_mean(k, n))


def test_world_is_seeded():
    a, b = W.Agent(7, 1), W.Agent(7, 1)
    for kind in ("synthesize", "question", "object"):
        assert a.apply(kind) == b.apply(kind)
        a.drift(), b.drift()
        assert a.levels == b.levels
        assert a.norm_signal() == b.norm_signal()
    assert W.Agent(7, 1).levels != W.Agent(8, 1).levels


def test_clock_one_tick_per_event_and_timezone():
    c = Clock()
    x, y = c.tick(), c.tick()
    assert x.endswith("+00:00") and x < y


def test_percentile_and_bins():
    assert A.pct([1, 2, 3, 4, 5], 0.5) == 3
    assert A.pct(list(range(101)), 0.95) == pytest.approx(95)
    assert A.bin_of(0, 0) and A.bin_of(49, 0) and not A.bin_of(50, 0)
    assert A.bin_of(975, 1000) and A.bin_of(1024, 1000) and not A.bin_of(1025, 1000)


@pytest.mark.skipif(not os.path.exists(V2_PYTHON), reason="pinned GoalChainer v2 runtime not installed here")
def test_runner_round_trip_and_hold():
    d = tempfile.mkdtemp(prefix="gcs_test_")
    os.chmod(d, 0o700)
    dom = os.path.join(d, "domain.metta")
    with open(dom, "w", encoding="utf-8") as fh:
        fh.write(W.domain_text())
    sel = {"store": os.path.join(d, "s.sqlite3"), "stream": "t"}
    c = Clock()
    with gc_runner.GCRunner(V2_PYTHON) as r:
        at = c.tick()
        resp, _ = r.call({"domain": {"path": dom}, "operation": "observe", "motivation": sel,
                          "observations": [observation(n, 0.1, at) for n in W.NEEDS]})
        assert resp["ok"] and len(resp["result"]["recorded"]) == 4
        at = c.tick()
        resp, _ = r.call({"domain": {"path": dom}, "operation": "review", "motivation": sel,
                          "context": {"review_id": "t1", "subject": "t", "trigger": "test", "as_of": at,
                                      "authority": "advisory", "readings": readings(at, False)}})
        assert resp["ok"] and resp["result"]["review"]["disposition"] == "hold"
        assert "domain" not in resp["result"]["review"]          # trimmed for the pipe
        bad, _ = r.call({"operation": "status"})
        assert bad["ok"] is False and bad["error"]                 # a refusal is reported, the runner stays up
        assert r.rss_mb() > 0
