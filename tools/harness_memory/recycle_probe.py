"""One agent's requests through the real GCRunner, child replaced every N requests (0 = never).
recycle_probe.py OUT_PREFIX N MAX_REQUESTS ; writes OUT_PREFIX.results.jsonl and OUT_PREFIX.tsv"""
import json, os, sys, time
sys.path.insert(0, os.environ["HMEM_REPO"])
from omega_harness.gc_runner import GCRunner
out, n, limit = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
H = os.environ["HMEM_WORK"]
store = os.path.join(os.environ["HMEM_RUNS"], out); os.makedirs(store)
rows = [json.loads(x) for x in open(H + "/requests200.jsonl", encoding="utf-8")]
rows = [r["request"] for r in rows if r["pid"] == rows[0]["pid"]][:limit]
new = lambda: GCRunner(H + "/gc_rt/src/.venv/bin/python", stderr_path=f"{H}/{out}.child_err", inferences=20_000_000, timeout_seconds=120.0, mem_mb=1536)
rn, starts, bad, peak, t0 = new(), [], 0, 0.0, time.time()
with open(out + ".results.jsonl", "w") as f, open(out + ".tsv", "w") as t:
    for i, q in enumerate(rows, 1):
        if q.get("motivation"):
            q["motivation"]["store"] = os.path.join(store, os.path.basename(q["motivation"]["store"]))
        res, _ = rn.call(q, full=True)
        bad += not res.get("ok"); peak = max(peak, float(res.get("rss_mb") or 0))
        keep = {k: res.get(k) for k in ("ok", "result", "error")}
        f.write(json.dumps(keep, sort_keys=True).replace(store, "STORE") + "\n")
        if i % 25 == 0 or i == len(rows): print(i, res.get("rss_mb"), sep="\t", file=t, flush=True)
        if n and i % n == 0 and i < len(rows):
            rn.close(); a = time.time(); rn = new(); starts.append(round(time.time() - a, 2))
rn.close()
print(json.dumps({"requests": len(rows), "not_ok": bad, "peak_rss_mb": peak, "recycles": len(starts), "restart_s": starts, "seconds": round(time.time() - t0)}))
