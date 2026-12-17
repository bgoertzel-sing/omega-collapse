"""D-thin output fingerprint (order t-2026-12-16-omega-collapse-arm-r-eval, Acceptance 1).

Two offline D-thin runs, both deterministic and mock-only (no network, no paid calls):
- smoke: omega_collapse.memgoal.smoke.run("D") with the HashEmbedder and the extractor's MockLLM (real WMTM memory);
- harness: arm D (LazyD + ThinD) on the vendored scaffold through omega_harness.run, with the fake OpenAI clients of
  tests/fake_openai.py, the extractor MockLLM, the HashEmbedder and RecencyMemory below in place of WMTM.
WMTM reads the wall clock (time budgets, refresh intervals in wmtm/api.py), so its recall context, and through the
fake chat client everything downstream of it, varies between identical runs. The fingerprint therefore hashes only
what WMTM cannot reach in the smoke run (transcript, controller and redo logs: the mock agent ignores the context),
and swaps WMTM for a deterministic recency memory in the harness run. ThinD, the agenda, the extractor, moves.py,
LazyD's s2/s3 methods and the harness adapter are the real code in both.
Every output that carries the controller's behaviour is hashed (sha256 of the bytes). The golden hashes in
tests/fixtures/dthin_golden.json were written by "python tests/dthin_golden.py --write" at the base commit
(before any arm R change); tests/test_arm_r.py recomputes them and asserts byte identity.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GOLDEN = HERE / "fixtures" / "dthin_golden.json"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def smoke_fingerprint(tmp: Path) -> dict:
    from omega_collapse.memgoal import smoke
    out = tmp / "smoke_D"
    r = smoke.run("D", rounds=12, out=str(out), seed=0)
    assert sum(1 for u in r["transcript"] if u["move"]) > 10
    return {"transcript.jsonl": _sha(out / "transcript.jsonl"),
            "controller_log.jsonl": _sha(out / "controller_log.jsonl"),
            "redo_log.jsonl": _sha(out / "redo_log.jsonl")}


class RecencyMemory:
    """Deterministic MemoryProvider (s2 surface + items()): the last 4 utterances an agent heard, newest last."""

    def __init__(self, agents):
        self.heard = {a: [] for a in agents}

    def observe(self, agent, utt):
        self.heard.setdefault(agent, []).append(utt["text"])

    def observe_all(self, utt):
        for a in self.heard:
            self.observe(a, utt)

    def context_for(self, agent, prompt, hide_round=None):
        return "\n".join(self.heard.get(agent, [])[-4:]) or None

    def items(self, agent):
        return [(t, 1.0 / (i + 1)) for i, t in enumerate(reversed(self.heard.get(agent, [])[-8:]))]

    def run_flags(self):
        return {"memory": "recency-4"}

    def close(self):
        pass


def _det_lazy(base):
    """LazyD (or a subclass) whose _build uses the HashEmbedder and RecencyMemory; everything else is LazyD's."""
    class Det(base):
        def _build(self):
            if self.mem is not None:
                return
            from omega_harness import shared
            from omega_collapse.memgoal.agenda import Agenda
            from omega_collapse.memgoal.controller import ThinD
            from omega_collapse.memgoal.embed import HashEmbedder
            from omega_collapse.memgoal.extractor import AgendaExtractor
            names = list(shared._STATE["names"])
            emb = HashEmbedder()
            self.llm = self.llm_factory(self.model)
            self.mem = RecencyMemory(names)
            self.hook = ThinD(names, emb, AgendaExtractor(self.llm, Agenda(), embedder=emb), memory=self.mem)
    return Det


class CueChat:
    """Fake agent chat: answers the move task with extractor cue phrases (so D's agenda fills), otherwise the
    fake_openai reply.

    key="prompt" (default, the D-thin golden's mode): the filler words hash (sha256) the whole request text. That
    text carries the memory provider's context; WMTM's context holds wall-clock note ids and ages
    ("[recalled from=ep-note-20261217T093157Z age=0m ...]"), so with WMTM memory the filler differs between runs and
    hosts (the R mock diverged at round 1 turn 3). Deterministic only with a deterministic memory (RecencyMemory).
    key="stable" (s1_run --mock, R mock): the filler words hash (sha256) only what does not depend on the clock or the
    host: the index of this agent call (referee calls not counted), the speaker line ("You are X. ...") and the user
    turn (the request's last line: the move task, or the vendored default). The reply still answers the user turn."""

    KEYS = ("prompt", "stable")

    def __init__(self, inner, key="prompt"):
        if key not in self.KEYS:
            raise ValueError(f"CueChat key {key!r}: one of {self.KEYS}")
        self.inner, self.calls, self.key, self.n_agent_calls = inner, inner.calls, key, 0

    def filler_key(self, text):
        if self.key == "prompt":
            return text
        lines = text.split("\n")
        return f"{self.n_agent_calls}\n{lines[0]}\n{lines[-1]}"

    def create(self, model, messages, **kw):
        import re
        from types import SimpleNamespace
        r = self.inner.create(model, messages, **kw)
        text = self.inner.calls[-1]
        if text.startswith("You are Referee"):
            return r
        h = int(hashlib.sha256(self.filler_key(text).encode()).hexdigest()[:8], 16)
        self.n_agent_calls += 1
        w = ("magnetite", "starlight", "infrasound", "odour plumes", "landmarks", "cryptochrome")
        a, b = w[h % 6], w[(h // 6) % 6]
        user = text.rsplit("\n", 1)[-1]
        ids = re.findall(r"\b([PQ]\d+)\b", user)
        if "counterexample" in user and ids:
            out = f"Objection to {ids[0]}: birds without {a} still orient."
        elif "prediction" in user and ids:
            out = f"Prediction for {ids[0]}: removing {a} shifts headings."
        elif ids:
            out = f"Building on {ids[0]}, I propose that {a} and {b} share one sensor."
        elif h % 7 == 3:
            out = "P1 is a dead end. Question: what else sets the heading?"
        else:
            out = f"I propose that birds rely on {a}. Question: how would we measure {b}?"
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=out))])


def install_cue_chat(llm_clients, key="prompt"):
    import fake_openai
    chat, emb = fake_openai.install(llm_clients)
    cue = CueChat(chat, key=key)
    from types import SimpleNamespace
    llm_clients.GPT_CLIENT = SimpleNamespace(chat=SimpleNamespace(completions=cue))
    return cue, emb


def harness_fingerprint(tmp: Path) -> dict:
    from simulation import llm_clients
    from omega_harness.config import arm_config
    from omega_harness.dthin import LazyD
    from omega_harness.run import run
    from omega_collapse.memgoal.extractor import MockLLM
    chat, _ = install_cue_chat(llm_clients)
    out = tmp / "harness_D"
    lazy = _det_lazy(LazyD)(out, "mock-model", llm_factory=lambda m: MockLLM())
    try:
        run(arm_config("D", seed=11, topic="How do migratory birds find their way?", total_rounds=6,
                       out_dir=str(out), memory_provider=lazy, move_hook=lazy))
    finally:
        lazy.close()
    calls = hashlib.sha256("\n\x00\n".join(chat.calls).encode()).hexdigest()
    log = "\n".join(json.dumps(x, default=str, sort_keys=True) for x in lazy.hook.log)
    assert sum(1 for x in lazy.hook.log if x["event"] == "move" and x["move"]) > 5
    return {"transcript.jsonl": _sha(out / "transcript.jsonl"), "transcript.txt": _sha(out / "transcript.txt"),
            "llm_requests": calls, "controller_log": hashlib.sha256(log.encode()).hexdigest()}


def fingerprint(which=("smoke", "harness")) -> dict:
    res = {}
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        try:
            if "smoke" in which:
                res["smoke"] = smoke_fingerprint(Path(d))
            if "harness" in which:
                random.seed(0)
                res["harness"] = harness_fingerprint(Path(d))
        finally:
            os.chdir(old)
    return res


if __name__ == "__main__":
    sys.path[:0] = [str(ROOT), str(ROOT / "vendor" / "semantic-collapse-replication"), str(HERE)]
    os.environ.setdefault("OPENAI_API_KEY", "sk-offline-test-key")
    os.environ.setdefault("DEEPSEEK_API_KEY", "unused-placeholder")
    os.environ.setdefault("AZURE_ENDPOINT", "https://unused.invalid")
    os.environ.setdefault("AZURE_KEY", "unused-placeholder")
    import subprocess
    fp = fingerprint()
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "omega_collapse", "omega_harness"],
                           capture_output=True, text=True).stdout.strip()
    doc = {"base_commit": commit, "code_dirty_at_write": bool(dirty), **fp}
    if "--write" in sys.argv:
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps(doc, indent=1))
