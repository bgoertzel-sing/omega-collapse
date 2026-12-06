"""Review 1 finding 2: a provider and a hook written only to docs/INTERFACES.md s1-s3 (the shared contract,
first writer S0b) run end to end on the vendored scaffold through omega_harness.run, offline."""
import json
import os

import fake_openai
from omega_collapse.memgoal.moves import make

ROUNDS = 6


class DocProvider:                      # exactly the s2 surface, nothing vendored
    def __init__(self):
        self.seen, self.queries = {}, []

    def observe(self, agent, utt):
        self.seen.setdefault(agent, []).append(utt["turn"])

    def context_for(self, agent, prompt):
        self.queries.append((agent, prompt))
        return f"CTX-MARK for {agent}"

    def run_flags(self):
        return {"memory": "doc-provider"}


class DocHook:                          # exactly the s3 surface
    def __init__(self):
        self.utts, self.checks = [], 0

    def after_utterance(self, utt):
        self.utts.append(utt)

    def choose_move(self, agent, round):
        return make("Predict", ["a1"], ["MOVE-TASK-MARK birds use magnetism"]) if round % 2 == 0 else None

    def check(self, agent, draft):
        self.checks += 1
        return make("Objection", ["a1"], ["REDO-MARK birds use magnetism"]) if self.checks == 1 else None


def _run(tmp_path, **kw):
    from simulation import llm_clients
    from omega_harness.config import arm_config
    from omega_harness.run import run
    chat, _ = fake_openai.install(llm_clients)
    cfg = arm_config("D", seed=3, topic="How do birds navigate?", total_rounds=ROUNDS,
                     out_dir=str(tmp_path / "d_run"), **kw)
    run(cfg)
    with open(tmp_path / "d_run" / "transcript.jsonl", encoding="utf-8") as f:
        recs = [json.loads(l) for l in f]
    return chat.calls, recs, tmp_path / "d_run"


def test_doc_provider_and_hook_end_to_end(tmp_path):
    mp, hook = DocProvider(), DocHook()
    calls, recs, out = _run(tmp_path, memory_provider=mp, move_hook=hook)
    # s1 records
    keys = {"run_id", "arm", "round", "turn", "speaker", "text", "move"}
    assert recs and all(set(r) == keys for r in recs)
    assert [r["turn"] for r in recs] == list(range(len(recs)))
    assert {r["round"] for r in recs} == set(range(1, ROUNDS + 1)) and recs[0]["arm"] == "D"
    # s2: every agent observes every utterance; context reaches main prompts
    assert len(mp.seen) == 3 and all(v == list(range(len(recs))) for v in mp.seen.values())
    assert sum("CTX-MARK" in c for c in calls) >= ROUNDS * 3
    assert any("MOVE-TASK-MARK" in q for _, q in mp.queries)
    # s3: after_utterance sees every record, move task replaces the user turn, check() redo applied once
    assert hook.utts == recs
    assert any(c.rstrip().endswith("MOVE-TASK-MARK birds use magnetism.") for c in calls)
    assert sum("REDO-MARK" in c for c in calls) == 1
    moved = [r for r in recs if r["move"]]
    # check() runs on every main draft, as in S0b's smoke.py: the first draft (round 1, no move) gets the redo
    assert moved[0]["round"] == 1 and moved[0]["move"]["kind"] == "Objection"
    assert all(r["round"] % 2 == 0 and r["move"]["kind"] == "Predict" for r in moved[1:]) and len(moved) > 1
    assert "Describe what you do next." in "".join(calls)        # odd rounds keep the vendored turn
    flags = json.load(open(out / "omega_run.json"))
    assert flags["memory_provider"] == "DocProvider" and flags["memory_flags"] == {"memory": "doc-provider"}
    assert (out / "transcript.txt").read_text().count("[Round") >= ROUNDS


def test_jsonl_only_leaves_prompts_unchanged(tmp_path):
    """A0 through run(): transcript.jsonl is written, LLM requests equal a run with jsonl off."""
    from simulation import llm_clients
    from omega_harness.config import arm_config
    from omega_harness.run import run
    seqs = []
    for on in (False, True):
        chat, _ = fake_openai.install(llm_clients)
        run(arm_config("A0", seed=5, total_rounds=4, out_dir=str(tmp_path / f"a0_{on}"), write_jsonl=on))
        seqs.append(chat.calls)
    assert seqs[0] == seqs[1]
    assert not (tmp_path / "a0_False" / "transcript.jsonl").exists()
    assert (tmp_path / "a0_True" / "transcript.jsonl").read_text().count("\n") > 4
    assert (tmp_path / "a0_False" / "transcript.txt").read_bytes() == (tmp_path / "a0_True" / "transcript.txt").read_bytes()


class HoldProvider(DocProvider):        # main's s2 surface (S0d Do 1a): context_for(agent, prompt, hide_round=None)
    def __init__(self):
        super().__init__()
        self.holds = []

    def context_for(self, agent, prompt, hide_round=None):
        self.holds.append((agent, prompt, hide_round))
        return f"CTX-MARK for {agent}"


class CollapseHook(DocHook):            # every even-round move is in collapse mode (move.hide_current_round)
    def choose_move(self, agent, round):
        if round % 2:
            return None
        m = make("Predict", ["a1"], ["MOVE-TASK-MARK birds use magnetism"])
        m.hide_current_round = True
        return m

    def check(self, agent, draft):
        return None


def test_collapse_mode_passes_hide_round(tmp_path):
    """Merge of main (S0d Do 1a, INTERFACES s3): a collapse-mode move makes the harness call
    context_for(..., hide_round=round); other turns keep the two-argument s2 call (hide_round None here)."""
    mp, hook = HoldProvider(), CollapseHook()
    _, recs, _ = _run(tmp_path, memory_provider=mp, move_hook=hook)
    held = [h for h in mp.holds if h[2] is not None]
    assert held and all(r % 2 == 0 for _, _, r in held)
    assert all("MOVE-TASK-MARK" in q for _, q, _ in held)
    assert all(h[2] is None for h in mp.holds if "MOVE-TASK-MARK" not in h[1])
    assert len(held) == 3 * (ROUNDS // 2)          # every agent's main turn in every even round
    assert sum(r["move"] is not None for r in recs) == len(held)
