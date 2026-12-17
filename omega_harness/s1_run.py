"""S1-DS run driver: one arm x seed on the hive endpoint, writes gate.json + flags.json.

usage: python -m omega_harness.s1_run --arm D --seed 0 --rounds 200 --out runs/s1/D_s0 --topic "..."
Arms: A0, A, B, P, D (D = D-thin: WMTM + ThinD). Agents and referee: deepseek-v4-flash on the hive endpoint.
Vendored RAG recall: local bge-small. Refuses a used out dir (fix 2a).
"""
import argparse
import json
import os
import subprocess
import sys
import time

# The vendored llm_clients builds its OpenAI/DeepSeek clients at import and needs some key string. S1-DS is $0
# on the hive endpoint only: a dummy key here means any accidental call to api.openai.com fails (401) instead
# of spending. A real OPENAI_API_KEY in the environment is dropped for the same reason.
os.environ["OPENAI_API_KEY"] = "s1-ds-no-openai"
os.environ.setdefault("DEEPSEEK_API_KEY", "s1-ds-unused")

from . import patch as _patch  # noqa: F401  (puts the vendored scaffold on sys.path)
from .config import arm_config
from . import hive_endpoint as he
from . import runmeta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _commit():
    """HEAD (+dirty for tracked code changes outside results/); see runmeta.code_commit."""
    return runmeta.code_commit(REPO)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--model", default=he.DS_MODEL)
    ap.add_argument("--resume", action="store_true", help="continue an existing run dir up to --rounds (vendored CONTINUE_MODE)")
    a = ap.parse_args(argv)
    arm = a.arm.upper()
    out = os.path.abspath(a.out)
    if a.resume:
        if arm == "D":
            raise SystemExit("refusing --resume for arm D: LazyD store resume is not supported on this path")
        if not (os.path.isdir(out) and os.path.exists(os.path.join(out, "transcript.txt"))):
            raise SystemExit(f"refusing --resume: {out} has no transcript.txt to continue")
    elif os.path.lexists(out) and os.listdir(out):
        raise SystemExit(f"refusing: {out} exists and is not empty")
    os.makedirs(out, exist_ok=True)
    he.STATS_PATH = os.path.join(out, "chat_stats.json")
    if a.resume and os.path.exists(he.STATS_PATH):   # keep usage counts of the killed part across a resume
        prev = json.load(open(he.STATS_PATH))
        for k, v in prev.items():
            if k in he.STATS and isinstance(v, (int, float)):   # counters only; the 't' timestamp is not summed
                he.STATS[k] = he.STATS.get(k, 0) + v
    url = he.install_chat()
    kw = dict(seed=a.seed, total_rounds=a.rounds, out_dir=out, agent_models=(a.model,) * 3,
              referee_model=a.model, embed_fn=he.bge_embed_fn, resume=a.resume)
    lazy = None
    if arm == "D":
        from .dthin import LazyD
        lazy = LazyD(out, a.model)
        cfg = arm_config("D", topic=a.topic, memory_provider=lazy, move_hook=lazy, **kw)
    else:
        cfg = arm_config(arm, topic=None if arm == "A0" else a.topic, **kw)
    zero = 0
    start_commit = _commit()          # the code this run starts with (before any round)
    t0 = time.time()
    from . import run as hrun
    import signal

    class Terminated(Exception):
        pass

    def _on_term(signum, frame):                # clean stop: still write gate.json + flags.json (chat_stats)
        raise Terminated(f"signal {signum}")
    signal.signal(signal.SIGTERM, _on_term)
    status, err = "ok", None
    _stdout = sys.stdout   # vendored runner swaps sys.stdout and does not restore it on an exception
    try:
        hrun.run(cfg)
    except Exception as e:                      # includes guard.EmbeddingFailure (zero embedding)
        status, err = "failed", f"{type(e).__name__}: {e}"
        if "EmbeddingFailure" in type(e).__name__:
            zero = 1
    finally:
        sys.stdout = _stdout
        if lazy is not None:
            lazy.close()
    recs, rounds_done = runmeta.transcript_stats(out)
    # gate.json was written by the harness (omega_harness/gate.py, INTERFACES s6) from the real index counts.
    # Only run-status keys are added; the harness fields are never overwritten. A failed/short run fails
    # pipeline.gate_ok through status/rounds_done. Missing gate.json stays missing.
    runmeta.annotate_gate(out, status=status, rounds_done=rounds_done, rounds_target=a.rounds,
                          transcript_records=recs, driver_embedding_failure=bool(zero))
    flags = {"arm": arm, "arm_label": "D-thin" if arm == "D" else arm, "seed": a.seed, "topic": cfg.topic,
             "agent_models": [a.model] * 3, "referee_model": a.model, "endpoint": url,
             "recall_embedder": "BAAI/bge-small-en-v1.5 (local, pinned)", "metric_embedder": "WhereIsAI/UAE-Large-V1",
             "start_commit": start_commit, "end_commit": _commit(), "rounds": a.rounds, "elapsed_s": round(time.time() - t0, 1),
             "chat_stats": dict(he.STATS), "status": status, "error": err,
             "provider_flags": lazy.run_flags() if lazy is not None else None}
    json.dump(flags, open(os.path.join(out, "flags.json"), "w"), indent=1, default=str)
    print(json.dumps({"out": out, "status": status, "records": recs, "rounds_done": rounds_done, "err": err}))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
