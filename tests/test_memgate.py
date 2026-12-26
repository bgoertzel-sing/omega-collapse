"""Memory gate (cos note 12-24 01:25Z): job counting, the 2-plus-3-GB rule, waiting, and the launcher's adopt check."""
import importlib.util
import os
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools", "memgen"))
import memgate  # noqa: E402

GB = memgate.GB


def _launch():
    spec = importlib.util.spec_from_file_location("memgen_launch", os.path.join(HERE, "tools", "memgen", "launch.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_classify():
    assert memgate.classify(["py", "-m", "omega_harness.s1_run", "--agents", "5", "--out", "x"])[0] == "run"
    assert memgate.classify(["py", "-m", "omega_harness.s1_run", "--agents", "5"])[1] == pytest.approx(2.35)
    assert memgate.classify(["py", "-m", "omega_harness.s1_run", "--agents", "2", "--mock", "reference"]) is None
    assert memgate.classify(["py", "tools/memgen/replay.py", "--transcript", "t"])[0] == "replay"
    assert memgate.classify(["py", "tools/memgen/score.py", "a.json"])[0] == "score"
    assert memgate.classify(["py", "-m", "pytest", "-q"], "/w/omega-collapse-batch1")[0] == "suite"
    assert memgate.classify(["py", "-m", "pytest", "-q"], "/elsewhere") is None
    assert memgate.classify(["bash", "x.sh"]) is None
    assert memgate.classify(["py", "tools/memgen/memgate.py", "run", "--", "py", "tools/memgen/replay.py"]) is None


def test_units_topmost_with_helper_memory():
    procs = {
        10: (1, ["py", "-m", "omega_harness.s1_run", "--agents", "5", "--out", "/r/a"], "/w", int(1.2 * GB)),
        11: (10, ["gc", "gc_runner.py", "serve"], "/w", int(0.2 * GB)),
        12: (10, ["gc", "gc_runner.py", "serve"], "/w", int(0.2 * GB)),
        20: (1, ["py", "-m", "pytest", "-q"], "/w/omega-collapse", int(0.3 * GB)),
        21: (20, ["py", "-m", "omega_harness.s1_run", "--agents", "2", "--out", "m"], "/w", int(0.4 * GB)),
        30: (1, ["bash", "x"], "/w", int(0.1 * GB)),
    }
    u = memgate.units(procs)
    assert [(x["pid"], x["kind"]) for x in u] == [(10, "run"), (20, "suite")]
    assert u[0]["rss_gb"] == pytest.approx(1.6, abs=0.01)
    assert u[1]["rss_gb"] == pytest.approx(0.7, abs=0.01)


def unit(expect, rss):
    return {"pid": 1, "kind": "run", "expect_gb": expect, "rss_gb": rss}


def test_rule():
    # two running, a third only while 3 GB stay after full growth
    two = [unit(2.35, 2.35), unit(1.3, 1.3)]
    assert memgate.decide(two, int(4.4 * GB), 1.3)[0] is True        # 4.4 - 0 - 1.3 = 3.1
    assert memgate.decide(two, int(4.2 * GB), 1.3)[0] is False       # 2.9
    grow = [unit(2.35, 1.35), unit(1.3, 1.3)]                          # 1 GB still to grow
    assert memgate.decide(grow, int(5.2 * GB), 1.3)[0] is False      # 5.2 - 1 - 1.3 = 2.9
    # three or more: never
    assert memgate.decide([unit(1, 1)] * 3, 100 * GB, 0.1)[0] is False
    # fewer than two: a 1 GB floor
    assert memgate.decide([unit(1.3, 1.3)], int(2.4 * GB), 1.3)[0] is True
    assert memgate.decide([unit(1.3, 1.3)], int(2.2 * GB), 1.3)[0] is False
    assert memgate.decide([], int(3.4 * GB), 2.35)[0] is True
    # the case of the note: 3 runs + a replay at 2.4 GB available
    four = [unit(2.35, 2.05), unit(1.3, 1.35), unit(1.3, 1.16), unit(0.9, 0.57)]
    ok, f = memgate.decide(four, int(2.4 * GB), 1.3)
    assert ok is False and f["units"] == 4


def test_gate_waits_then_starts(tmp_path):
    seq = iter([([unit(1, 1)] * 2, int(3 * GB)), ([unit(1, 1)] * 2, int(3 * GB)), ([unit(1, 1)], int(3 * GB))])
    seen = []
    g = memgate.Gate(1.3, lambda ev, f: seen.append((ev, f["units"])), poll_s=0, lock_path=str(tmp_path / "l"),
                     probe=lambda: next(seq), settle_s=0)
    with g:
        pass
    assert seen == [("memory_wait", 2), ("memory_ok", 1)]               # one wait row, however long the wait


def test_launcher_adopt_check(tmp_path):
    L = _launch()
    out = tmp_path / "D2s_2"
    procs = {7: (1, ["py", "-m", "omega_harness.s1_run", "--agents", "2", "--out", str(out)], "/w", 0),
             8: (1, ["py", "-m", "omega_harness.s1_run", "--agents", "2", "--out", "D3s_2"], str(tmp_path), 0)}
    assert L.live_run_pid(str(out), procs) == 7
    assert L.live_run_pid(str(tmp_path / "D3s_2"), procs) == 8                 # relative --out, resolved by cwd
    assert L.live_run_pid(str(tmp_path / "D5s_2"), procs) is None


def test_default_lock_path_exists_on_any_checkout(monkeypatch):
    """Review 1 (t-2026-12-23-omega-collapse-memgen-practice): the default lock lay in one worker's private folder."""
    monkeypatch.delenv("MEMGATE_LOCK", raising=False)
    spec = importlib.util.spec_from_file_location("memgate_fresh", os.path.join(HERE, "tools", "memgen", "memgate.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert os.path.isdir(os.path.dirname(m.LOCK_PATH)) and not m.LOCK_PATH.startswith("/hive/")
    with m.Gate(0.1, poll_s=0, probe=lambda: ([], int(8 * GB)), settle_s=0):
        pass
