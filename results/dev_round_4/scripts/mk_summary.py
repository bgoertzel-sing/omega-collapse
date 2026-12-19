"""Do5: runs_summary.json per run (round-1 fields + cap_hit_share, tokens, cost, max_output_tokens). Usage: python3 mk_summary.py OUT.json RUN [RUN...] (RUN under dev4_runs/do3/)."""
import json, sys, re, os, collections, statistics as st
D = "/home/omegarunner/work/dev4_runs/do3"
def q(xs, p):
    xs = sorted(xs); return round(xs[min(len(xs)-1, int(p*len(xs)))], 3) if xs else None
out = {}
for r in sys.argv[2:]:
    d = os.path.join(D, r); s = {}
    log = open(os.path.join(D, r + ".log"), errors="replace").read()
    m = re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)", log)
    if m:
        parts = [float(x) for x in m.group(1).split(":")]; sec = 0
        for x in parts: sec = sec*60 + x
        s["elapsed_s"] = round(sec, 1)
    m = re.search(r"Maximum resident set size \(kbytes\): (\d+)", log)
    s["peak_rss_kb"] = int(m.group(1)) if m else None
    cl = [f for f in (os.path.join(d, "d2", "controller_log.jsonl"), os.path.join(d, "controller_log.jsonl")) if os.path.exists(f)]
    ev = [json.loads(l) for l in open(cl[0])] if cl else []   # D2 logs under d2/, R at the run top level
    s["controller_log"] = os.path.relpath(cl[0], d) if cl else None
    s["rounds"] = sum(1 for e in ev if e.get("event") == "round_end")
    if s.get("elapsed_s") and s["rounds"]: s["s_per_round"] = round(s["elapsed_s"]/s["rounds"], 1)
    cs = os.path.join(d, "chat_stats.json")
    if os.path.exists(cs):
        c = json.load(open(cs)); c.pop("t", None); c["llm_calls"] = c.pop("calls", None); s.update(c)
        if c.get("llm_calls"): s["cap_hit_share"] = round((c.get("length_cut") or 0)/c["llm_calls"], 4)
        s["total_tokens"] = (c.get("prompt_tokens") or 0) + (c.get("completion_tokens") or 0)
        s["cost_usd"] = 0.0; s["cost_note"] = "S1-DS hive endpoint is $0 (omega_harness/s1_run.py:35)"
    fl = os.path.join(d, "flags.json")
    if os.path.exists(fl):
        s["max_output_tokens"] = json.load(open(fl)).get("max_output_tokens")
    g = os.path.join(d, "gate.json")
    gj = json.load(open(g)) if os.path.exists(g) else {}
    s["gate"] = gj.get("status") if gj else None
    s["rounds_end_events"] = s["rounds"]
    if gj.get("rounds_done") is not None:
        s["rounds"] = gj["rounds_done"]
        if s.get("elapsed_s"): s["s_per_round"] = round(s["elapsed_s"]/s["rounds"], 1)
    mv = [e for e in ev if e.get("event") == "move"]
    ds = [e["decide_s"] for e in mv if isinstance(e.get("decide_s"), (int, float))]
    s.update(decide_s_n=len(ds), decide_s_p50=q(ds, .5), decide_s_p95=q(ds, .95), decide_s_max=round(max(ds), 3) if ds else None)
    s["dispositions"] = dict(collections.Counter(e.get("disposition") for e in mv))
    s["kinds"] = dict(collections.Counter(str(e.get("kind")) for e in mv))
    out[r] = s
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out)[:1500])
