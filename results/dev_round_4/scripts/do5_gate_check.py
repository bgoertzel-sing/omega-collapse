"""Do5: did the topic gate fire live? Embed context_items of predict/revive_stale moves vs run topic (bge, TOPIC_CUT)."""
import json, os, sys, collections, numpy as np
from omega_collapse.memgoal.embed import BgeEmbedder
from omega_harness.drive import TOPIC_CUT
W = "/home/omegarunner/work/dev4_runs/do3/"
e = BgeEmbedder(); out = {}
for run in sys.argv[1:]:
    P = W + run + "/"; cl = P + "d2/controller_log.jsonl"
    if not os.path.exists(cl): cl = P + "controller_log.jsonl"
    topic = json.load(open(P + "omega_run.json"))["topic"]
    tv = np.asarray(e.embed([topic])[0]); tv /= np.linalg.norm(tv)
    c = collections.defaultdict(lambda: [0, 0, 0]); mins = []
    for l in open(cl):
        d = json.loads(l)
        if d.get("event") == "move" and d.get("kind") in ("predict", "revive_stale") and isinstance(d.get("move"), dict):
            items = d["move"].get("context_items") or []
            if not items: c[d["kind"]][2] += 1
            for t in items:
                v = np.asarray(e.embed([t])[0]); s = float(v @ tv / np.linalg.norm(v)); mins.append(s)
                c[d["kind"]][0 if s >= TOPIC_CUT else 1] += 1
    out[run] = {"cut": TOPIC_CUT, "min_sim": round(min(mins), 4) if mins else None,
                **{k: {"ok": v[0], "below": v[1], "moves_no_items": v[2]} for k, v in c.items()}}
    print(run, json.dumps(out[run]), flush=True)
json.dump(out, open(W + "do5_gate_check.json", "w"), indent=1)
