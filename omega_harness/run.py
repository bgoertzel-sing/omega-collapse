"""Run one arm of the vendored scaffold.

usage: python -m omega_harness.run --arm A0 --seed 1 --out runs/a0_s1 [--topic "..."] [--rounds N]

The scaffold writes transcript.txt (paper format), 3agents_models.txt, <NAME>_log.txt and
rag_database/ in the current directory, so each run gets its own out dir. The API key is read
from the environment (OPENAI_API_KEY) or from --key-file; it is never written anywhere.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random

from . import patch
from .config import RunConfig, arm_config


def _chroma_lookup():
    from chromadb import PersistentClient
    from simulation.config import RAG_DIR
    client = PersistentClient(path=RAG_DIR)

    def look(agent, ids):
        got = client.get_or_create_collection(name=agent, metadata={"hnsw:space": "cosine"}).get(
            ids=ids, include=["embeddings"])
        return {i: list(e) for i, e in zip(got["ids"], got["embeddings"])}
    return look


@contextlib.contextmanager
def _cwd(path):
    old = os.getcwd()
    os.makedirs(path, exist_ok=True)
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)


def run(cfg: RunConfig) -> str:
    out = os.path.abspath(cfg.out_dir)
    # S1 fix 2a: never restart into a used out dir (stale chroma store, appended transcript.jsonl).
    if not cfg.resume and os.path.lexists(out) and (not os.path.isdir(out) or os.listdir(out)):
        if not cfg.overwrite:
            raise FileExistsError(f"out dir {out} exists and is not empty; pick a new one or pass overwrite=True / --overwrite")
        import shutil
        shutil.rmtree(out) if os.path.isdir(out) else os.remove(out)
    with _cwd(out):
        random.seed(cfg.seed)
        patch.install(cfg)
        try:
            from simulation import agents, environment, runner
            from . import shared
            if getattr(cfg, "plan", None):      # M1 plants: installed before shared, so shared's wrappers wrap these
                from . import memgen
                memgen.install(cfg, agents, environment)
            if cfg.write_jsonl or cfg.memory_provider is not None or cfg.move_hook is not None:
                run_id = os.path.basename(os.path.normpath(out))
                shared.install(cfg, agents, environment, run_id, "transcript.jsonl")
            if cfg.packer == "diversity":
                from .diversity_pack import DiversityPacker
                agents.pack_context = DiversityPacker(emb_lookup=_chroma_lookup()).pack_context
            with open("omega_run.json", "w", encoding="utf-8") as f:
                json.dump({"arm": cfg.arm, "seed": cfg.seed, "topic": cfg.topic,
                           "packer": cfg.packer, "prompt_suffix": cfg.prompt_suffix,
                           "total_rounds": cfg.total_rounds,
                           "memory_provider": type(cfg.memory_provider).__name__ if cfg.memory_provider is not None else None,
                           "move_hook": type(cfg.move_hook).__name__ if cfg.move_hook is not None else None,
                           "memory_flags": cfg.memory_provider.run_flags() if hasattr(cfg.memory_provider, "run_flags") else None,
                           "agent_models": cfg.agent_models, "referee_model": cfg.referee_model,
                           "embedder": getattr(cfg.embed_fn, "__name__", None),
                           "vendored_sha": "39f2c712a0808b2a13912705eb4c4a279b74ac25",
                           **({"memgen": {"length": getattr(cfg, "length", None),
                                          "planned_pairs": len(cfg.plan["pairs"]) if getattr(cfg, "plan", None) else 0}}
                              if getattr(cfg, "plan", None) or getattr(cfg, "length", None) else {})}, f, indent=1)
            runner.main()
        finally:
            from . import gate as _gate
            _gate.finish(cfg, out)          # runs/<run_id>/gate.json, also when the run stopped early
            from simulation import agents as _ag, environment as _env
            from . import shared as _sh
            _sh.uninstall(_ag, _env)
            if getattr(cfg, "plan", None):
                from . import memgen as _mg
                _mg.uninstall()
            patch.uninstall()
    return os.path.join(out, "transcript.txt")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="A0")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--rounds", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--overwrite", action="store_true", help="delete an existing --out dir first (default: refuse)")
    ap.add_argument("--key-file", default=None)
    ap.add_argument("--agent-models", default=None, help="A,B,C model ids (default: vendored gpt-4o-mini x3)")
    ap.add_argument("--referee-model", default=None)
    ap.add_argument("--embedder", default=None, help="module:function, text -> list[float] (default: vendored OpenAI embedder)")
    a = ap.parse_args(argv)
    if a.key_file and not os.environ.get("OPENAI_API_KEY"):
        with open(a.key_file) as f:
            os.environ["OPENAI_API_KEY"] = f.read().strip()
    cfg = arm_config(a.arm, seed=a.seed, topic=a.topic, total_rounds=a.rounds, out_dir=a.out, overwrite=a.overwrite)
    if a.agent_models:
        cfg.agent_models = tuple(m.strip() for m in a.agent_models.split(","))
    if a.referee_model:
        cfg.referee_model = a.referee_model
    if a.embedder:
        import importlib
        mod, fn = a.embedder.split(":")
        cfg.embed_fn = getattr(importlib.import_module(mod), fn)
    print(run(cfg))


if __name__ == "__main__":
    main()
