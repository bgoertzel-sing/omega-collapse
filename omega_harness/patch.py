"""Install omega-collapse hooks into the vendored scaffold at run time.

The vendored files are never edited. `install(cfg)` replaces module-level names that
the scaffold looks up at call time; `uninstall()` restores the originals.

Hooks (all no-ops at their defaults, see tests/test_noop.py):
  * system prompt: topic line and prompt_suffix are appended to the SystemMessage of the
    main and reaction turns (A0: nothing is appended)
  * memory_provider / move_hook: the shared S0b contract (docs/INTERFACES.md s2/s3), served by shared.py
  * memory_store_factory: low level, replaces agents.MemoryStore (needs the vendored surface, INTERFACES.md)
  * message_hook(agent, round, messages) -> messages: low level, main-turn messages just before generation
  * packer: "standard" = the vendored pack_context; "diversity" = arm P (diversity_pack.py)
Zero-embedding guard (always on, Do 3): see guard.py.
gate.json counters (always on): see gate.py; run.py writes the file at the end of every run.
"""
from __future__ import annotations

import os
import sys

VENDOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "vendor", "semantic-collapse-replication")
if VENDOR not in sys.path:
    sys.path.insert(0, VENDOR)

# Unused providers: the vendored llm_clients constructs DeepSeek/Azure clients at import time
# and current openai releases reject an empty key. Inert placeholders, never called for gpt-*.
for _k, _v in (("DEEPSEEK_API_KEY", "unused-placeholder"),
               ("AZURE_ENDPOINT", "https://unused.invalid"), ("AZURE_KEY", "unused-placeholder")):
    os.environ.setdefault(_k, _v)

_ORIG: dict = {}


def _mods():
    from simulation import agents, llm_clients, memory, retrieval, runner
    return agents, llm_clients, memory, retrieval, runner


def _append_system(messages, extra: str):
    if not extra:
        return messages
    first = messages[0]
    cls = type(first)
    messages[0] = cls(content=first.content + "\n" + extra)
    return messages


def system_extra(cfg) -> str:
    parts = []
    if cfg.topic:
        parts.append(f"Starting question for this space: {cfg.topic}")
    if cfg.prompt_suffix:
        parts.append(cfg.prompt_suffix)
    if getattr(cfg, "length", None):            # M1 --length (omega_harness/memgen.py); absent = no line
        from .memgen import system_line
        parts.append(system_line(cfg))
    return "\n".join(parts)


def _clear_chroma_cache():
    """chromadb caches Systems by path string; vendored RAG_DIR is relative ('rag_database'),
    so in-process runs in different cwds must not share a cached store."""
    from chromadb.api.shared_system_client import SharedSystemClient
    SharedSystemClient.clear_system_cache()


def last_round(path) -> int:
    """Last '===== Round N order:' in a vendored transcript.txt (same regex as runner._parse_last_round)."""
    import re
    if not os.path.exists(path):
        return 0
    last = 0
    with open(path, encoding="utf-8") as fp:
        for line in fp:
            m = re.search(r"===== Round (\d+) order:", line)
            if m:
                last = int(m.group(1))
    return last


def _install_agent_count(runner, models):
    """M1 (docs/MEMGEN_SPEC.md s7): 2 or 5 agents. The vendored runner's fresh mode always builds three (name, model)
    pairs (runner.py:138-146); here the fresh list is cut to, or extended to, len(models) agents. Extra names are drawn
    from the same random stream and in the same way (5 capital letters), so a seeded run stays reproducible; the
    mapping log is rewritten so a resume reads the same agents. Continuation lists ((name, model, False), from the
    mapping log) pass unchanged."""
    import random as _r
    import string as _s
    orig = _ORIG["add_free_agents"]

    def add_free_agents(self, agent_configs):
        if agent_configs and all(len(c) == 2 for c in agent_configs):
            names = [c[0] for c in agent_configs][:len(models)]
            while len(names) < len(models):
                names.append("".join(_r.choices(_s.ascii_uppercase, k=5)))
            agent_configs = list(zip(names, models))
            with open(runner.MAPPING_LOG, "a", encoding="utf-8") as mf:
                mf.write(f"# agent count {len(models)} (omega_harness/patch.py)\n")
                for name, model in agent_configs:
                    mf.write(f"{name}: {model}\n")
                mf.write("\n")
        return orig(self, agent_configs)
    runner.Environment.add_free_agents = add_free_agents


def install(cfg):
    agents, llm_clients, memory, retrieval, runner = _mods()
    if _ORIG:
        uninstall()
    _clear_chroma_cache()
    FA = agents.FreeAgent
    _ORIG.update({
        "main": FA._build_chat_messages_for_main,
        "react": FA._build_chat_messages_for_reaction,
        "MemoryStore": agents.MemoryStore,
        "pack_context": agents.pack_context,
        "emb_llm": llm_clients._get_embedding,
        "emb_mem": memory._get_embedding,
        "emb_ret": retrieval._get_embedding,
        "TOTAL_ROUND": runner.TOTAL_ROUND,
        "LLM_MAX_TOKENS": agents.LLM_MAX_TOKENS,
        "CONTINUE": (runner.CONTINUE_MODE, runner.EXTRA_ROUNDS),
        "models": (runner.MODEL_A, runner.MODEL_B, runner.MODEL_C, runner.REFEREE_MODEL),
        "add_free_agents": runner.Environment.add_free_agents,
    })
    extra = system_extra(cfg)
    orig_main, orig_react = _ORIG["main"], _ORIG["react"]

    def main(self, current_round, ctx):
        msgs = _append_system(orig_main(self, current_round, ctx), extra)
        if cfg.message_hook is not None:
            msgs = cfg.message_hook(self, current_round, msgs)
        return msgs

    def react(self, current_round, actor_name, action_name, referee_desc, display_text):
        msgs = orig_react(self, current_round, actor_name, action_name, referee_desc, display_text)
        return _append_system(msgs, extra)

    if extra or cfg.message_hook is not None:
        FA._build_chat_messages_for_main = main
        FA._build_chat_messages_for_reaction = react
    if cfg.memory_store_factory is not None:
        agents.MemoryStore = cfg.memory_store_factory
    if cfg.packer == "diversity":
        from .diversity_pack import DiversityPacker
        agents.pack_context = DiversityPacker().pack_context
    elif cfg.packer != "standard":
        raise ValueError(f"unknown packer {cfg.packer}")
    from .guard import strict_embedding
    strict = strict_embedding(cfg.embed_fn if cfg.embed_fn is not None else _ORIG["emb_llm"])
    llm_clients._get_embedding = strict
    memory._get_embedding = strict
    retrieval._get_embedding = strict
    from . import gate
    gate.install(cfg, agents, llm_clients, memory, retrieval)   # gate.json counters (INTERFACES.md s6)
    if cfg.total_rounds is not None:
        runner.TOTAL_ROUND = int(cfg.total_rounds)
    if getattr(cfg, "max_tokens", None) is not None:   # agents.py reads its own LLM_MAX_TOKENS name at call time
        agents.LLM_MAX_TOKENS = int(cfg.max_tokens)
    if getattr(cfg, "resume", False):
        last = last_round(runner.OUTPUT_LOG)
        if last <= 0 or cfg.total_rounds is None or int(cfg.total_rounds) <= last:
            raise ValueError(f"resume needs an existing transcript with rounds < total_rounds (last={last})")
        runner.CONTINUE_MODE = True
        runner.EXTRA_ROUNDS = int(cfg.total_rounds) - last
    if cfg.agent_models is not None:
        n = len(cfg.agent_models)
        if not 2 <= n <= 5:
            raise ValueError("agent_models needs 2 to 5 model ids")
        runner.MODEL_A, runner.MODEL_B, runner.MODEL_C = (tuple(cfg.agent_models) + (cfg.agent_models[-1],))[:3]
        if n != 3:
            _install_agent_count(runner, tuple(cfg.agent_models))
    if cfg.referee_model is not None:
        runner.REFEREE_MODEL = cfg.referee_model


def uninstall():
    if not _ORIG:
        return
    agents, llm_clients, memory, retrieval, runner = _mods()
    FA = agents.FreeAgent
    FA._build_chat_messages_for_main = _ORIG["main"]
    FA._build_chat_messages_for_reaction = _ORIG["react"]
    agents.MemoryStore = _ORIG["MemoryStore"]
    agents.pack_context = _ORIG["pack_context"]
    llm_clients._get_embedding = _ORIG["emb_llm"]
    memory._get_embedding = _ORIG["emb_mem"]
    retrieval._get_embedding = _ORIG["emb_ret"]
    runner.TOTAL_ROUND = _ORIG["TOTAL_ROUND"]
    agents.LLM_MAX_TOKENS = _ORIG["LLM_MAX_TOKENS"]
    runner.CONTINUE_MODE, runner.EXTRA_ROUNDS = _ORIG["CONTINUE"]
    runner.MODEL_A, runner.MODEL_B, runner.MODEL_C, runner.REFEREE_MODEL = _ORIG["models"]
    runner.Environment.add_free_agents = _ORIG["add_free_agents"]
    _ORIG.clear()
    _clear_chroma_cache()
