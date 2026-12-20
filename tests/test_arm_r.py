"""Arm R (order t-2026-12-16-omega-collapse-arm-r-eval, Do 1 / Acceptance 1, Useless-if 2; review 1 findings 1 and 2).

Arm R is D2's adapter (omega_harness/drive.py) with only the kind choice replaced (omega_harness/drive_hook.py). The
parity tests run the D2 hook and the R hook side by side on the same utterances, sensors and core, force R's kind to
D2's, and require everything else to be identical. Offline, mock LLM; the v2_native variant runs when the GoalChainer
v2 runtime is on the host.
"""
import inspect
import json
import os
import random
from collections import Counter

import pytest

import dthin_golden as G
from omega_collapse.memgoal import moves as M
from omega_collapse.memgoal.agenda import Agenda
from omega_collapse.memgoal.embed import HashEmbedder
from omega_collapse.memgoal.extractor import AgendaExtractor, MockLLM
from omega_harness import drive as D
from omega_harness import drive_hook as H

V2_OK = os.path.exists(os.environ.get("GC_V2_PYTHON", D.DEFAULT_V2_PYTHON))


# ── D-thin unchanged ──
def test_dthin_output_byte_identical_to_base():
    """Acceptance 1: D-thin's outputs hash exactly as at the base commit (golden written before any arm R change)."""
    import subprocess
    import sys
    golden = json.loads(G.GOLDEN.read_text())
    assert golden["code_dirty_at_write"] is False
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, str(G.HERE / "dthin_golden.py")], capture_output=True, text=True, env=env,
                       cwd=str(G.ROOT), timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout[r.stdout.index("{"):])
    assert got["smoke"] == golden["smoke"]
    assert got["harness"] == golden["harness"]


# ── R is D2's adapter with one method replaced ──
def test_random_kind_drive_replaces_only_the_kind_choice():
    assert issubclass(H.RandomKindDrive, D.Drive)
    own = {k for k in vars(H.RandomKindDrive) if not k.startswith("__")}
    assert own == {"review"}                       # decide, observe, attempt, targets, status: Drive's own code
    assert H.ARM_DRIVES == {"D2": D.Drive, "R": H.RandomKindDrive}
    h = _hook("R")
    assert all(type(d.targets) is D.TargetChooser for d in h.drives.values())   # per-agent chooser, D2's class
    assert len({id(d.targets) for d in h.drives.values()}) == 3


def test_choose_kind_signature_and_uniformity():
    assert list(inspect.signature(H.choose_kind_uniform).parameters) == ["admissible", "rng"]
    rng = random.Random(1)
    adm = ("objection", "develop_neglected", "predict")
    c = Counter(H.choose_kind_uniform(adm, rng) for _ in range(30000))
    assert set(c) == set(adm)
    assert all(abs(v / 30000 - 1 / 3) < 0.015 for v in c.values())
    assert H.choose_kind_uniform((), rng) is None


# ── fixtures: a fixed utterance stream, deterministic sensors, a recording core ──
WORDS = ("magnetite", "stars", "smell", "wind", "infrasound", "landmarks", "polarisation", "coastlines")


def _utts(rounds=6):
    out, t = [], 0
    for r in range(1, rounds + 1):
        for j, spk in enumerate("abc"):
            w = WORDS[(t * 3 + j) % len(WORDS)]
            if t % 5 == 4:
                text = f"Question: does {w} matter at night?"
            elif t % 7 == 6 and t > 3:
                text = f"Objection to P{1 + t % 3}: {w} fails over open sea."
            else:
                text = f"I propose that birds use {w} in round {r}."
            out.append({"round": r, "turn": t, "speaker": spk, "text": text})
            t += 1
    return out


def sensors_a(agent, utt, agenda):
    k = sum(map(ord, agent)) + utt["turn"]
    return {"novelty": (k * 7 % 10) / 10, "coherence": (k * 3 % 10) / 10, "uptake": (k % 4) / 4,
            "closure": (k * 5 % 9) / 9}


def sensors_b(agent, utt, agenda):
    return {n: 1.0 - x for n, x in sensors_a(agent, utt, agenda).items()}


class Mem:
    def items(self, agent):
        return [("earlier point one", 0.9), ("earlier point two", 0.1), ("earlier point three", 0.5)]


class Recorder:
    """Wraps a core and records every call the drive makes to it (stream, op, arguments; ids/timestamps kept)."""

    def __init__(self, core):
        self.core, self.calls, self.name = core, [], core.name

    def __getattr__(self, op):
        f = getattr(self.core, op)

        def call(*a, **kw):
            self.calls.append((op, json.dumps([a, kw], sort_keys=True, default=str)))
            return f(*a, **kw)
        return call


def _hook(arm, seed=5, sensors=sensors_a, core=None, memory=None):
    core = core if core is not None else D.ReferenceCore()
    return H.DriveHook(["a", "b", "c"], AgendaExtractor(MockLLM(), Agenda(), embedder=HashEmbedder()),
                       memory=memory if memory is not None else Mem(), arm=arm, seed=seed, sensors=sensors,
                       core=core)


def _drive(h, rounds=6):
    """Feed the stream; after each round every agent decides (rounds 2..rounds+1). Returns the moves."""
    out = []
    utts = _utts(rounds)
    for r in range(1, rounds + 1):
        for u in [u for u in utts if u["round"] == r]:
            h.after_utterance(u)
        for a in "abc":
            out.append(h.choose_move(a, r + 1))
    return out


def _strip(m):
    if m is None:
        return None
    d = m.to_dict()
    d.pop("scores")
    return d


def _paired(core_factory, monkeypatch, rounds=6):
    """Run D2, then R with its kind forced to D2's kind decision by decision; return both hooks, moves, cores."""
    cd, cr = Recorder(core_factory()), Recorder(core_factory())
    sens_d, sens_r = [], []

    def spy(store):
        def s(agent, utt, agenda):
            store.append((agent, utt["turn"], sorted((a.id, a.kind, a.status) for a in agenda.atoms.values())))
            return sensors_a(agent, utt, agenda)
        return s
    hd = _hook("D2", core=cd, sensors=spy(sens_d))
    md = _drive(hd, rounds)
    d2_kinds = [x.get("kind") for x in hd.log if x["event"] == "move"]
    forced = iter(d2_kinds)
    asked = []

    def force(admissible, rng):
        k = next(forced)
        asked.append((tuple(admissible), k))
        assert k is None or k in admissible
        return k
    monkeypatch.setattr(H, "choose_kind_uniform", force)
    hr = _hook("R", core=cr, sensors=spy(sens_r))
    mr = _drive(hr, rounds)
    return hd, hr, md, mr, cd, cr, sens_d, sens_r, asked


def _assert_parity(hd, hr, md, mr, cd, cr, sens_d, sens_r, asked):
    ld = [x for x in hd.log if x["event"] == "move"]
    lr = [x for x in hr.log if x["event"] == "move"]
    assert len(ld) == len(lr) == len(asked) and sum(m is not None for m in md) >= 8
    assert [_strip(m) for m in md] == [_strip(m) for m in mr]           # same kinds, targets, texts, tasks
    for x, y in zip(ld, lr):
        for k in ("round", "agent", "kind", "targets", "admissible", "forbidden", "core_proposal", "failed"):
            assert x[k] == y[k], (k, x, y)
    assert sens_d == sens_r                                             # the sensors ran identically
    assert cd.calls == cr.calls                                         # identical core traffic: open, observe,
    assert {op for op, _ in cd.calls} >= {"open", "observe", "review", "attempt"}    # review, attempt
    for a in "abc":
        assert hd.drives[a].targets.last_used == hr.drives[a].targets.last_used     # same cooldown state
    assert Counter(x["kind"] for x in ld if x["kind"]).keys().__len__() >= 3


def test_r_matches_d2_except_kind_choice_reference_core(monkeypatch):
    """Finding 1: with R's kind forced to D2's, the two arms are indistinguishable (moves, targets, sensors, core)."""
    _assert_parity(*_paired(D.ReferenceCore, monkeypatch))


@pytest.mark.skipif(not V2_OK, reason="GoalChainer v2 runtime not on this host")
def test_r_matches_d2_except_kind_choice_v2_native(monkeypatch, tmp_path):
    """Finding 1, with D2's real core (GoalChainer v2 over the omega-d2-gc-v1 runner)."""
    made = []

    def core():
        d = tmp_path / f"s{len(made)}"
        d.mkdir()
        c = D.V2NativeCore(store_dir=str(d))
        made.append(c)
        return c
    try:
        res = _paired(core, monkeypatch, rounds=3)
        hd, hr, md, mr, cd, cr = res[:6]
        ld = [x for x in hd.log if x["event"] == "move"]
        lr = [x for x in hr.log if x["event"] == "move"]
        assert [_strip(m) for m in md] == [_strip(m) for m in mr]
        assert [(x["admissible"], x["targets"], x["core_proposal"]) for x in ld] == \
               [(x["admissible"], x["targets"], x["core_proposal"]) for x in lr]
        assert not any(x["failed"] for x in ld + lr)
        assert sum(m is not None for m in mr) >= 4
    finally:
        for c in made:
            c.close()


def test_kind_choice_is_blind_beyond_admissible_set(monkeypatch):
    """Useless-if 2: the kind chooser gets the admissible kinds and its RNG, nothing else. Two R runs whose sensor
    levels are opposite (so D2's core proposes differently) and whose STI differs draw the same kind sequence."""
    seen = []
    real = H.choose_kind_uniform

    def spy(*args, **kw):
        seen.append((args, kw))
        return real(*args, **kw)
    monkeypatch.setattr(H, "choose_kind_uniform", spy)
    runs = []
    for sens, sti in ((sensors_a, 7.0), (sensors_b, 0.1)):
        h = _hook("R", sensors=sens)
        h.x.agenda.tick = lambda rnd, _a=h.x.agenda, _s=sti: [setattr(x, "sti", _s * (1 + sum(map(ord, x.id)) % 3))
                                                             for x in _a.atoms.values()]
        _drive(h)
        runs.append([x for x in h.log if x["event"] == "move"])
    assert [x["kind"] for x in runs[0]] == [x["kind"] for x in runs[1]]
    assert [x["core_proposal"] for x in runs[0]] != [x["core_proposal"] for x in runs[1]]   # the core saw the levels
    assert seen and all(len(a) == 2 and not kw for a, kw in seen)
    assert all(isinstance(a[0], tuple) and set(a[0]) <= set(D.KINDS) and isinstance(a[1], random.Random)
               for a, _ in seen)


# ── failure accounting (finding 2) ──
class BoomExtractor(AgendaExtractor):
    def extract(self, utt):
        raise RuntimeError("extractor down")


def test_extractor_failure_counts_as_failed_turn(tmp_path):
    """The reviewer's reproduction: an extractor exception followed by a decision is a failed controller turn."""
    from omega_harness import s2_eval as S
    h = H.DriveHook(["a", "b", "c"], BoomExtractor(MockLLM(), Agenda(), embedder=HashEmbedder()), memory=Mem(),
                    arm="R", core=D.ReferenceCore())
    h.after_utterance({"round": 1, "turn": 0, "speaker": "a", "text": "I propose that birds use magnetite."})
    h.choose_move("b", 2)
    assert [x["event"] for x in h.log] == ["extract_failed", "move"]
    assert h.controller_turns() == {"turns": 1, "failed": 1, "holds": 1, "upstream_failures": 1}
    (tmp_path / "controller_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in h.log))
    ct = S.controller_turns(tmp_path)
    assert (ct["turns"], ct["failed"]) == (1, 1)


def test_sensor_failure_and_trailing_failures_count():
    def bad(agent, utt, agenda):
        if utt["turn"] == 1:
            raise ValueError("sensor down")
        return sensors_a(agent, utt, agenda)
    h = _hook("D2", sensors=bad)
    h.after_utterance({"round": 1, "turn": 0, "speaker": "a", "text": "I propose that birds use magnetite."})
    h.choose_move("a", 2)
    h.after_utterance({"round": 2, "turn": 1, "speaker": "b", "text": "I propose that birds use stars."})
    h.choose_move("b", 2)
    h.choose_move("c", 2)
    ct = h.controller_turns()
    assert (ct["turns"], ct["failed"], ct["upstream_failures"]) == (3, 1, 3)     # one failed call per agent, one turn
    ev = [{"event": "move"}, {"event": "extract_failed"}]
    assert H.count_controller_turns(ev) == {"turns": 2, "failed": 1, "holds": 0, "upstream_failures": 1}


def test_failed_decision_is_logged_and_counted():
    h = _hook("R")
    h.after_utterance({"round": 1, "turn": 0, "speaker": "a", "text": "I propose that birds use magnetite."})

    class Boom:
        def items(self, agent):
            raise RuntimeError("engine down")
    h.memory = Boom()
    assert h.choose_move("b", 2) is None
    assert h.controller_turns() == {"turns": 1, "failed": 1, "holds": 0, "upstream_failures": 0}
    assert "engine down" in h.log[-1]["error"]


def test_seeded_reproducible():
    def seq(seed):
        h = _hook("R", seed=seed)
        return [(m.kind, tuple(m.target_ids)) if m else None for m in _drive(h)]
    assert seq(1) == seq(1)
    assert seq(1) != seq(2)


# ── end to end on the vendored scaffold, mock LLM ──
class MeterMock(MockLLM):
    usage = {"prompt_tokens": 0, "completion_tokens": 0}


def _run_arm(tmp_path, arm, memory_factory, rounds=8, seed=3):
    from simulation import llm_clients
    from omega_harness.dthin import LazyD2, LazyR, drive_arm_config
    from omega_harness.run import run
    chat, _ = G.install_cue_chat(llm_clients)
    out = tmp_path / f"{arm}_run"
    cls = {"D2": LazyD2, "R": LazyR}[arm]
    lazy = cls(out, "mock-model", llm_factory=lambda m: MeterMock(), seed=seed, embedder_factory=HashEmbedder,
               memory_factory=memory_factory, drive_config={"core": "reference"}, sensors=sensors_a)
    cfg, lazy = drive_arm_config(arm, seed=seed, topic="How do migratory birds find their way?", total_rounds=rounds,
                                 out_dir=str(out), lazy=lazy)
    try:
        run(cfg)
    finally:
        lazy.close()
    recs = [json.loads(l) for l in (out / "transcript.jsonl").read_text().splitlines()]
    log = [json.loads(l) for l in (out / "controller_log.jsonl").read_text().splitlines()]
    return recs, log, lazy, out, chat


def _check_run(recs, log, lazy, arm):
    assert recs and {r["arm"] for r in recs} == {arm}
    moves = [x for x in log if x["event"] == "move"]
    chosen = [x for x in moves if x["move"]]
    assert len(chosen) >= 10 and not any(x["failed"] for x in moves)
    assert not [x for x in log if x["event"] not in ("move", "sensor")]       # no extractor/sensor failure
    assert [x for x in log if x["event"] == "sensor"]                         # sensor records logged (health table)
    kinds = Counter(x["kind"] for x in chosen)
    assert len(kinds) >= 3 and set(kinds) <= set(D.KINDS)
    ag = lazy.hook.x.agenda
    for x in chosen:
        assert x["kind"] in x["admissible"] and x["kind"] not in x["forbidden"]    # D2's deontic filter applied
        assert x["move"]["kind"] == D.KIND_NAMES[x["kind"]]
        if x["kind"] == "objection":
            assert ag.atoms[x["targets"][0]].speaker != x["agent"]              # never against own proposal
    if arm == "R":
        assert {x["chosen_by"] for x in chosen} == {"uniform"}
    assert sum(1 for r in recs if r["move"]) == len(chosen)                    # every move reached a main turn
    ct = lazy.run_flags()["controller_turns"]
    assert (ct["turns"], ct["failed"]) == (len(moves), 0)
    return kinds


def test_arm_r_end_to_end_recency_memory(tmp_path):
    recs, log, lazy, out, chat = _run_arm(tmp_path, "R", lambda d, n: G.RecencyMemory(n))
    kinds = _check_run(recs, log, lazy, "R")
    assert "far_recall" in kinds
    meta = json.loads((out / "omega_run.json").read_text())
    assert meta["arm"] == "R" and meta["move_hook"] == "LazyR"
    tasks = [c.rsplit("\n", 1)[-1] for c in chat.calls if not c.startswith("You are Referee")]
    assert sum(t.startswith(tuple(v.split(" ")[0] for v in M.TEMPLATES.values())) for t in tasks) >= 10


def test_arm_r_end_to_end_wmtm_memory(tmp_path):
    from omega_collapse.memgoal.wmtm_memory import WMTMMemory
    recs, log, lazy, out, _ = _run_arm(tmp_path, "R", lambda d, n: WMTMMemory(d / "armr", n, embedder=HashEmbedder()))
    _check_run(recs, log, lazy, "R")


def test_arm_d2_end_to_end_same_hook(tmp_path):
    recs, log, lazy, out, _ = _run_arm(tmp_path, "D2", lambda d, n: G.RecencyMemory(n))
    _check_run(recs, log, lazy, "D2")
    assert type(lazy.hook) is H.DriveHook and lazy.hook.arm == "D2"


def test_arm_r_same_prompt_preset_as_d():
    from omega_harness.config import arm_config
    from omega_harness.dthin import ARMS, LazyD2, LazyR, arm_r_config, drive_arm_config
    cfg, lazy = arm_r_config(seed=2, topic="T?", out_dir="runs/never")
    d2, lazy2 = drive_arm_config("D2", seed=2, topic="T?", out_dir="runs/never")
    d = arm_config("D", seed=2, topic="T?")
    assert cfg.arm == "R" and isinstance(lazy, LazyR) and ARMS["R"] is LazyR and ARMS["D2"] is LazyD2
    assert d2.arm == "D2" and isinstance(lazy2, LazyD2)
    for c in (cfg, d2):
        assert (c.prompt_suffix, c.packer, c.topic, c.seed) == (d.prompt_suffix, d.packer, d.topic, d.seed)
    assert cfg.move_hook is lazy and cfg.memory_provider is lazy


def test_r_far_recall_topic_gate_production_path():
    """dev-round-6 review 2: arm R picks far_recall text in DriveHook.choose_move; the topic gate filters memory
    items there (off-topic items never recalled; none on topic -> recall unavailable to decide)."""
    sims = {"earlier point one": 0.10, "earlier point two": 0.20, "earlier point three": 0.45}
    h = _hook("R")
    seen = []
    for a, drv in h.drives.items():
        drv.targets.topic_sim = lambda t: sims.get(t, 0.9)
        orig = drv.decide

        def spy(ag, rnd, _o=orig, **kw):
            seen.append(kw.get("recall_available"))
            return _o(ag, rnd, **kw)
        drv.decide = spy
    calls = []
    real = h._recall_text
    h._recall_text = lambda items: (calls.append(list(items)), real(items))[1]
    moves = _drive(h)
    assert seen and all(seen)                                  # one on-topic item -> recall available
    assert all(items == [("earlier point three", 0.5)] for items in calls)
    fr = [r for r in h.log if r.get("event") == "move" and r.get("kind") == "far_recall" and r.get("move")]
    assert all(r["move"]["context_items"] == ["earlier point three"] for r in fr)
    for drv in h.drives.values():
        drv.targets._sim_cache.clear()
    sims["earlier point three"] = 0.44                         # none on topic -> recall unavailable
    seen.clear()
    h2_moves = [h.choose_move(a, 99) for a in ("a", "b", "c")]
    assert seen and not any(seen)
    assert not any(r.get("kind") == "far_recall" for r in h.log[-3:])
