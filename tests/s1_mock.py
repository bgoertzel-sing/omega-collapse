"""Mock parts for "python -m omega_harness.s1_run --mock [v2_native|reference]" (offline, no network, no LLM, $0).

s1_run builds every arm with its own builder (s1_run.ARMS); in a mock run this module supplies only what stands in
for the models and the embedder, the same parts each arm's own mock uses:
- agents and referee: the fake OpenAI clients of tests/fake_openai.py with the cue-phrase agent of
  tests/dthin_golden.py, key="stable" (the filler words hash the agent-call index, the speaker line and the user turn,
  never WMTM's clock-dependent context, so a mock run gives the same bytes on every host and PYTHONHASHSEED);
- extractor: omega_collapse.memgoal.extractor.MockLLM;
- embeddings: HashEmbedder, for the sensors and the agenda (C, D, D2, R) and for WMTM recall when the mock memory is
  WMTM; the vendored RAG uses fake_openai's embedder;
- memory (C, D, D2, R), --mock-memory: "recency" (default) = dthin_golden.RecencyMemory, deterministic; "wmtm" =
  WMTMMemory(<run>/<arm dir>, names, embedder=HashEmbedder()), the real memory with hash recall. WMTM reads the wall
  clock: item utilities decay in real seconds, and FarRecall picks among the above-median-utility items, so a WMTM mock
  run is not byte-reproducible (two 20-round R mock runs with the same code diverged at round 20, a FarRecall item;
  results/arm_cli/README.md). The reproducible mock runs (the R mock's digest) therefore use "recency", as the D-thin
  golden does (dthin_golden.py);
- drive core (D2, R): the one named by --mock (v2_native = GoalChainer v2, as the real runs; or reference);
- M1 options (omega_harness/memgen.py): PlanChat wraps the cue-phrase agent and acts only when a request carries an
  M1 instruction, so a mock run without --plan/--length is byte for byte as before. It plays a model that follows
  them: a main turn whose last line is "Begin your message with this exact sentence: <fact>" gets a reply that starts
  with <fact> followed by the cue-phrase reply; a request whose system prompt holds the long length line gets the
  cue-phrase reply repeated to LONG_WORDS words. The harness only adds the instructions and checks the reply; the
  text is the (mock) model's. OMEGA_MOCK_PLANT=ignore (reply without the fact) or alter (the fact sentence changed)
  plays a model that does not follow the instruction (tests of the refusal); ignore_first_N ignores the first N
  requests for each fact and then follows it (tests of the harness's re-asking).
D-thin: dthin.LazyD with LazyD._build's WMTM memory and ThinD, the embedder and extractor swapped as above.
D2: memgoal LazyD2 with LazyD2._build's WMTM memory and DriveD2 (calibrated NeedSensors on the run topic), the
embedder, extractor and core swapped as in drive_controller.mock_run.
R: dthin.LazyR with embedder_factory / memory_factory / llm_factory, as tools/s2_eval/arm_r_mock.py.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _p in (str(HERE), str(ROOT), str(ROOT / "vendor" / "semantic-collapse-replication")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

EMBEDDER = "hash-bow (omega_collapse.memgoal.embed.HashEmbedder; mock)"
CHAT_KEY = "stable"
MEMORIES = ("recency", "wmtm")
CHAT = None
MEMORY = "recency"
TURNOVER = True          # WMTM wm_turnover in the mock R and D2, as in real runs; False only to test the memory check
TIMING_KEYS = ("decide_s",)          # D2's controller log: wall-clock seconds per decision, not behaviour


def install(key=None, memory="recency", turnover=True):
    """Fake OpenAI clients with the cue-phrase agent, and the mock memory; returns the endpoint label for flags.json."""
    global CHAT, MEMORY, TURNOVER
    if memory not in MEMORIES:
        raise ValueError(f"mock memory {memory!r}: one of {MEMORIES}")
    MEMORY, TURNOVER = memory, bool(turnover)
    from simulation import llm_clients
    import dthin_golden as G
    CHAT, _ = G.install_cue_chat(llm_clients, key=key or CHAT_KEY)
    from types import SimpleNamespace
    llm_clients.GPT_CLIENT = SimpleNamespace(chat=SimpleNamespace(completions=PlanChat(CHAT)))
    return f"mock: tests/fake_openai + tests/dthin_golden.CueChat(key={CHAT.key!r})"


LONG_WORDS = 290


class PlanChat:
    """The cue-phrase agent, following M1's fact and length instructions when a request has them (see above)."""

    def __init__(self, cue):
        self.cue = cue

    def create(self, *a, **kw):
        r = self.cue.create(*a, **kw)
        text = self.cue.inner.calls[-1]
        from omega_harness.memgen import FACT_INSTRUCTION, FACT_INSTRUCTION_LONG, LENGTHS
        if text.startswith("You are Referee") or (FACT_INSTRUCTION not in text and FACT_INSTRUCTION_LONG not in text
                                                   and "Length: write" not in text):
            return r
        out = r.choices[0].message.content
        if LENGTHS["long"]["instruction"] in text:
            words = out.split()
            out = " ".join((words * (LONG_WORDS // len(words) + 1))[:LONG_WORDS])
        last = text.rsplit("\n", 1)[-1]
        instr = next((i for i in (FACT_INSTRUCTION_LONG, FACT_INSTRUCTION) if last.startswith(i)), None)
        if instr is not None:
            fact = last[len(instr):]
            if os.environ.get("OMEGA_MOCK_REQLOG"):        # tests: which fact line the harness sent (no reply text)
                with open(os.environ["OMEGA_MOCK_REQLOG"], "a", encoding="utf-8") as f:
                    f.write(json.dumps({"long": instr == FACT_INSTRUCTION_LONG, "line": last}) + "\n")
            mode = os.environ.get("OMEGA_MOCK_PLANT", "comply")
            if mode.startswith("ignore_first_"):
                _ASKED[fact] = _ASKED.get(fact, 0) + 1
                mode = "ignore" if _ASKED[fact] <= int(mode[len("ignore_first_"):]) else "comply"
            if mode == "comply":
                out = fact + " " + out
            elif mode == "alter":
                out = fact[:-1] + " today. " + out
        r.choices[0].message.content = out
        return r


_ASKED: dict = {}          # OMEGA_MOCK_PLANT=ignore_first_N: requests seen per fact


def describe(core):
    mem = ("tests/dthin_golden.RecencyMemory (deterministic)" if MEMORY == "recency"
           else "WMTMMemory with HashEmbedder recall (wall-clock dependent)")
    return {"chat": f"tests/dthin_golden.CueChat(key={CHAT.key!r}) over tests/fake_openai.FakeChat" if CHAT else None,
            "extractor": "omega_collapse.memgoal.extractor.MockLLM", "embedder": EMBEDDER,
            "vendored_embedder": "tests/fake_openai.FakeEmbed", "drive_core": core, "memory": MEMORY,
            "memory_provider": mem}


def _mock_llm():
    from omega_collapse.memgoal.extractor import MockLLM

    class MeterMock(MockLLM):
        usage = {"prompt_tokens": 0, "completion_tokens": 0}
    return MeterMock()


def llm_factory(model):
    return _mock_llm()


def memory_factory(subdir):
    """(run_dir, names) -> the mock memory: RecencyMemory(names), or WMTMMemory(run_dir / subdir, names) with
    HashEmbedder recall (MEMORY, set by install)."""
    def make(run_dir, names):
        if MEMORY == "recency":
            import dthin_golden as G
            return G.RecencyMemory(names)
        from omega_collapse.memgoal.embed import HashEmbedder
        from omega_collapse.memgoal.wmtm_memory import WMTMMemory
        return WMTMMemory(Path(run_dir) / subdir, names, embedder=HashEmbedder(),
                          wm_turnover=TURNOVER and subdir in ("armr", "d2"))
    return make


def lazy_d(base):
    """dthin.LazyD with its own _build (WMTMMemory(<run>/dthin) + ThinD), HashEmbedder and MockLLM swapped in."""
    class MockLazyD(base):
        def __init__(self, run_dir, model, llm_factory=llm_factory):
            super().__init__(run_dir, model, llm_factory=llm_factory)

        def _build(self):
            if self.mem is not None:
                return
            from omega_harness import shared
            from omega_collapse.memgoal.agenda import Agenda
            from omega_collapse.memgoal.controller import ThinD
            from omega_collapse.memgoal.embed import HashEmbedder
            from omega_collapse.memgoal.extractor import AgendaExtractor
            names = list(shared._STATE["names"])
            if len(names) < 2:
                raise RuntimeError(f"agent names unknown at first call: {names}")
            emb = HashEmbedder()
            self.llm = self.llm_factory(self.model)
            self.mem = memory_factory("dthin")(self.run_dir, names)
            self.hook = ThinD(names, emb, AgendaExtractor(self.llm, Agenda(), embedder=emb), memory=self.mem)
    return MockLazyD


def lazy_d2(base, core):
    """memgoal LazyD2 with its own _build (WMTMMemory(<run>/d2) + DriveD2 with the default calibrated sensors on the
    run topic), HashEmbedder, MockLLM and the given core swapped in (as drive_controller.mock_run)."""
    class MockLazyD2(base):
        def __init__(self, run_dir, model, **kw):
            super().__init__(run_dir, model, llm_factory=llm_factory, core_config={"core": core}, **kw)

        def _build(self):
            if self.mem is not None:
                return
            from omega_harness import shared
            from omega_collapse.memgoal.agenda import Agenda
            from omega_collapse.memgoal.drive_controller import DriveD2
            from omega_collapse.memgoal.embed import HashEmbedder
            from omega_collapse.memgoal.extractor import AgendaExtractor
            names = list(shared._STATE["names"])
            if len(names) < 2:
                raise RuntimeError(f"agent names unknown at first call: {names}")
            Path(self.core_config["store_dir"]).mkdir(parents=True, exist_ok=True)
            emb = HashEmbedder()
            self.llm = self.llm_factory(self.model)
            self.mem = memory_factory("d2")(self.run_dir, names)
            self.hook = DriveD2(names, emb, AgendaExtractor(self.llm, Agenda(), embedder=emb), memory=self.mem,
                                core_config=self.core_config, seed=self.seed, explore_rate=self.explore_rate,
                                sensors=self.sensors, topic=self.topic)
    return MockLazyD2


def lazy_r(out, model, *, seed, topic, drive_config):
    """dthin.LazyR with the mock factories (tools/s2_eval/arm_r_mock.py's); sensors=None: D2's calibrated sensors."""
    from omega_collapse.memgoal.embed import HashEmbedder
    from omega_harness.dthin import LazyR
    return LazyR(out, model, llm_factory=llm_factory, seed=seed, embedder_factory=HashEmbedder,
                 memory_factory=memory_factory("armr"), drive_config=drive_config, topic=topic)


# ───────────────────────── run digest ─────────────────────────
CONTROLLER_LOGS = ("controller_log.jsonl", "d2/controller_log.jsonl")


def run_digest(run_dir, rounds=None) -> dict:
    """sha256 of a mock run's behaviour: transcript.jsonl and the controller log (if any) and one digest over both.
    Lines are kept byte for byte, except that a controller-log line carrying a timing key (TIMING_KEYS: D2's decide_s)
    is re-serialised without it. rounds=N: only records of rounds 1..N."""
    import json
    run_dir = Path(run_dir)

    def lines(p):
        if not p.exists():
            return None
        out = []
        for line in p.read_text(encoding="utf-8").splitlines(keepends=True):
            rec = json.loads(line)
            if rounds is not None and rec.get("round", 0) > rounds:
                continue
            if any(k in rec for k in TIMING_KEYS):
                line = json.dumps({k: v for k, v in rec.items() if k not in TIMING_KEYS}) + "\n"
            out.append(line)
        return "".join(out).encode()
    parts = {"transcript.jsonl": lines(run_dir / "transcript.jsonl")}
    for name in CONTROLLER_LOGS:
        b = lines(run_dir / name)
        if b is not None:
            parts[name] = b
    res = {k: hashlib.sha256(v).hexdigest() for k, v in parts.items()}
    res["digest"] = hashlib.sha256("\n".join(f"{k} {v}" for k, v in sorted(res.items())).encode()).hexdigest()
    if rounds is not None:
        res["rounds"] = rounds
    return res


# ───────────────────────── the same arm built by its own module (not through s1_run) ─────────────────────────
def module_run(arm, out, core="reference", memory="recency", seed=7, rounds=3,
               topic="How do migratory birds find their way?"):
    """Arm B, P, C, D, D2 or R as its own module builds it (config.arm_config with the arm's lazy hook, or
    dthin.arm_r_config), with this module's mock parts. Run it in a fresh interpreter (as the CLI runs): the vendored
    agent names come from the seeded global random, and first-time imports may draw from it."""
    from omega_harness.config import arm_config
    from omega_harness.run import run
    install(memory=memory)
    out = Path(out)
    kw = dict(seed=seed, total_rounds=rounds, out_dir=str(out))
    lazy = None
    if arm in ("B", "P"):
        cfg = arm_config(arm, topic=topic, **kw)
    elif arm == "C":
        from omega_harness.s1_run import LazyC
        lazy = LazyC(out, memory_factory=memory_factory("armc"))
        cfg = arm_config("C", topic=topic, memory_provider=lazy, **kw)
    elif arm == "D":
        from omega_harness.dthin import LazyD
        lazy = lazy_d(LazyD)(out, "mock-model")
        cfg = arm_config("D", topic=topic, memory_provider=lazy, move_hook=lazy, **kw)
    elif arm == "D2":
        from omega_collapse.memgoal.drive_controller import LazyD2
        lazy = lazy_d2(LazyD2, core)(out, "mock-model", seed=seed, topic=topic)
        cfg = arm_config("D2", topic=topic, memory_provider=lazy, move_hook=lazy, **kw)
    elif arm == "R":
        from omega_harness.dthin import arm_r_config
        stores = out.parent / f"{out.name}_v2_stores"      # outside the run folder: run() wants it empty
        stores.mkdir(parents=True, exist_ok=True)
        lazy = lazy_r(out, "mock-model", seed=seed, topic=topic, drive_config={"core": core, "store_dir": str(stores)})
        cfg, lazy = arm_r_config(seed=seed, topic=topic, total_rounds=rounds, out_dir=str(out), lazy=lazy)
    else:
        raise ValueError(f"unknown arm {arm!r}")
    try:
        run(cfg)
    finally:
        if lazy is not None:
            lazy.close()


if __name__ == "__main__":
    # python tests/s1_mock.py digest RUN_DIR [ROUNDS]  |  python tests/s1_mock.py module ARM OUT [CORE [MEMORY]]
    import json
    if sys.argv[1] == "digest":
        print(json.dumps(run_digest(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None), indent=1))
    elif sys.argv[1] == "module":
        module_run(sys.argv[2], sys.argv[3], *sys.argv[4:6])
    else:
        raise SystemExit(f"unknown command {sys.argv[1]!r}")
