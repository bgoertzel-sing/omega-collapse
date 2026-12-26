"""Shared hive endpoint: the 429 wait (mocked endpoint) and the launcher's load limit and endpoint variables.

No test here calls the endpoint: the chat client is a stub that raises openai.RateLimitError, and the launcher
runs a stub interpreter instead of s1_run.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import openai
import pytest

from omega_harness import hive_endpoint as he

ROOT = Path(__file__).resolve().parents[1]
SENTINEL_KEY = "sk-test-SENTINEL-7f3a9c"            # a fake key; the tests check it never reaches a log
SENTINEL_URL = "https://endpoint.invalid/v1-SENTINEL"


def _429(retry_after=None):
    h = {"retry-after": str(retry_after)} if retry_after is not None else {}
    resp = httpx.Response(429, headers=h, request=httpx.Request("POST", "https://endpoint.invalid/v1/chat"))
    return openai.RateLimitError("rate limited", response=resp, body=None)


class _Msg:
    content = "a reply"


class _Choice:
    message, finish_reason = _Msg(), "stop"


class _Resp:
    choices, usage = [_Choice()], None


class _Inner:
    """Mock endpoint: raises 429 for the first n calls, then answers."""

    def __init__(self, n, retry_after=None):
        self.n, self.calls, self.retry_after = n, 0, retry_after

    def create(self, **kw):
        self.calls += 1
        if self.calls <= self.n:
            raise _429(self.retry_after)
        return _Resp()


@pytest.fixture
def slept(monkeypatch):
    s = []
    monkeypatch.setattr(he.time, "sleep", lambda x: s.append(x))
    monkeypatch.setitem(he.BACKOFF, "wait", 0.0)
    for k in list(he.STATS):
        monkeypatch.setitem(he.STATS, k, 0)
    monkeypatch.setattr(he, "STATS_PATH", None)
    return s


def test_429_wait_grows_after_each_429(slept):
    rc = he._RetryCompletions(_Inner(5), tries=8)
    r = rc.create(model="deepseek-x", messages=[])
    assert r.choices[0].message.content == "a reply"
    assert slept == [2.0, 4.0, 8.0, 16.0, 32.0]
    assert he.STATS["rate_limited"] == 5 and he.STATS["retries"] == 5 and he.STATS["calls"] == 1


def test_429_wait_is_capped_and_gives_up_after_tries(slept):
    rc = he._RetryCompletions(_Inner(100), tries=9)
    with pytest.raises(openai.RateLimitError):
        rc.create(model="deepseek-x", messages=[])
    assert slept == [2.0, 4.0, 8.0, 16.0, 32.0, 64.0, he.WAIT_429_MAX, he.WAIT_429_MAX]
    assert all(b >= a for a, b in zip(slept, slept[1:]))


def test_429_wait_carries_over_to_the_next_call_and_halves_after_success(slept):
    rc = he._RetryCompletions(_Inner(3), tries=8)
    rc.create(model="deepseek-x", messages=[])         # waits 2, 4, 8; success halves 8 -> 4
    assert he.BACKOFF["wait"] == 4.0
    rc2 = he._RetryCompletions(_Inner(1), tries=8)
    rc2.create(model="deepseek-x", messages=[])        # next 429 waits 8, not 2 again
    assert slept == [2.0, 4.0, 8.0, 8.0]


def test_429_retry_after_header_is_honoured(slept):
    rc = he._RetryCompletions(_Inner(1, retry_after=30), tries=8)
    rc.create(model="deepseek-x", messages=[])
    assert slept == [30.0]


def test_install_chat_reads_the_endpoint_from_the_environment_only(monkeypatch):
    pytest.importorskip("simulation.llm_clients")
    monkeypatch.delenv("EMBEDDING_API_KEY", raising=False)
    monkeypatch.setenv("EMBEDDING_BASE_URL", SENTINEL_URL)
    with pytest.raises(RuntimeError) as e:
        he.install_chat()
    assert SENTINEL_URL not in str(e.value)


# ───────────────────────── launcher: runs at once, endpoint variables ─────────────────────────
STUB = """#!/usr/bin/env python3
import json, os, sys, time
out = sys.argv[sys.argv.index("--out") + 1]
os.makedirs(out, exist_ok=True)
t0 = time.time()
time.sleep(float(os.environ.get("STUB_SLEEP", "1.0")))
env = {v: bool(os.environ.get(v)) for v in ("EMBEDDING_BASE_URL", "EMBEDDING_API_KEY")}
json.dump({"start": t0, "end": time.time(), "env": env}, open(os.path.join(out, "times.json"), "w"))
json.dump({"status": "ok"}, open(os.path.join(out, "flags.json"), "w"))
"""


def _launch(tmp_path, runs, env_extra, jobs=None, memgate=False):
    stub = tmp_path / "stub_python"
    stub.write_text(STUB)
    stub.chmod(0o700)
    rl = tmp_path / "runs.json"
    rl.write_text(json.dumps(runs))
    root = tmp_path / "gen"
    cmd = [sys.executable, "tools/memgen/launch.py", str(rl), "--root", str(root), "--python", str(stub)]
    if jobs is not None:
        cmd += ["--jobs", str(jobs)]
    if not memgate:
        # the launcher's own cap (--jobs) is tested here; the memory gate is tested in tests/test_memgate.py. With the
        # gate on, its 2 s settle under the lock serialises 1 s stub runs and its answer depends on this machine's memory.
        cmd += ["--no-memgate"]
    env = {k: v for k, v in os.environ.items() if k not in ("EMBEDDING_BASE_URL", "EMBEDDING_API_KEY", "MEMGATE_LOCK")}
    env["MEMGATE_LOCK"] = str(tmp_path / "memgate.lock")
    env.update(env_extra)
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    return p, root


LIVE = [{"id": f"r{i}", "args": ["--arm", "R", "--seed", str(i), "--rounds", "2"]} for i in range(5)]
KEYS = {"EMBEDDING_BASE_URL": SENTINEL_URL, "EMBEDDING_API_KEY": SENTINEL_KEY}


def test_launcher_runs_at_most_two_at_once_by_default_and_never_logs_the_endpoint(tmp_path):
    p, root = _launch(tmp_path, LIVE, KEYS)
    assert p.returncode == 0, p.stdout + p.stderr
    log = [json.loads(x) for x in (root / "launch_log.jsonl").read_text().splitlines()]
    assert log[0]["event"] == "launch" and log[0]["jobs"] == 2
    t = [json.loads((root / r["id"] / "times.json").read_text()) for r in LIVE]
    assert all(x["env"] == {"EMBEDDING_BASE_URL": True, "EMBEDDING_API_KEY": True} for x in t)  # runs inherit them
    edges = sorted([(x["start"], 1) for x in t] + [(x["end"], -1) for x in t], key=lambda e: (e[0], e[1]))
    now = peak = 0
    for _, d in edges:
        now += d
        peak = max(peak, now)
    assert peak == 2
    shown = (root / "launch_log.jsonl").read_text() + p.stdout + p.stderr
    for f in root.glob("*.console.log"):
        shown += f.read_text()
    assert SENTINEL_KEY not in shown and SENTINEL_URL not in shown and "SENTINEL" not in shown


@pytest.mark.parametrize("jobs", [0, 5])
def test_launcher_refuses_jobs_outside_1_to_4(tmp_path, jobs):
    p, root = _launch(tmp_path, LIVE[:1], KEYS, jobs=jobs)
    assert p.returncode != 0 and "--jobs must be 1 to 4" in p.stderr
    assert not (root / "r0").exists()


@pytest.mark.parametrize("unset", ["EMBEDDING_BASE_URL", "EMBEDDING_API_KEY"])
def test_launcher_refuses_endpoint_runs_without_the_variables(tmp_path, unset):
    env = {k: v for k, v in KEYS.items() if k != unset}
    p, root = _launch(tmp_path, LIVE[:1], env)
    assert p.returncode != 0 and unset in p.stderr and "SENTINEL" not in p.stdout + p.stderr
    assert not (root / "r0").exists()


def test_launcher_mock_runs_need_no_endpoint_variables(tmp_path):
    runs = [{"id": "m0", "args": ["--mock", "reference", "--arm", "R", "--rounds", "2"]}]
    p, root = _launch(tmp_path, runs, {"STUB_SLEEP": "0"})
    assert p.returncode == 0, p.stdout + p.stderr
    assert (root / "m0" / "flags.json").exists()


def test_launcher_refuses_the_key_on_a_command_line(tmp_path):
    runs = [{"id": "k0", "args": ["--arm", "R", "--note", "key=" + SENTINEL_KEY]}]
    p, root = _launch(tmp_path, runs, KEYS)
    assert p.returncode != 0 and "environment only" in p.stderr
    assert SENTINEL_KEY not in p.stdout + p.stderr and not (root / "k0").exists()
