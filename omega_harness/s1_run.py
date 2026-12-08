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

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _commit():
    try:
        return subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip() or None
    except Exception:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--model", default=he.DS_MODEL)
    a = ap.parse_args(argv)
    arm = a.arm.upper()
    out = os.path.abspath(a.out)
    if os.path.lexists(out) and os.listdir(out):
        raise SystemExit(f"refusing: {out} exists and is not empty")
    os.makedirs(out, exist_ok=True)
    he.STATS_PATH = os.path.join(out, "chat_stats.json")
    url = he.install_chat()
    kw = dict(seed=a.seed, total_rounds=a.rounds, out_dir=out, agent_models=(a.model,) * 3,
              referee_model=a.model, embed_fn=he.bge_embed_fn)
    lazy = None
    if arm == "D":
        from .dthin import LazyD
        lazy = LazyD(out, a.model)
        cfg = arm_config("D", topic=a.topic, memory_provider=lazy, move_hook=lazy, **kw)
    else:
        cfg = arm_config(arm, topic=None if arm == "A0" else a.topic, **kw)
    zero = 0
    t0 = time.time()
    from . import run as hrun
    import signal

    class Terminated(Exception):
        pass

    def _on_term(signum, frame):                # clean stop: still write gate.json + flags.json (chat_stats)
        raise Terminated(f"signal {signum}")
    signal.signal(signal.SIGTERM, _on_term)
    status, err = "ok", None
    try:
        hrun.run(cfg)
    except Exception as e:                      # includes guard.EmbeddingFailure (zero embedding)
        status, err = "failed", f"{type(e).__name__}: {e}"
        if "EmbeddingFailure" in type(e).__name__:
            zero = 1
    finally:
        if lazy is not None:
            lazy.close()
    recs = 0
    jp = os.path.join(out, "transcript.jsonl")
    if os.path.exists(jp):
        recs = sum(1 for _ in open(jp))
    rounds_done = 0
    if recs:
        rounds_done = max(json.loads(l)["round"] for l in open(jp))
    # main's harness (omega_harness/gate.py, INTERFACES s6) already wrote gate.json from live counters in
    # run.py's finally block; records_indexed there is queried from the index, never copied. We only add
    # run status fields and force a failed/short run to fail the gate. Missing gate.json stays missing.
    gp = os.path.join(out, "gate.json")
    if os.path.exists(gp):
        gate = json.load(open(gp))
        gate.update({"status": status, "rounds_done": rounds_done, "rounds_target": a.rounds,
                     "transcript_records": recs})
        if zero:
            gate["zero_embeddings"] = max(int(gate.get("zero_embeddings", 0)), zero)
        if status != "ok" or rounds_done < a.rounds:
            gate["records_indexed"] = 0      # a failed/short run must fail the pipeline gate (indexed < written)
        json.dump(gate, open(gp, "w"), indent=1)
    flags = {"arm": arm, "arm_label": "D-thin" if arm == "D" else arm, "seed": a.seed, "topic": cfg.topic,
             "agent_models": [a.model] * 3, "referee_model": a.model, "endpoint": url,
             "recall_embedder": "BAAI/bge-small-en-v1.5 (local, pinned)", "metric_embedder": "WhereIsAI/UAE-Large-V1",
             "commit": _commit(), "rounds": a.rounds, "elapsed_s": round(time.time() - t0, 1),
             "chat_stats": dict(he.STATS), "status": status, "error": err,
             "provider_flags": lazy.run_flags() if lazy is not None else None}
    json.dump(flags, open(os.path.join(out, "flags.json"), "w"), indent=1, default=str)
    print(json.dumps({"out": out, "status": status, "records": recs, "rounds_done": rounds_done, "err": err}))
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
