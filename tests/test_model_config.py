"""Agent/referee models and the embedder are configurable; uninstall restores the vendored values."""
import os
import random

import numpy as np

import fake_openai

CALLS = []


def local_embed(text):
    CALLS.append(text)
    rng = np.random.default_rng(abs(hash(text)) % (2 ** 32))
    v = rng.normal(size=64)
    return (v / np.linalg.norm(v)).tolist()


def test_models_and_embedder_override(tmp_path):
    from simulation import llm_clients, runner
    from omega_harness import patch
    from omega_harness.config import RunConfig
    chat, emb = fake_openai.install(llm_clients)
    before = (runner.MODEL_A, runner.MODEL_B, runner.MODEL_C, runner.REFEREE_MODEL)
    CALLS.clear()
    old = os.getcwd(); os.chdir(tmp_path)
    try:
        random.seed(7)
        patch.install(RunConfig(arm="A0", total_rounds=2, agent_models=("gpt-a", "gpt-b", "gpt-c"),
                                referee_model="gpt-ref", embed_fn=local_embed))
        assert (runner.MODEL_A, runner.MODEL_B, runner.MODEL_C, runner.REFEREE_MODEL) == ("gpt-a", "gpt-b", "gpt-c", "gpt-ref")
        runner.main()
    finally:
        patch.uninstall(); os.chdir(old)
    assert (runner.MODEL_A, runner.MODEL_B, runner.MODEL_C, runner.REFEREE_MODEL) == before
    used = set(chat.models)
    assert used and used <= {"gpt-a", "gpt-b", "gpt-c", "gpt-ref"} and "gpt-ref" in used
    assert CALLS and emb.calls == 0   # every embedding went through the local embedder
