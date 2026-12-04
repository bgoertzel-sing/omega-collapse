"""Arm D-thin on the vendored scaffold: WMTM memory (s2) + ThinD goal-atom controller (s3), real models.

The vendored runner picks the agent names (random 5-letter strings) inside runner.main(), after the
provider/hook objects must already sit in RunConfig. LazyD defers building WMTMMemory/ThinD until the first
call, taking the names from omega_harness.shared (_STATE["names"], filled by add_free_agents).
Extractor LLM: the agent model on the hive endpoint (JSON mode), as S0b's OpenAIChatLLM with the hive key.
"""
import json
import os
import time
import urllib.request
from pathlib import Path


class HiveChatLLM:
    def __init__(self, model, base_url=None, key_env="EMBEDDING_API_KEY", no_reasoning=True):
        self.model, self.key_env, self.no_reasoning = model, key_env, no_reasoning
        self.url = (base_url or os.environ["EMBEDDING_BASE_URL"]).rstrip("/") + "/chat/completions"
        self.calls, self.usage, self.retries = 0, {"prompt_tokens": 0, "completion_tokens": 0}, 0

    def complete(self, prompt, temperature=0, max_tokens=400, **_):
        req_body = {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "user", "content": prompt}]}
        if self.no_reasoning:   # hive endpoint only; same reason as hive_endpoint.NO_REASONING
            req_body["reasoning_effort"] = "none"
        body = json.dumps(req_body).encode()
        delay = 2.0
        for i in range(8):
            try:
                req = urllib.request.Request(self.url, data=body, headers={
                    "Content-Type": "application/json", "Authorization": "Bearer " + os.environ[self.key_env]})
                d = json.load(urllib.request.urlopen(req, timeout=120))
                self.calls += 1
                for k in self.usage:
                    self.usage[k] += (d.get("usage") or {}).get(k, 0) or 0
                return d["choices"][0]["message"]["content"] or ""
            except Exception as e:      # 429 / 5xx / timeout: back off
                code = getattr(e, "code", None)
                if code is not None and code < 500 and code != 429 or i == 7:
                    raise
                self.retries += 1
                time.sleep(delay)
                delay = min(delay * 2, 60)


class LazyD:
    """One object serving both s2 (memory_provider) and s3 (move_hook) for arm D-thin."""

    def __init__(self, run_dir, model, llm_factory=None):
        self.run_dir, self.model, self.llm_factory = Path(run_dir), model, llm_factory
        self.mem = self.hook = self.llm = None

    def _build(self):
        if self.mem is not None:
            return
        from . import shared
        from omega_collapse.memgoal.agenda import Agenda
        from omega_collapse.memgoal.controller import ThinD
        from omega_collapse.memgoal.embed import BgeEmbedder
        from omega_collapse.memgoal.extractor import AgendaExtractor
        from omega_collapse.memgoal.wmtm_memory import WMTMMemory
        names = list(shared._STATE["names"])
        if len(names) < 2:
            raise RuntimeError(f"agent names unknown at first call: {names}")
        emb = BgeEmbedder()
        self.llm = self.llm_factory(self.model) if self.llm_factory else HiveChatLLM(self.model)
        self.mem = WMTMMemory(self.run_dir / "dthin", names)          # bge-small recall (embedder=None)
        self.hook = ThinD(names, emb, AgendaExtractor(self.llm, Agenda(), embedder=emb), memory=self.mem)

    # s2
    def observe(self, agent, utt):
        self._build(); self.mem.observe(agent, utt)

    def context_for(self, agent, prompt, hide_round=None):
        self._build(); return self.mem.context_for(agent, prompt, hide_round=hide_round)

    def run_flags(self):
        f = self.mem.run_flags() if self.mem is not None and hasattr(self.mem, "run_flags") else {}
        f = dict(f or {})
        if self.llm is not None:
            f.update(extractor_model=self.model, extractor_calls=self.llm.calls, extractor_usage=self.llm.usage)
        return f

    # s3
    def choose_move(self, agent, rnd):
        self._build(); return self.hook.choose_move(agent, rnd)

    def check(self, agent, draft):
        self._build(); return self.hook.check(agent, draft)

    def after_utterance(self, utt):
        self._build(); self.hook.after_utterance(utt)

    def close(self):
        if self.mem is not None and hasattr(self.mem, "close"):
            self.mem.close()
