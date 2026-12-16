"""Arm R (order t-2026-12-16-omega-collapse-arm-r-eval, Do 1 / Acceptance 1, Useless-if 2). Offline, mock LLM."""
import inspect
import json
import random
from collections import Counter

import pytest

import dthin_golden as G
from omega_collapse.memgoal import moves as M
from omega_collapse.memgoal.agenda import Agenda, Atom
from omega_collapse.memgoal.embed import HashEmbedder
from omega_collapse.memgoal.extractor import AgendaExtractor, MockLLM


# ── D-thin unchanged ──
def test_dthin_output_byte_identical_to_base():
    """Acceptance 1: D-thin's outputs hash exactly as at the base commit (golden written before any arm R change)."""
    import os
    import subprocess
    import sys
    golden = json.loads(G.GOLDEN.read_text())
    assert golden["code_dirty_at_write"] is False
    # same process setup as when the golden was written (a fresh interpreter running tests/dthin_golden.py)
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, str(G.HERE / "dthin_golden.py")], capture_output=True, text=True, env=env,
                       cwd=str(G.ROOT), timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout[r.stdout.index("{"):])
    assert got["smoke"] == golden["smoke"]
    assert got["harness"] == golden["harness"]


# ── the norm filter ──
def _agenda():
    ag = Agenda()
    for i, (spk, txt) in enumerate([("a", "magnetite sets heading"), ("b", "stars set heading"),
                                    ("b", "smell sets heading"), ("c", "wind sets heading")], 1):
        ag.add(Atom(kind="Proposal", id=f"P{i}", text=txt, speaker=spk, round=1))
    ag.add(Atom(kind="DeadEnd", id="D1", target="P4", speaker="a", round=2))         # P4 dead
    ag.add(Atom(kind="Objection", id="O1", target="P2", text="no", speaker="c", round=2))
    ag.add(Atom(kind="Prediction", id="R1", target="P1", text="pred", speaker="c", round=2))
    q = ag.add(Atom(kind="OpenQuestion", id="Q1", text="what else?", speaker="b", round=1))
    q.status = "stale"
    return ag


def test_norm_filter_dead_end_and_self_objection():
    adm = M.admissible_targets("b", _agenda())
    ids = {k: [tuple(t[0]) for t in v] for k, v in adm.items()}
    assert ids["DevelopNeglected"] == [("P1",), ("P2",), ("P3",)]             # P4 vetoed (DeadEnd)
    assert ids["ConnectClusters"] == [("P1", "P2"), ("P1", "P3"), ("P2", "P3")]
    assert ids["Predict"] == [("P2",), ("P3",)]                                # P1 already predicted
    assert ids["Objection"] == [("P1",)]        # P2, P3 are b's own (forbidden); P2 also objected; P4 dead
    assert ids["ReviveStale"] == [("Q1",)]
    assert "FarRecall" not in adm                                             # no memory
    adm_c = M.admissible_targets("a", _agenda())
    assert [tuple(t[0]) for t in adm_c["Objection"]] == [("P3",)]             # a may not object to its own P1


def test_kind_without_live_target_is_inadmissible():
    ag = Agenda()
    ag.add(Atom(kind="Proposal", id="P1", text="x", speaker="a", round=1))
    adm = M.admissible_targets("a", ag)
    assert set(adm) == {"DevelopNeglected", "Predict"}                         # no pair, no other's proposal, no stale Q
    ag.add(Atom(kind="DeadEnd", id="D1", target="P1", speaker="b", round=2))
    assert M.admissible_targets("a", ag) == {}
    mem = [("earlier point one", 0.9), ("earlier point two", 0.1)]
    assert M.admissible_targets("a", ag, mem) == {}                           # FarRecall needs a live proposal too
    ag.add(Atom(kind="Proposal", id="P2", text="y", speaker="b", round=2))
    adm = M.admissible_targets("a", ag, mem)
    assert [t[1] for t in adm["FarRecall"]] == [["earlier point one"]]        # utility >= median only


# ── the kind choice sees only the admissible set ──
def test_choose_kind_signature_and_uniformity():
    assert list(inspect.signature(M.choose_kind_uniform).parameters) == ["admissible", "rng"]
    rng = random.Random(1)
    adm = ("Objection", "DevelopNeglected", "Predict")
    c = Counter(M.choose_kind_uniform(adm, rng) for _ in range(30000))
    assert set(c) == set(adm)
    assert all(abs(v / 30000 - 1 / 3) < 0.015 for v in c.values())
    assert M.choose_kind_uniform((), rng) is None


def _hook(seed=0, memory=None):
    emb = HashEmbedder()
    return M.ArmR(["a", "b", "c"], AgendaExtractor(MockLLM(), Agenda(), embedder=emb), memory=memory, seed=seed)


def test_kind_choice_is_blind_beyond_admissible_set(monkeypatch):
    """Useless-if 2: the kind chooser is called with the admissible kinds and its RNG, nothing else; and two runs whose
    agendas differ in content but not in the admissible kinds draw the same kind sequence."""
    seen = []
    real = M.choose_kind_uniform

    def spy(*args, **kw):
        seen.append((args, kw))
        return real(*args, **kw)
    monkeypatch.setattr(M, "choose_kind_uniform", spy)
    seqs = []
    for words in (("magnetite", "stars", "smell"), ("cryptochrome", "infrasound", "landmarks")):
        h = _hook(seed=5)
        for t, (spk, w) in enumerate(zip("abc", words)):
            h.after_utterance({"round": 1, "turn": t, "speaker": spk, "text": f"I propose that birds use {w}."})
        h.x.agenda.atoms["P1"].sti = 7.0 if words[0] == "magnetite" else 0.1   # STI differs too
        seqs.append([h.choose_move(a, 2 + r).kind for r in range(10) for a in "abc"])
    assert seqs[0] == seqs[1]
    assert seen and all(len(a) == 2 and not kw for a, kw in seen)
    assert all(isinstance(a[0], tuple) and set(a[0]) <= set(M.MENU) and isinstance(a[1], random.Random)
               for a, _ in seen)


# ── target sampling ──
def test_target_sampler_sti_and_refractory():
    s = M.TargetSampler(seed=0, cooldown=3, tau=1.0)
    cands = [(["P1"], ["x"], 0.0), (["P2"], ["y"], 2.0)]
    w = s.weights("DevelopNeglected", cands, 5)
    assert w[0] > w[1] and w[0] / w[1] == pytest.approx(pytest.importorskip("math").exp(2.0))
    w = s.weights("Objection", cands, 5)
    assert w[1] > w[0]                                                        # Objection seeks attended targets
    s.last_used["P1"] = 4
    assert s.weights("DevelopNeglected", cands, 5)[0] == 0.0                  # refractory
    assert s.weights("DevelopNeglected", cands, 8)[0] > 0.0                   # cooldown over (8 - 4 > 3)
    s.last_used["P2"] = 5
    assert all(x > 0 for x in s.weights("DevelopNeglected", cands, 6))        # all cooling: plain weights
    ids, texts = s.sample("DevelopNeglected", cands, 9)
    assert s.last_used[ids[0]] == 9


# ── end to end on the vendored scaffold, mock LLM ──
class MeterMock(MockLLM):
    usage = {"prompt_tokens": 0, "completion_tokens": 0}


def _run_r(tmp_path, memory_factory, rounds=8, seed=3):
    from simulation import llm_clients
    from omega_harness.dthin import LazyR, arm_r_config
    from omega_harness.run import run
    chat, _ = G.install_cue_chat(llm_clients)
    out = tmp_path / "r_run"
    lazy = LazyR(out, "mock-model", llm_factory=lambda m: MeterMock(), seed=seed,
                 embedder_factory=HashEmbedder, memory_factory=memory_factory)
    cfg, lazy = arm_r_config(seed=seed, topic="How do migratory birds find their way?", total_rounds=rounds,
                             out_dir=str(out), lazy=lazy)
    try:
        run(cfg)
    finally:
        lazy.close()
    recs = [json.loads(l) for l in (out / "transcript.jsonl").read_text().splitlines()]
    log = [json.loads(l) for l in (out / "controller_log.jsonl").read_text().splitlines()]
    return recs, log, lazy, out, chat


def _check_run(recs, log, lazy):
    assert recs and {r["arm"] for r in recs} == {"R"}
    moves = [x for x in log if x["event"] == "move"]
    chosen = [x for x in moves if x["move"]]
    assert len(chosen) >= 10 and not any(x["failed"] for x in moves)
    kinds = Counter(x["move"]["kind"] for x in chosen)
    assert len(kinds) >= 3 and set(kinds) <= set(M.MENU)
    ag = lazy.hook.x.agenda
    for x in chosen:
        assert x["move"]["kind"] in x["admissible"]                            # norm filter applied
        if x["move"]["kind"] == "Objection":
            assert ag.atoms[x["move"]["target_ids"][0]].speaker != x["agent"]  # never against own proposal
    for x in moves:
        if not x["move"]:
            assert x["admissible"] == {} and x["hold"]
    assert sum(1 for r in recs if r["move"]) == len(chosen)                    # every move reached a main turn
    assert lazy.run_flags()["controller_turns"] == {"turns": len(moves), "failed": 0,
                                                    "holds": sum(x["hold"] for x in moves)}
    return kinds


def test_arm_r_end_to_end_recency_memory(tmp_path):
    recs, log, lazy, out, chat = _run_r(tmp_path, lambda d, n: G.RecencyMemory(n))
    kinds = _check_run(recs, log, lazy)
    assert "FarRecall" in kinds
    meta = json.loads((out / "omega_run.json").read_text())
    assert meta["arm"] == "R" and meta["move_hook"] == "LazyR"
    tasks = [c.rsplit("\n", 1)[-1] for c in chat.calls if not c.startswith("You are Referee")]
    assert sum(t.startswith(tuple(v.split(" ")[0] for v in M.TEMPLATES.values())) for t in tasks) >= 10


def test_arm_r_end_to_end_wmtm_memory(tmp_path):
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    recs, log, lazy, out, _ = _run_r(tmp_path, lambda d, n: WMTMMemory(d / "armr", n, embedder=HashEmbedder()))
    _check_run(recs, log, lazy)


def test_arm_r_same_prompt_preset_as_d():
    from omega_harness.config import arm_config
    from omega_harness.dthin import ARMS, LazyR, arm_r_config
    cfg, lazy = arm_r_config(seed=2, topic="T?", out_dir="runs/never")
    d = arm_config("D", seed=2, topic="T?")
    assert cfg.arm == "R" and isinstance(lazy, LazyR) and ARMS["R"] is LazyR
    assert (cfg.prompt_suffix, cfg.packer, cfg.topic, cfg.seed) == (d.prompt_suffix, d.packer, d.topic, d.seed)
    assert cfg.move_hook is lazy and cfg.memory_provider is lazy


def test_failed_decision_is_logged_and_counted():
    h = _hook()
    h.after_utterance({"round": 1, "turn": 0, "speaker": "a", "text": "I propose that birds use magnetite."})

    class Boom:
        def items(self, agent):
            raise RuntimeError("engine down")
    h.memory = Boom()
    assert h.choose_move("b", 2) is None
    assert h.controller_turns() == {"turns": 1, "failed": 1, "holds": 0}
    assert "engine down" in h.log[-1]["error"]


def test_seeded_reproducible():
    def seq(seed):
        h = _hook(seed=seed)
        for t, w in enumerate(("magnetite", "stars", "smell", "wind")):
            h.after_utterance({"round": 1, "turn": t, "speaker": "abc"[t % 3], "text": f"I propose that birds use {w}."})
        return [(m.kind, tuple(m.target_ids)) for m in (h.choose_move(a, 2 + r) for r in range(6) for a in "abc")]
    assert seq(1) == seq(1)
    assert seq(1) != seq(2)
