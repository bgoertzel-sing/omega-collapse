"""Do2 step 1: every kinded move of round-5 R_s0/R_s1/D2g_s0/D2g_s1 (work/dev5_runs/do3) with its target texts
(move.context_items, one per target), the off-topic flag of the mover's next sensor reading, and each target's cosine
to the run topic (production BgeEmbedder, drive_hook topic_sim formula). Full text stays outside the repo; the
committed copy hashes it (format of tools/rt_tools/redact_run_logs.py)."""
import json, hashlib, numpy as np
from omega_harness import drive_hook as H
from omega_collapse.memgoal.embed import BgeEmbedder
W = "/home/omegarunner/work/dev5_runs/do3/"
LOG = {"R_s0": "R_s0/", "R_s1": "R_s1/", "D2g_s0": "D2g_s0/d2/", "D2g_s1": "D2g_s1/d2/"}
emb = BgeEmbedder(); assert emb.name == H.TOPIC_GATE_EMBEDDER
cache = {}
def sim(text, tv):
    if text not in cache:
        cache[text] = np.asarray(emb.embed([text])[0], dtype=np.float32)
    v = cache[text]; return float(v @ tv / (np.linalg.norm(v) or 1.0))
rows = []
for run, sub in LOG.items():
    topic = json.load(open(W + run + "/omega_run.json"))["topic"]
    tv = np.asarray(emb.embed([topic])[0], dtype=np.float32); tv = tv / (np.linalg.norm(tv) or 1.0)
    pend = {}
    for l in open(W + sub + "controller_log.jsonl"):
        d = json.loads(l); e = d.get("event")
        if e == "move" and d.get("kind") and isinstance(d.get("move"), dict):
            items = list(d["move"].get("context_items") or [])
            pend[d["agent"]] = {"run": run, "round": int(d["round"]), "agent": d["agent"], "kind": d["kind"],
                                "targets": d.get("targets"), "items": items}
        elif e == "sensor" and d.get("agent") in pend and d.get("off_topic") is not None:
            r = pend.pop(d["agent"]); r["off_topic"] = bool(d["off_topic"])
            r["item_sims"] = [sim(t, tv) for t in r["items"]]
            rows.append(r)
json.dump(rows, open("/home/omegarunner/work/dev6_runs/r5_targets_fulltext.json", "w"), indent=0)
h = lambda t: "<text len=%d sha256:%s>" % (len(t), hashlib.sha256(t.encode()).hexdigest()[:12])
json.dump([dict(r, items=[h(t) for t in r["items"]]) for r in rows], open("results/dev_round_6/r5_targets.json", "w"), indent=0)
import collections
c = collections.Counter((r["run"], r["kind"], len(r["items"])) for r in rows)
print("rows", len(rows)); [print(k, v) for k, v in sorted(c.items())]
