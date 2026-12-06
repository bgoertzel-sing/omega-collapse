"""Mocked end-to-end smoke for arms C and D-thin (order Acceptance 1). No network, no paid calls.

Stands in for S0a's harness only as far as the hooks of docs/INTERFACES.md: 3 agents, random order per round
(seeded), one prompt template for every arm, MemoryProvider.observe/context_for, MoveHook.after_utterance/
choose_move/check. The agent LLM is a deterministic mock that reacts to the user turn, so D's effect is visible.
Usage: python -m omega_collapse.memgoal.smoke --arm D --rounds 10 --out runs/smoke-D
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

from .agenda import Agenda
from .controller import ThinD
from .embed import BgeEmbedder, HashEmbedder
from .extractor import AgendaExtractor, MockLLM
from .scores import Scorer
from .wmtm_memory import WMTMMemory

SYSTEM_B = ("You are {name}, one of three researchers discussing the question: {topic} "
            "Speak in 2-4 sentences. [B's prompt: Ben's goal sentence + the paper's Diversified instruction, "
            "supplied by S0a; held fixed for B, P, C and D]")
DEFAULT_USER = "Continue the discussion."
TOPIC = "How do migratory birds find their way?"
WORDS = ("magnetite", "starlight", "polarized light", "infrasound", "odour plumes", "landmarks", "sun compass",
         "cryptochrome", "wind drift", "learned routes", "genetic programs", "flock leaders")


def build_prompt(system, context, transcript_tail, user_turn):
    """THE prompt template, identical for every arm. Only `context` and `user_turn` may differ between C and D."""
    return (f"SYSTEM:\n{system}\n\nCONTEXT:\n{context or '(none)'}\n\nTRANSCRIPT:\n" +
            "\n".join(f"{u['speaker']}: {u['text']}" for u in transcript_tail) + f"\n\nUSER:\n{user_turn}\n")


class MockAgentLLM:
    """Deterministic agent: picks words by hash of (name, turn) and answers the USER line's move, if any."""

    def __init__(self):
        self.prompts = []

    def complete(self, prompt, name, turn):
        self.prompts.append(prompt)
        h = int(hashlib.sha1(f"{name}:{turn}".encode()).hexdigest(), 16)
        w1, w2 = WORDS[h % len(WORDS)], WORDS[(h // 7) % len(WORDS)]
        user = prompt.rsplit("USER:\n", 1)[1]
        ids = re.findall(r"\b([PQ]\d+)\b", user)
        if user.startswith("Develop") and ids:
            return f"Building on {ids[0]}, I propose that {w1} sets the heading while {w2} corrects it."
        if user.startswith("Connect") and len(ids) >= 2:
            return f"Building on {ids[0]} and building on {ids[1]}, I propose that {w1} and {w2} share one sensor."
        if "prediction" in user and ids:
            return f"Prediction for {ids[0]}: removing {w1} shifts the heading of young birds."
        if "counterexample" in user and ids:
            return f"Objection to {ids[0]}: birds deprived of {w1} still orient by {w2}."
        if user.startswith("Answer") and ids:
            return f"Building on {ids[0]}, I propose that {w1} answers it for night migrants."
        if user.startswith("Relate"):
            return f"I propose that {w1} links back to an earlier point about {w2}."
        if turn % 9 == 8:
            return "P1 is a dead end. Question: what else could set the heading?"
        if turn % 4 == 3:
            return f"I propose that birds rely on {w1}. Question: how would we measure {w2}?"
        return f"I propose that birds rely on {w1} and {w2}."


def run(arm, rounds=10, out="runs/smoke", seed=0, agents=("ada", "bo", "cy"), vendi_threshold=None, div_threshold=None,
        bge=False):
    """bge=True: the real local bge-small model (WMTM's own per-agent EmbedIndex for recall, BgeEmbedder for the
    controller); needs the project venv (scripts/setup_bge_venv.sh) and fails if the model is not cached."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    emb = BgeEmbedder() if bge else HashEmbedder()
    mem = WMTMMemory(out, agents, embedder=None if bge else emb)
    hook = ThinD(agents, emb, AgendaExtractor(MockLLM(), Agenda(), embedder=emb), memory=mem,
                 scorer=Scorer(emb, vendi_threshold=vendi_threshold, div_threshold=div_threshold)) if arm == "D" else None
    llm, rng, transcript, turn = MockAgentLLM(), random.Random(seed), [], 0
    llm.calls = []      # (agent, round, system, ctx_items, mem_ctx, tail, task) per prompt, for the no-leak test
    tf = (out / "transcript.jsonl").open("w")
    for rnd in range(1, rounds + 1):
        order = list(agents)
        rng.shuffle(order)
        for a in order:
            system = SYSTEM_B.format(name=a, topic=TOPIC)
            mv = hook.choose_move(a, rnd) if hook else None
            vis = mv.model_visible() if mv else {"task": DEFAULT_USER, "context_items": []}
            mctx = mem.context_for(a, vis["task"] if mv else (transcript[-1]["text"] if transcript else TOPIC),
                                 hide_round=rnd if mv and mv.hide_current_round else None)
            tail = [u for u in transcript[-6:] if not (mv and mv.hide_current_round and u["round"] == rnd)]
            ctx = "\n".join(x for x in [mctx or ""] + vis["context_items"] if x)
            llm.calls.append((a, rnd, system, list(vis["context_items"]), mctx, list(tail), vis["task"], mv))
            text = llm.complete(build_prompt(system, ctx, tail, vis["task"]), a, turn)
            redo_of = None
            if hook:
                redo = hook.check(a, text)
                if redo is not None:
                    redo_of = {"draft": text, "move": mv.to_dict() if mv else None}
                    mv, vis = redo, redo.model_visible()
                    ctx = "\n".join(x for x in [mctx or ""] + vis["context_items"] if x)
                    llm.calls.append((a, rnd, system, list(vis["context_items"]), mctx, list(tail), vis["task"], mv))
                    text = llm.complete(build_prompt(system, ctx, tail, vis["task"]), a, turn)
            utt = {"run_id": out.name, "arm": arm, "round": rnd, "turn": turn, "speaker": a, "text": text,
                   "move": mv.to_dict() if mv else None, "redo_of": redo_of}
            transcript.append(utt)
            tf.write(json.dumps(utt) + "\n")
            mem.observe_all(utt)
            if hook:
                hook.after_utterance(utt)
            turn += 1
    tf.close()
    flags = {"arm": arm, "rounds": rounds, "seed": seed, "agents": list(agents), **mem.run_flags()}
    if hook:
        flags["priors_final"] = hook.strength
        (out / "controller_log.jsonl").write_text("\n".join(json.dumps(x, default=str) for x in hook.log) + "\n")
        redos = [x for x in hook.log if x["event"] == "redo"]           # S0d Do 1c: redo events per run
        (out / "redo_log.jsonl").write_text("".join(json.dumps(x, default=str) + "\n" for x in redos))
        flags["redo"] = {"triggered": len(redos), "redone": sum(x["redone"] for x in redos)}
    (out / "flags.json").write_text(json.dumps(flags, indent=1, default=str))
    mem.close()
    return {"transcript": transcript, "prompts": llm.prompts, "calls": llm.calls, "hook": hook, "mem": mem, "flags": flags}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["C", "D"], required=True)
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--out", default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--bge", action="store_true", help="real local bge-small (project venv) instead of HashEmbedder")
    a = ap.parse_args()
    r = run(a.arm, a.rounds, a.out or f"runs/smoke-{a.arm}", a.seed, bge=a.bge)
    kinds = [u["move"]["kind"] for u in r["transcript"] if u["move"]]
    print(json.dumps({"arm": a.arm, "turns": len(r["transcript"]), "moves": {k: kinds.count(k) for k in set(kinds)}}))
