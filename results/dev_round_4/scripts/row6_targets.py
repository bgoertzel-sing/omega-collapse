"""Do2 row 6: per kinded move in the 4 round-3 logs, the target text (move.context_items) and the off-topic flag
of the mover's next sensor reading (the move's own turn). Output feeds the topic-similarity check."""
import json, os
W = "/home/omegarunner/work/dev3_runs/do4/"
rows = []
for run in ["D2_s0", "D2_s1", "R_s0", "R_s1"]:
    cl = W + run + "/d2/controller_log.jsonl"
    if not os.path.exists(cl): cl = W + run + "/controller_log.jsonl"
    pend = {}
    for l in open(cl):
        d = json.loads(l); e = d.get("event")
        if e == "move" and d.get("kind") and isinstance(d.get("move"), dict):
            pend[d["agent"]] = {"run": run, "round": d["round"], "agent": d["agent"], "kind": d["kind"],
                                "targets": d.get("targets"), "text": " | ".join(d["move"].get("context_items") or [])}
        elif e == "sensor" and d.get("agent") in pend and d.get("off_topic") is not None:
            r = pend.pop(d["agent"]); r["off_topic"] = bool(d["off_topic"]); rows.append(r)
import hashlib as _hl
def _redact(rows):
    """Committed copy: text column hashed like tools/rt_tools/redact_run_logs.py (review 1, A5)."""
    return [dict(r, text="<text len=%d sha256:%s>" % (len(r["text"] or ""), _hl.sha256((r["text"] or "").encode()).hexdigest()[:12])) for r in rows]
json.dump(rows, open("/home/omegarunner/work/dev4_runs/row6_targets_fulltext.json", "w"), indent=0)  # full text, outside the repo
json.dump(_redact(rows), open("results/dev_round_4/row6_targets.json", "w"), indent=0)
import collections
c = collections.Counter((r["run"][:2], r["kind"], r["off_topic"]) for r in rows)
for k in sorted(c): print(k, c[k])
print("empty text:", sum(1 for r in rows if not r["text"]), "of", len(rows))
