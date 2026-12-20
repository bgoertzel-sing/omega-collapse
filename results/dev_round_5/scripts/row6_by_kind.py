"""Row 6 breakdown: off-topic Coherence readings per move kind (kind of the same agent+round move) and per half.
Usage: python row6_by_kind.py <run dir with d2/controller_log.jsonl or controller_log.jsonl> ..."""
import json, sys, os, collections
GATED = {"predict", "objection", "revive_stale"}
out = {}
for run in sys.argv[1:]:
    p = os.path.join(run, "d2", "controller_log.jsonl")
    p = p if os.path.exists(p) else os.path.join(run, "controller_log.jsonl")
    L = [json.loads(l) for l in open(p)]
    kind = {(e["round"], e.get("agent")): e["kind"] for e in L if e.get("kind") is not None and "round" in e}
    off, tot, ho, ht = (collections.Counter() for _ in range(4))
    for e in L:
        if e.get("event") == "sensor" and isinstance(e.get("off_topic"), bool):
            k = kind.get((e["round"], e.get("agent")), "none"); tot[k] += 1; off[k] += e["off_topic"]
            h = "1-100" if e["round"] <= 100 else "101-200"; ht[h] += 1; ho[h] += e["off_topic"]
    g = [k for k in tot if k in GATED]; u = [k for k in tot if k not in GATED]
    s = lambda ks: [sum(off[k] for k in ks), sum(tot[k] for k in ks)]
    out[os.path.basename(run.rstrip("/"))] = {"by_kind": {k: [off[k], tot[k]] for k in tot},
        "by_half": {h: [ho[h], ht[h]] for h in ht}, "gated": s(g), "ungated": s(u), "total": s(list(tot))}
print(json.dumps(out, indent=1))
