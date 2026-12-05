"""S1-DS endpoint wiring ($0, hive endpoint only).

Chat: the vendored llm_clients routes model ids starting with "deepseek" to DEEP_CLIENT (api.deepseek.com).
install_chat() replaces DEEP_CLIENT with an OpenAI client on the hive endpoint (EMBEDDING_BASE_URL /
EMBEDDING_API_KEY from the environment, never written to disk), with backoff on HTTP 429/5xx/timeouts.
Request bodies keep the vendored temperature 0.9 and max_tokens 200, plus reasoning_effort="none":
deepseek-v4-flash on this endpoint otherwise spends 50-110 of the 200 tokens on hidden reasoning and
returns empty or cut-off turns (S1 smoke 13:36, probe 13:38: "none" -> 0 reasoning tokens, full replies).
An empty reply is retried (fresh sample) up to EMPTY_RETRIES times, then raises EmptyReply (run fails loudly).

Recall embedder (vendored RAG store, arms A0/A/B/P): local bge-small via bge_embed_fn (order Do 3).
Metric embedder (UAE-Large-V1) is not used here; it is used by omega_collapse.eval.
"""
import os
import time

DS_MODEL = "deepseek/deepseek-v4-flash-0731"
STATS = {"calls": 0, "retries": 0, "empty": 0, "length_cut": 0, "reasoning_tokens": 0,
         "prompt_tokens": 0, "completion_tokens": 0}
EMPTY_RETRIES = 3
STATS_PATH = None   # if set (s1_run), STATS is dumped here after every call so killed runs keep usage counts


def _dump_stats():
    if not STATS_PATH:
        return
    import json
    tmp = STATS_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(dict(STATS, t=round(time.time(), 1)), f)
    os.replace(tmp, STATS_PATH)
NO_REASONING = {"reasoning_effort": "none"}


class EmptyReply(RuntimeError):
    pass


class _RetryCompletions:
    def __init__(self, inner, tries=8):
        self.inner, self.tries = inner, tries

    def create(self, **kw):
        eb = dict(kw.pop("extra_body", None) or {})
        eb.update(NO_REASONING)
        kw["extra_body"] = eb
        for _ in range(EMPTY_RETRIES + 1):
            r = self._create(**kw)
            if (r.choices[0].message.content or "").strip():
                return r
        raise EmptyReply(f"{EMPTY_RETRIES + 1} empty replies in a row from {kw.get('model')}")

    def _create(self, **kw):
        import openai
        delay = 2.0
        for i in range(self.tries):
            try:
                r = self.inner.create(**kw)
                STATS["calls"] += 1
                u = getattr(r, "usage", None)
                if u is not None:
                    STATS["prompt_tokens"] += u.prompt_tokens or 0
                    STATS["completion_tokens"] += u.completion_tokens or 0
                    d = getattr(u, "completion_tokens_details", None)
                    STATS["reasoning_tokens"] += (getattr(d, "reasoning_tokens", 0) or 0) if d else 0
                if r.choices[0].finish_reason == "length":
                    STATS["length_cut"] += 1
                if not (r.choices[0].message.content or "").strip():
                    STATS["empty"] += 1
                _dump_stats()
                return r
            except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError,
                    openai.InternalServerError) as e:
                if i == self.tries - 1:
                    raise
                STATS["retries"] += 1
                time.sleep(delay)
                delay = min(delay * 2, 60)


class _Chat:
    def __init__(self, c):
        self.completions = _RetryCompletions(c.chat.completions)


class _Client:
    def __init__(self, c):
        self.chat = _Chat(c)


def install_chat(base_url=None, key_env="EMBEDDING_API_KEY"):
    from openai import OpenAI
    from simulation import llm_clients
    url = base_url or os.environ["EMBEDDING_BASE_URL"]
    key = os.environ.get(key_env)
    if not key:
        raise RuntimeError(f"{key_env} not set (hive endpoint key)")
    llm_clients.DEEP_CLIENT = _Client(OpenAI(api_key=key, base_url=url, timeout=120, max_retries=0))
    return url


_BGE = {}


def bge_embed_fn(text):
    """text -> list[float] (384-d, normalized) from the local pinned bge-small (S0d venv)."""
    if "m" not in _BGE:
        from omega_collapse.memgoal.embed import BgeEmbedder
        _BGE["m"] = BgeEmbedder()
    return _BGE["m"].embed([text])[0].tolist()
