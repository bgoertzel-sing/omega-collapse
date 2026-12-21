"""T0 judge truncation fix: the request carries reasoning_effort (default "none"); None leaves the body exactly as
before the fix; the prompt (messages), model, temperature and max_tokens are unchanged; reasoning tokens are logged."""
import io
import json
import os
from unittest import mock

from omega_collapse.eval import judge_runs as jr


def _fake(seen, reasoning=5):
    def urlopen(req, timeout=None):
        seen.append(json.loads(req.data))
        body = {"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 7,
                          "completion_tokens_details": {"reasoning_tokens": reasoning}}}
        return io.BytesIO(json.dumps(body).encode())
    return urlopen


def test_reasoning_effort_field_default_and_omit(tmp_path):
    with mock.patch.dict(os.environ, {"K": "x"}):
        seen = []
        with mock.patch.object(jr.urllib.request, "urlopen", _fake(seen)):
            jr.openai_compatible_llm("http://h", "m", "K", tmp_path / "a.jsonl")("PROMPT")
            jr.openai_compatible_llm("http://h", "m", "K", tmp_path / "b.jsonl", reasoning_effort=None)("PROMPT")
    fixed, before = seen
    assert jr.JUDGE_REASONING_EFFORT == "none" and fixed["reasoning_effort"] == "none"
    assert "reasoning_effort" not in before
    assert before == {"model": "m", "temperature": 0, "max_tokens": 8000,
                      "messages": [{"role": "user", "content": "PROMPT"}]}      # the pre-fix body, byte for byte
    assert {k: v for k, v in fixed.items() if k != "reasoning_effort"} == before
    rec = json.loads((tmp_path / "a.jsonl").read_text())
    assert rec["reasoning"] == 5 and rec["reasoning_effort"] == "none" and rec["finish"] == "stop"


def test_cli_reasoning_effort_flag(tmp_path):
    captured = {}

    def fake_llm(base_url, model, key_env, log, max_tokens=8000, reasoning_effort="none"):
        captured["eff"] = reasoning_effort
        return lambda p: "{}"
    with mock.patch.object(jr, "openai_compatible_llm", fake_llm), mock.patch.object(jr, "judge_all", lambda *a, **k: {}):
        jr.main(["--runs-dir", str(tmp_path)])
        assert captured["eff"] == "none"
        jr.main(["--runs-dir", str(tmp_path), "--reasoning-effort", "omit"])
        assert captured["eff"] is None
