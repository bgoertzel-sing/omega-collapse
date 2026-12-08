"""S1 fix 2a: a run never restarts into a used out dir (no appended transcript.jsonl, no stale chroma store)."""
import json
import os

import pytest

import fake_openai


def _cfg(out, **kw):
    from omega_harness.config import RunConfig
    return RunConfig(arm="A0", seed=1, total_rounds=2, out_dir=out, **kw)


def _go(cfg):
    from simulation import llm_clients
    from omega_harness import run as hrun
    fake_openai.install(llm_clients)
    return hrun.run(cfg)


def test_refuses_existing_out_dir(tmp_path):
    out = str(tmp_path / "r")
    _go(_cfg(out))
    with pytest.raises(FileExistsError):
        _go(_cfg(out))


def test_overwrite_flag_clears_and_jsonl_is_fresh(tmp_path):
    out = str(tmp_path / "r")
    _go(_cfg(out))
    n1 = len(open(os.path.join(out, "transcript.jsonl")).read().splitlines())
    open(os.path.join(out, "stale_marker"), "w").write("x")
    _go(_cfg(out, overwrite=True))
    lines = open(os.path.join(out, "transcript.jsonl")).read().splitlines()
    assert len(lines) == n1                      # not appended
    assert [json.loads(l)["turn"] for l in lines] == list(range(n1))
    assert not os.path.exists(os.path.join(out, "stale_marker"))   # old store/files gone


def test_jsonl_opened_for_write():
    import inspect
    from omega_harness import shared
    src = inspect.getsource(shared)
    assert 'open(jsonl_path, "a"' not in src
