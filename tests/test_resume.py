"""S1-OA-400: --resume continues an existing run dir via vendored CONTINUE_MODE (offline, fake OpenAI)."""
import json
import os

import pytest

import fake_openai


def _cfg(out, rounds, **kw):
    from omega_harness.config import RunConfig
    return RunConfig(arm="A0", seed=1, total_rounds=rounds, out_dir=out, **kw)


def _go(cfg):
    from simulation import llm_clients
    from omega_harness import run as hrun
    fake_openai.install(llm_clients)
    return hrun.run(cfg)


def _jsonl(out):
    return [json.loads(l) for l in open(os.path.join(out, "transcript.jsonl")).read().splitlines()]


def test_resume_continues_rounds_and_turns(tmp_path):
    out = str(tmp_path / "r")
    _go(_cfg(out, 2))
    first = _jsonl(out)
    names = sorted({u["speaker"] for u in first})
    _go(_cfg(out, 4, resume=True))
    recs = _jsonl(out)
    assert recs[:len(first)] == first                                  # old records untouched
    assert sorted({u["round"] for u in recs}) == [1, 2, 3, 4]          # rounds 3-4 appended
    assert [u["turn"] for u in recs] == list(range(len(recs)))         # contiguous turn numbering
    assert sorted({u["speaker"] for u in recs}) == names               # same 3 agents restored
    from omega_harness.patch import last_round
    assert last_round(os.path.join(out, "transcript.txt")) == 4
    from simulation import runner
    assert runner.CONTINUE_MODE is False                               # uninstall restored vendored flag


def test_resume_refuses_when_nothing_to_do(tmp_path):
    out = str(tmp_path / "r")
    _go(_cfg(out, 2))
    with pytest.raises(ValueError):
        _go(_cfg(out, 2, resume=True))


def test_no_resume_still_refuses_used_dir(tmp_path):
    out = str(tmp_path / "r")
    _go(_cfg(out, 2))
    with pytest.raises(FileExistsError):
        _go(_cfg(out, 3))


def test_cli_resume_guard(tmp_path):
    import pytest
    from omega_harness import s1_oa
    base = ["--arm", "A0", "--seed", "0", "--key-file", str(tmp_path / "nokey"), "--ledger", str(tmp_path / "l.json")]
    empty = tmp_path / "empty"; empty.mkdir()
    with pytest.raises(SystemExit, match="no transcript.txt"):
        s1_oa.main(base + ["--out", str(empty), "--resume"])
    used = tmp_path / "used"; used.mkdir(); (used / "transcript.txt").write_text("x")
    with pytest.raises(SystemExit, match="exists and is not empty"):
        s1_oa.main(base + ["--out", str(used)])
