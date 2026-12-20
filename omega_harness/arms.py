"""Arm builders shared by the S1/S2 run drivers (s1_run: hive endpoint, $0; s1_oa: OpenAI, metered).

Side-effect-free at import (no environment keys are set here), so the paid driver can use the same arm construction
as the development driver: each arm is built identically apart from the LLM client (llm_factory).
Moved unchanged from omega_harness/s1_run.py (which re-exports these names); llm_factory added (None = the lazy
hook's default client, as before)."""
import os

from .config import arm_config

# ───────────────────────── arm C's memory provider ─────────────────────────
class LazyC:
    """Arm C on the vendored scaffold: per-agent WMTM memory (docs/INTERFACES.md s2), no move hook. The agent names
    exist only after runner.main() starts, so WMTMMemory is built at the first call, as dthin.LazyD builds its memory
    (WMTMMemory(<run>/<arm dir>, names), bge-small recall). memory_factory (mock runs): (run_dir, names) -> provider."""

    def __init__(self, run_dir, memory_factory=None):
        from pathlib import Path
        self.run_dir, self.memory_factory, self.mem = Path(run_dir), memory_factory, None

    def _build(self):
        if self.mem is not None:
            return
        from . import shared
        names = list(shared._STATE["names"])
        if len(names) < 2:
            raise RuntimeError(f"agent names unknown at first call: {names}")
        if self.memory_factory is not None:
            self.mem = self.memory_factory(self.run_dir, names)
        else:
            from omega_collapse.memgoal.wmtm_memory import WMTMMemory
            self.mem = WMTMMemory(self.run_dir / "armc", names)

    def observe(self, agent, utt):
        self._build(); self.mem.observe(agent, utt)

    def context_for(self, agent, prompt, hide_round=None):
        self._build(); return self.mem.context_for(agent, prompt, hide_round=hide_round)

    def run_flags(self):
        return dict(self.mem.run_flags() or {}) if self.mem is not None else {}

    def close(self):
        if self.mem is not None and hasattr(self.mem, "close"):
            self.mem.close()


# ───────────────────────── one builder per arm ─────────────────────────
# Each builder: (a, out, kw, mock) -> (RunConfig, lazy or None). kw = the run's common RunConfig keywords; mock = None
# (real run) or tests/s1_mock (the mock parts only; the builder and the arm's config are the same).
def _plain(arm):
    def build(a, out, kw, mock):
        return arm_config(arm, topic=None if arm == "A0" else a.topic, **kw), None
    return build


def _llm_factory(a):
    """The extractor LLM factory a driver passes on its args (a.llm_factory; s1_oa: metered gpt-4o-mini on
    api.openai.com). None (s1_run) = the lazy hook's default HiveChatLLM on the hive endpoint, as before."""
    return getattr(a, "llm_factory", None)


def _build_c(a, out, kw, mock):
    lazy = LazyC(out, memory_factory=mock.memory_factory("armc") if mock else None)
    return arm_config("C", topic=a.topic, memory_provider=lazy, **kw), lazy


def _build_d(a, out, kw, mock):
    from .dthin import LazyD
    if mock:
        LazyD = mock.lazy_d(LazyD)
    lazy = LazyD(out, a.model) if mock else LazyD(out, a.model, llm_factory=_llm_factory(a))
    return arm_config("D", topic=a.topic, memory_provider=lazy, move_hook=lazy, **kw), lazy


def _build_d2(a, out, kw, mock):
    from omega_collapse.memgoal.drive_controller import LazyD2
    if mock:
        LazyD2 = mock.lazy_d2(LazyD2, a.mock)
    extra = {} if mock else {"llm_factory": _llm_factory(a)}       # the mock class sets its own MockLLM
    lazy = LazyD2(out, a.model, seed=a.seed, topic=a.topic, **extra)
    return arm_config("D2", topic=a.topic, memory_provider=lazy, move_hook=lazy, **kw), lazy


def r_drive_config(out, core=None):
    """Arm R's drive config in a CLI run: D2_DRIVE_DEFAULTS (dthin.LazyR's default) with the v2 stores in the run
    folder (<run>/armr/v2, as D2's LazyD2 keeps them in <run>/d2/v2) instead of a fresh /tmp directory per agent.
    core: None = the default (v2_native); mock runs may name the reference core."""
    dc = {"store_dir": os.path.join(out, "armr", "v2"), "stderr_dir": os.path.join(out, "armr")}
    if core is not None:
        dc["core"] = core
    return dc


def _mkdirs_at_first_call(lazy, *dirs):
    """omega_harness.run refuses a run folder that is not empty (fix 2a), so the R stores' folder is made at the hook's
    first call (when the drives and their cores are built), not before the run."""
    build_ = lazy._build

    def _build():
        for d in dirs:
            os.makedirs(d, exist_ok=True)
        build_()
    lazy._build = _build
    return lazy


def _build_r(a, out, kw, mock):
    from .dthin import arm_r_config
    dc = r_drive_config(out, core=a.mock if mock else None)
    lazy = mock.lazy_r(out, a.model, seed=a.seed, topic=a.topic, drive_config=dc) if mock else None
    rest = {k: v for k, v in kw.items() if k != "seed"}           # arm_r_config takes the seed by name
    cfg, lazy = arm_r_config(seed=a.seed, topic=a.topic, model=a.model, drive_config=dc, lazy=lazy,
                             llm_factory=None if mock else _llm_factory(a), **rest)
    return cfg, _mkdirs_at_first_call(lazy, dc["store_dir"])


ARMS = {   # arm -> (builder recorded in flags.json, label, builder)
    "A0": ("omega_harness.config.arm_config", "A0", _plain("A0")),
    "A": ("omega_harness.config.arm_config", "A", _plain("A")),
    "B": ("omega_harness.config.arm_config", "B", _plain("B")),
    "P": ("omega_harness.config.arm_config", "P (diversity packer)", _plain("P")),
    "C": ("omega_harness.config.arm_config + omega_harness.s1_run.LazyC", "C (WMTM memory)", _build_c),
    "D": ("omega_harness.config.arm_config + omega_harness.dthin.LazyD", "D-thin", _build_d),
    "D2": ("omega_harness.config.arm_config + omega_collapse.memgoal.drive_controller.LazyD2", "D2 (GoalChainer v2)",
           _build_d2),
    "R": ("omega_harness.dthin.arm_r_config", "R (uniform kind choice on D2's adapter and sensors)", _build_r),
}


def build(arm, a, out, kw, mock=None):
    """(cfg, lazy, builder name) for an arm; an unknown arm is an error."""
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm!r}: one of {sorted(ARMS)}")
    name, _label, fn = ARMS[arm]
    cfg, lazy = fn(a, out, kw, mock)
    if cfg.arm != arm:
        raise RuntimeError(f"builder {name} returned arm {cfg.arm!r} for {arm!r}")
    return cfg, lazy, name

