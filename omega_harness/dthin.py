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


# ───────────────────────── arms D2 and R on D2's adapter (t-2026-12-16-omega-collapse-arm-r-eval, review 1) ─────────────────────────
class LazyDrive(LazyD):
    """Arm D2 or arm R on the vendored scaffold: the same WMTM memory, bge embedder and agenda extractor as LazyD,
    with the move hook omega_harness.drive_hook.DriveHook. D2 and R differ only in the drive class (drive.Drive vs
    drive_hook.RandomKindDrive, i.e. only in the kind choice); everything else, including drive_config (the core),
    the sensors and the seed, is passed identically. LazyD itself is unchanged.

    drive_config: drive.Drive.from_config keys (default drive_hook.D2_DRIVE_DEFAULTS: the v2_native core);
    sensors: sensors(agent, utt, agenda) -> {need: level} (D2's sensors; None = no need levels observed);
    embedder_factory / memory_factory (tests, mock runs): () -> embedder and (run_dir, names) -> memory provider;
    None = BgeEmbedder() and WMTMMemory(run_dir / <arm>, names), as LazyD."""

    ARM = "D2"

    def __init__(self, run_dir, model, llm_factory=None, seed=0, embedder_factory=None, memory_factory=None,
                 drive_config=None, sensors=None):
        super().__init__(run_dir, model, llm_factory=llm_factory)
        self.seed, self.embedder_factory, self.memory_factory = seed, embedder_factory, memory_factory
        self.drive_config, self.sensors = drive_config, sensors

    def _build(self):
        if self.mem is not None:
            return
        from . import shared
        from .drive_hook import DriveHook
        from omega_collapse.memgoal.agenda import Agenda
        from omega_collapse.memgoal.extractor import AgendaExtractor
        names = list(shared._STATE["names"])
        if len(names) < 2:
            raise RuntimeError(f"agent names unknown at first call: {names}")
        if self.embedder_factory is not None:
            emb = self.embedder_factory()
        else:
            from omega_collapse.memgoal.embed import BgeEmbedder
            emb = BgeEmbedder()
        self.llm = self.llm_factory(self.model) if self.llm_factory else HiveChatLLM(self.model)
        if self.memory_factory is not None:
            self.mem = self.memory_factory(self.run_dir, names)
        else:
            from omega_collapse.memgoal.wmtm_memory import WMTMMemory
            self.mem = WMTMMemory(self.run_dir / f"arm{self.ARM.lower()}", names)
        self.hook = DriveHook(names, AgendaExtractor(self.llm, Agenda(), embedder=emb), memory=self.mem,
                              arm=self.ARM, seed=self.seed, drive_config=self.drive_config, sensors=self.sensors)

    def run_flags(self):
        f = super().run_flags()
        if self.hook is not None:
            f["controller_turns"] = self.hook.controller_turns()
            f["drive_arm"], f["drive_seed"] = self.ARM, self.seed
            f["drive_config"] = dict(self.hook.drive_config)
            f["drive_status"] = self.hook.status()
            f["sensor_thresholds"] = self.hook.thresholds_ref()     # file behind the "fired" flags, by sha256
        return f

    def close(self):
        """Writes controller_log.jsonl (every decision and every extractor/sensor failure; S2's engine-failure count
        reads it) and closes the drives' cores."""
        if self.hook is not None:
            self.run_dir.mkdir(parents=True, exist_ok=True)
            with open(self.run_dir / "controller_log.jsonl", "w", encoding="utf-8") as f:
                for rec in self.hook.log:
                    f.write(json.dumps(rec, default=str) + "\n")
            self.hook.close()
        super().close()


class LazyD2(LazyDrive):
    ARM = "D2"


class LazyR(LazyDrive):
    ARM = "R"


# Arm registry for the S2 arms built in this module (config.arm_config covers A0/A/B/P/C/D and is frozen here).
# D2 and R = B's prompt (Ben's goal sentence + Diversified), WMTM memory, and the DriveHook move hook; arm labels
# "D2" / "R" in transcript.jsonl and omega_run.json.
def drive_arm_config(arm, *, seed=0, topic=None, model="gpt-4o-mini", llm_factory=None, lazy=None, drive_config=None,
                     sensors=None, **kw):
    """RunConfig for arm D2 or R (same preset as arm D: B's prompt suffix, standard packer) plus its lazy hook.
    Returns (cfg, lazy); the caller closes lazy after the run."""
    import dataclasses
    from .config import arm_config
    out = kw.get("out_dir", "runs/tmp")
    lazy = lazy or {"D2": LazyD2, "R": LazyR}[arm](out, model, llm_factory=llm_factory, seed=seed,
                                                    drive_config=drive_config, sensors=sensors)
    cfg = arm_config("D", seed=seed, topic=topic, memory_provider=lazy, move_hook=lazy, **kw)
    return dataclasses.replace(cfg, arm=arm), lazy


def arm_r_config(**kw):
    return drive_arm_config("R", **kw)


ARMS = {"D": LazyD, "D2": LazyD2, "R": LazyR}
