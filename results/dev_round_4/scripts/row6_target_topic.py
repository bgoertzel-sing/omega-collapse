"""Do2 row 6: cosine(bge) of each kinded move's target text to the run topic; off-topic rate by kind x topic-sim tercile."""
import json, collections, numpy as np

rows = json.load(open("/home/omegarunner/work/dev4_runs/row6_targets_fulltext.json"))  # full text, outside the repo
W = "/home/omegarunner/work/dev3_runs/do4/"
topics = {r: json.load(open(W + r + "/omega_run.json")).get("topic") for r in {x["run"] for x in rows}}
print("topics:", {k: (v or "")[:60] for k, v in topics.items()})
from sentence_transformers import SentenceTransformer
m = SentenceTransformer(__import__('glob').glob('/home/omegarunner/work/oc-sensor/.venv/hf/hub/models--BAAI--bge-small-en-v1.5/snapshots/*/')[0], device='cpu')
tv = {r: m.encode([t], normalize_embeddings=True)[0] for r, t in topics.items()}
E = m.encode([r["text"] for r in rows], normalize_embeddings=True, batch_size=64)
for r, e in zip(rows, E): r["topic_sim"] = float(e @ tv[r["run"]])
s = np.array([r["topic_sim"] for r in rows]); q1, q2 = np.quantile(s, [1/3, 2/3])
out = {"terciles": [float(q1), float(q2)], "cells": {}}
c = collections.defaultdict(lambda: [0, 0])
for r in rows:
    t = "low" if r["topic_sim"] < q1 else ("mid" if r["topic_sim"] < q2 else "high")
    for key in (f"{r['run'][:2]}|{r['kind']}|{t}", f"{r['run'][:2]}|all|{t}"):
        c[key][0] += r["off_topic"]; c[key][1] += 1
for k in sorted(c): out["cells"][k] = {"off": c[k][0], "n": c[k][1], "rate": round(c[k][0] / c[k][1], 4)}; print(k, out["cells"][k])
import hashlib as _hl
def _redact(rows):
    """Committed copy: text column hashed like tools/rt_tools/redact_run_logs.py (review 1, A5)."""
    return [dict(r, text="<text len=%d sha256:%s>" % (len(r["text"] or ""), _hl.sha256((r["text"] or "").encode()).hexdigest()[:12])) for r in rows]
json.dump(rows, open("/home/omegarunner/work/dev4_runs/row6_targets_fulltext.json", "w"), indent=0)
json.dump(_redact(rows), open("results/dev_round_4/row6_targets.json", "w"), indent=0)
json.dump(out, open("results/dev_round_4/row6_target_topic.json", "w"), indent=1)
