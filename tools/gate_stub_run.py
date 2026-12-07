"""Offline stub run for the S0 gate acceptance (no API calls, no key).

usage: python3 tools/gate_stub_run.py OUT_DIR [--rounds N] [--seed S] [--arm A]
Runs omega_harness.run with the fake chat client of tests/fake_openai.py and a hash stub embedder, so the run
leaves transcript.jsonl, rag_database/, <NAME>_log.txt and the harness-written gate.json. Then score it with
python3 -m omega_collapse.eval.pipeline --fake-embed --no-decide --runs-dir <parent of OUT_DIR> ...
"""
import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
for k, v in (("OPENAI_API_KEY", "offline-no-key"), ("DEEPSEEK_API_KEY", "unused-placeholder"),
             ("AZURE_ENDPOINT", "https://unused.invalid"), ("AZURE_KEY", "unused-placeholder")):
    os.environ.setdefault(k, v)

import numpy as np  # noqa: E402

import fake_openai  # noqa: E402
from omega_harness import patch  # noqa: E402,F401  (puts the vendored scaffold on sys.path)


def stub_embed(text):
    rng = np.random.default_rng(fake_openai._h(text or ""))
    v = rng.normal(size=64)
    return (v / np.linalg.norm(v)).tolist()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--arm", default="A")
    a = ap.parse_args(argv)
    from simulation import llm_clients
    from omega_harness.config import arm_config
    from omega_harness.run import run
    fake_openai.install(llm_clients)
    cfg = arm_config(a.arm, seed=a.seed, topic=None if a.arm.upper() == "A0" else "How do birds navigate?",
                     total_rounds=a.rounds, out_dir=a.out, embed_fn=stub_embed)
    t = time.time()
    run(cfg)
    print(f"stub run {a.out}: {a.rounds} rounds in {time.time() - t:.1f}s")


if __name__ == "__main__":
    main()
