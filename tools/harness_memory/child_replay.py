"""One GoalChainer v2 child on its own: record the requests of a mock run, then replay them under other settings.

Record: python -m tools.harness_memory.child_replay record REQUESTS.jsonl <mock_run arguments>
Replay: python -m tools.harness_memory.child_replay replay REQUESTS.jsonl STORE_DIR [MALLOC_X=VALUE ...] [cpu_count=N]
Replay sends the first recorded stream's requests to one fresh child with a fresh store and prints, tab-separated,
RSS MB every 25 requests and at each rise of 2 MB or more, then a hash of all answers (equal hash = equal answers;
timings and RSS are left out of it). STORE_DIR must be new or empty.
cpu_count=N starts the child with python -X cpu_count=N: GoalChainer v2 makes one evaluation worker per CPU it sees.
"""
from __future__ import annotations

import hashlib
import json
import os
import runpy
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO not in sys.path:
    sys.path.insert(0, REPO)


def record(path, args):
    from omega_harness.gc_runner import GCRunner
    real = GCRunner.call
    out = open(path, "x", encoding="utf-8")

    def call(self, request, **kw):
        out.write(json.dumps({"pid": self.pid, "request": request}) + "\n")
        out.flush()
        return real(self, request, **kw)

    GCRunner.call = call
    sys.argv = ["mock_run"] + args
    # mock_run always uses real WMTM (slow); with --mock-memory recency record from the plain s1_run mock instead
    plain = "recency" in args
    if plain:                               # same message lengths as mock_run, without its WMTM and embedder
        from types import SimpleNamespace
        from tools.harness_memory.mock_run import LongReplies
        import s1_mock
        install0 = s1_mock.install

        def install(*a, **kw):
            url = install0(*a, **kw)
            from simulation import llm_clients      # importable only once s1_run has set up its path
            comp = llm_clients.GPT_CLIENT.chat.completions
            llm_clients.GPT_CLIENT = SimpleNamespace(chat=SimpleNamespace(completions=LongReplies(comp)))
            return url
        s1_mock.install = install
    runpy.run_module("omega_harness.s1_run" if plain else "tools.harness_memory.mock_run", run_name="__main__")


def without_used(x, key=None):
    """The answer without the engine's count of inferences used; the budget stays in."""
    if isinstance(x, dict):
        return {k: without_used(v, k) for k, v in x.items() if k != "inferences" or key == "budget"}
    return [without_used(v) for v in x] if isinstance(x, list) else x


def replay(path, store, settings):
    from omega_harness import gc_runner
    os.makedirs(store, exist_ok=True)
    if os.listdir(store):
        raise SystemExit("STORE_DIR is not empty")
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(x) for x in fh]
    rows = [r["request"] for r in rows if r["pid"] == rows[0]["pid"]]
    extra = dict(s.split("=", 1) for s in settings)
    cpus = extra.pop("cpu_count", None)
    if any(not k.startswith("MALLOC_") for k in extra):
        raise SystemExit("only MALLOC_ settings and cpu_count")
    popen = subprocess.Popen

    def with_settings(args, **kw):          # GCRunner gives its child a fixed environment
        kw["env"] = {**kw["env"], **extra}
        if cpus:
            args = [args[0], "-X", "cpu_count=" + cpus] + args[1:]
        return popen(args, **kw)

    gc_runner.subprocess.Popen = with_settings
    try:
        rn = gc_runner.GCRunner(os.environ["GC_V2_PYTHON"])
    finally:
        gc_runner.subprocess.Popen = popen
    h, h2, last, failed = hashlib.sha256(), hashlib.sha256(), 0.0, 0
    print("request\toperation\trss_mb")
    with rn:
        for i, q in enumerate(rows, 1):
            if q.get("motivation"):
                q["motivation"]["store"] = os.path.join(store, os.path.basename(q["motivation"]["store"]))
            res, _ = rn.call(q)
            failed += not res.get("ok")
            answer = [res.get("ok"), res.get("result"), res.get("error")]
            h.update(json.dumps(answer, sort_keys=True).replace(store, "STORE").encode())
            h2.update(json.dumps(without_used(answer), sort_keys=True).replace(store, "STORE").encode())
            if i % 25 == 0 or i == len(rows) or res["rss_mb"] - last >= 2:
                print(f"{i}\t{q.get('operation')}\t{res['rss_mb']}", flush=True)
            last = res["rss_mb"]
    print(f"# requests {len(rows)} failed {failed} settings {extra} cpu_count {cpus} answers {h.hexdigest()[:16]} "
          f"without_used_inferences {h2.hexdigest()[:16]}")


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] not in ("record", "replay"):
        raise SystemExit(__doc__)
    if sys.argv[1] == "record":
        record(sys.argv[2], sys.argv[3:])
    else:
        replay(sys.argv[2], sys.argv[3], sys.argv[4:])
