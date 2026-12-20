import json, numpy as np
from omega_collapse.memgoal.embed import BgeEmbedder
from omega_harness.drive import TOPIC_CUT
import sys
P = sys.argv[1].rstrip("/") + "/"
LOG = sys.argv[2] if len(sys.argv) > 2 else P + "controller_log.jsonl"
topic = json.load(open(P + "omega_run.json"))["topic"]
e = BgeEmbedder(); tv = np.asarray(e.embed([topic])[0]); tv /= np.linalg.norm(tv)
for l in open(LOG):
    d = json.loads(l)
    if d.get("event") == "move" and d.get("kind") in ("predict", "revive_stale", "objection", "develop_neglected", "connect_clusters", "far_recall") and isinstance(d.get("move"), dict):
        for t in d["move"].get("context_items") or []:
            v = np.asarray(e.embed([t])[0]); s = float(v @ tv / np.linalg.norm(v))
            print(d["round"], d["agent"], d["kind"], round(s, 4), "OK" if s >= TOPIC_CUT else "BELOW CUT", t[:80])
