"""Do4: live row 6 by move kind. Each kinded move is paired with the mover's next sensor reading that has off_topic set
(same attribution as results/dev_round_6/scripts/row6_r5_replay.py). Structural check: refuse a run with no kinded
moves, a move without its reading at end (counted as unpaired, reported), or a kind outside the six known kinds.
Usage: python3 row6_by_kind.py OUT.json RUN [RUN...] (RUN under dev6_runs/do3/; D2 logs in RUN/d2/)."""
import json, os, sys, collections
D = "/home/omegarunner/work/dev5_runs/do3/"
KINDS = {"predict", "objection", "develop_neglected", "connect_clusters", "far_recall", "revive_stale"}
out = {}
for run in sys.argv[2:]:
    log = D + run + ("/d2/controller_log.jsonl" if os.path.isdir(D + run + "/d2") else "/controller_log.jsonl")
    pend, per = {}, collections.defaultdict(lambda: {"n": 0, "off": 0})
    for l in open(log):
        d = json.loads(l); e = d.get("event")
        if e == "move" and d.get("kind"):
            assert d["kind"] in KINDS, (run, d["kind"])
            pend[d["agent"]] = d["kind"]
        elif e == "sensor" and d.get("agent") in pend and d.get("off_topic") is not None:
            k = pend.pop(d["agent"]); per[k]["n"] += 1; per[k]["off"] += bool(d["off_topic"])
    n = sum(c["n"] for c in per.values()); off = sum(c["off"] for c in per.values())
    assert n > 0, (run, "no kinded moves paired")
    out[run] = {"n": n, "off": off, "row6": round(off / n, 4), "unpaired_at_end": len(pend),
                "by_kind": {k: dict(c, rate=round(c["off"] / c["n"], 4)) for k, c in sorted(per.items())}}
    print(run, json.dumps(out[run]))
json.dump(out, open(sys.argv[1], "w"), indent=1)
