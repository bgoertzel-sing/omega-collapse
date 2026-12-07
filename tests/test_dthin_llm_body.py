import io, json
import omega_harness.dthin as dt


def _capture(monkeypatch, **kw):
    seen = {}

    def fake(req, timeout=0):
        seen["body"] = json.loads(req.data); seen["url"] = req.full_url
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "{}"}}],
                                      "usage": {"prompt_tokens": 7, "completion_tokens": 3}}).encode())
    monkeypatch.setattr(dt.urllib.request, "urlopen", fake)
    monkeypatch.setenv("K", "x")
    llm = dt.HiveChatLLM("m", base_url="http://h/v1", key_env="K", **kw)
    llm.complete("p")
    return seen, llm


def test_hive_default_keeps_no_reasoning(monkeypatch):
    seen, llm = _capture(monkeypatch)
    assert seen["body"]["reasoning_effort"] == "none" and llm.usage["prompt_tokens"] == 7


def test_openai_omits_reasoning(monkeypatch):
    seen, _ = _capture(monkeypatch, no_reasoning=False)
    assert "reasoning_effort" not in seen["body"] and seen["url"] == "http://h/v1/chat/completions"
