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
    with _cwd(out):
        random.seed(cfg.seed)
        patch.install(cfg)
        try:
            from simulation import agents, runner
            if cfg.packer == "diversity":
                from .diversity_pack import DiversityPacker
                agents.pack_context = DiversityPacker(emb_lookup=_chroma_lookup()).pack_context
            with open("omega_run.json", "w", encoding="utf-8") as f:
                json.dump({"arm": cfg.arm, "seed": cfg.seed, "topic": cfg.topic,
                           "packer": cfg.packer, "prompt_suffix": cfg.prompt_suffix,
                           "total_rounds": cfg.total_rounds,
                           "memory_provider": getattr(cfg.memory_provider, "__name__", None),
                           "move_hook": getattr(cfg.move_hook, "__name__", None),
                           "vendored_sha": "39f2c712a0808b2a13912705eb4c4a279b74ac25"}, f, indent=1)
            runner.main()
        finally:
            patch.uninstall()
    return os.path.join(out, "transcript.txt")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="A0")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--rounds", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--key-file", default=None)
    a = ap.parse_args(argv)
    if a.key_file and not os.environ.get("OPENAI_API_KEY"):
        with open(a.key_file) as f:
            os.environ["OPENAI_API_KEY"] = f.read().strip()
    cfg = arm_config(a.arm, seed=a.seed, topic=a.topic, total_rounds=a.rounds, out_dir=a.out)
    print(run(cfg))


if __name__ == "__main__":
    main()
