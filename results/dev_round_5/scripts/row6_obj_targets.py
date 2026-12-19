"""Do2 step 1: every kinded move of round-4 R_s0/R_s1 (work/dev4_runs/do3) with its target text (move.context_items),
the off-topic flag of the mover's next sensor reading, and the target's cosine to the run topic, computed with the
production embedder (BgeEmbedder) and the drive_hook topic_sim formula. Full text stays outside the repo; the
committed copy hashes it (format of tools/rt_tools/redact_run_logs.py)."""
import json, hashlib, numpy as np
from omega_harness import drive_hook as H
from omega_collapse.memgoal.embed import BgeEmbedder
W = "/home/omegarunner/work/dev4_runs/do3/"
emb = BgeEmbedder(); assert emb.name == H.TOPIC_GATE_EMBEDDER
rows = []
for run in ["R_s0", "R_s1"]:
    topic = json.load(open(W + run + "/omega_run.json"))["topic"]
    tv = np.asarray(emb.embed([topic])[0], dtype=np.float32); tv = tv / (np.linalg.norm(tv) or 1.0)
    pend = {}
    for l in open(W + run + "/controller_log.jsonl"):
        d = json.loads(l); e = d.get("event")
        if e == "move" and d.get("kind") and isinstance(d.get("move"), dict):
            pend[d["agent"]] = {"run": run, "round": int(d["round"]), "agent": d["agent"], "kind": d["kind"],
                                "targets": d.get("targets"), "text": " | ".join(d["move"].get("context_items") or [])}
        elif e == "sensor" and d.get("agent") in pend and d.get("off_topic") is not None:
            r = pend.pop(d["agent"]); r["off_topic"] = bool(d["off_topic"])
            if r["text"]:
                v = np.asarray(emb.embed([r["text"]])[0], dtype=np.float32)
                r["topic_sim"] = float(v @ tv / (np.linalg.norm(v) or 1.0))
            else:
                r["topic_sim"] = None
            rows.append(r)
json.dump(rows, open("/home/omegarunner/work/dev5_runs/r4_targets_fulltext.json", "w"), indent=0)
red = [dict(r, text="<text len=%d sha256:%s>" % (len(r["text"]), hashlib.sha256(r["text"].encode()).hexdigest()[:12]))
       for r in rows]
json.dump(red, open("results/dev_round_5/r4_targets.json", "w"), indent=0)
print("rows", len(rows), "objection", sum(r["kind"] == "objection" for r in rows))
