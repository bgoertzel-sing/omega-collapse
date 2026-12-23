"""Agent names with 2, 3 and 5 agents, fresh and resumed (t-2026-12-23-omega-collapse-memgen-pilot, answer 1).

omega_harness.run installs patch.py and then shared.py; the names shared.py stores must be the agents that speak, not
the 3 the vendored runner draws first. Offline: arm R end to end with a fake chat, mock extractor, RecencyMemory.
"""
import json

import pytest

import dthin_golden as G
from omega_collapse.memgoal.embed import HashEmbedder
from test_arm_r import MeterMock, sensors_a

TOPIC = "How do migratory birds find their way?"


def _run(out, n, rounds, monkeypatch, **kw):
    """One arm R run through omega_harness.run.run -> names stored, given to the memory, with a drive; transcript."""
    from simulation import llm_clients
    from omega_harness import shared
    from omega_harness.dthin import LazyR, drive_arm_config
    from omega_harness.run import run
    G.install_cue_chat(llm_clients)
    seen = {}

    def memory(run_dir, names):
        seen["memory"] = list(names)
        return G.RecencyMemory(names)
    uninstall = shared.uninstall

    def spy(*a):
        seen["stored"] = list(shared._STATE["names"])
        return uninstall(*a)
    lazy = LazyR(out, "mock-model", llm_factory=lambda m: MeterMock(), seed=3, embedder_factory=HashEmbedder,
                 memory_factory=memory, drive_config={"core": "reference"}, sensors=sensors_a)
    cfg, lazy = drive_arm_config("R", seed=3, topic=TOPIC, total_rounds=rounds, out_dir=str(out), lazy=lazy,
                                 agent_models=("gpt-4o-mini",) * n, **kw)
    with monkeypatch.context() as m:
        m.setattr(shared, "uninstall", spy)
        try:
            run(cfg)
        finally:
            seen["drives"] = list(lazy.hook.drives) if lazy.hook is not None else None
            lazy.close()
    recs = [json.loads(l) for l in (out / "transcript.jsonl").read_text(encoding="utf-8").splitlines()]
    return seen, recs


def _check(seen, speakers, n):
    assert len(speakers) == n
    for what in ("stored", "memory", "drives"):
        assert sorted(seen[what]) == speakers, what       # none missing, none extra, none twice


@pytest.mark.parametrize("n", [2, 3, 5])
def test_names_memories_and_drives_are_the_speakers(tmp_path, monkeypatch, n):
    out = tmp_path / "run"
    seen, recs = _run(out, n, 2, monkeypatch)
    speakers = sorted({r["speaker"] for r in recs})
    _check(seen, speakers, n)
    for rounds in (4, 5):                                 # resumed, then resumed again
        seen, recs = _run(out, n, rounds, monkeypatch, resume=True)
        assert max(r["round"] for r in recs) == rounds
        assert sorted({r["speaker"] for r in recs if r["round"] == rounds}) == speakers
        _check(seen, speakers, n)
