"""Acceptance 1: hooks are no-ops when unused.

The vendored scaffold is run twice offline with the same seed and deterministic fake OpenAI
clients: once completely unpatched, once through omega_harness with arm A0 defaults (no topic,
no suffix, standard packer, no memory provider, no move hook). transcript.txt must be
byte-identical, and so must every LLM request (system prompt, memory context, user turn).
"""
import os
import random

import pytest

import fake_openai

ROUNDS = 8   # > MAX_ROUNDS_MEMORY (3) so the RAG path is exercised


def _run(tmp, harness: bool):
    from simulation import llm_clients, runner
    from omega_harness import patch
    from omega_harness.config import RunConfig
    chat, emb = fake_openai.install(llm_clients)
    old = os.getcwd()
    os.makedirs(tmp, exist_ok=True)
    os.chdir(tmp)
    saved = runner.TOTAL_ROUND
    try:
        random.seed(7)
        if harness:
            patch.install(RunConfig(arm="A0", seed=7, total_rounds=ROUNDS))
        else:
            runner.TOTAL_ROUND = ROUNDS
        runner.main()
    finally:
        if harness:
            patch.uninstall()
        runner.TOTAL_ROUND = saved
        os.chdir(old)
    with open(os.path.join(tmp, "transcript.txt"), "rb") as f:
        return f.read(), chat.calls, emb.calls


def test_hooks_off_is_byte_identical(tmp_path):
    t0, calls0, e0 = _run(str(tmp_path / "vendored"), harness=False)
    t1, calls1, e1 = _run(str(tmp_path / "harness"), harness=True)
    assert b"===== Round 1 order:" in t0 and f"[Round {ROUNDS}]".encode() in t0
    assert any("[MEMORY" in c or "MEMORY" in c for c in calls0) or e0 > 0
    assert t0 == t1
    assert calls0 == calls1
    assert e0 == e1 and e0 > 0


def test_uninstall_restores_vendored_functions():
    from simulation import agents, llm_clients, memory, retrieval, runner
    from omega_harness import patch
    from omega_harness.config import RunConfig
    before = (agents.FreeAgent._build_chat_messages_for_main, agents.MemoryStore,
              agents.pack_context, llm_clients._get_embedding, memory._get_embedding,
              retrieval._get_embedding, runner.TOTAL_ROUND)
    patch.install(RunConfig(arm="P", topic="t", prompt_suffix="x", packer="diversity",
                            message_hook=lambda a, r, m: m, total_rounds=3))
    patch.uninstall()
    after = (agents.FreeAgent._build_chat_messages_for_main, agents.MemoryStore,
             agents.pack_context, llm_clients._get_embedding, memory._get_embedding,
             retrieval._get_embedding, runner.TOTAL_ROUND)
    assert before == after


def test_hooks_on_change_prompt(tmp_path):
    """Sanity: the same harness with a topic and suffix does change the system prompt."""
    from simulation import llm_clients, runner
    from omega_harness import patch
    from omega_harness.config import RunConfig
    chat, _ = fake_openai.install(llm_clients)
    seen = []

    def move_hook(agent, rnd, msgs):
        seen.append((agent.name, rnd))
        return msgs
    old = os.getcwd(); os.chdir(tmp_path)
    try:
        random.seed(7)
        patch.install(RunConfig(arm="B", topic="Why do tides lag the moon?", prompt_suffix="SUFFIX-X",
                                message_hook=move_hook, total_rounds=2))
        runner.main()
    finally:
        patch.uninstall(); os.chdir(old)
    mains = [c for c in chat.calls if not c.startswith("You are Referee")]
    assert mains and all("Why do tides lag the moon?" in c and "SUFFIX-X" in c for c in mains)
    assert len(seen) == 6   # 3 agents x 2 rounds, called before every main-turn generation
