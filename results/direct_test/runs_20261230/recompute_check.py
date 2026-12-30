"""Check only: scores the 24 runs again from the unpacked committed archives with decide.measure and compares with
decision.json. decision.json stays the answer.
usage: recompute_check.py score RUNS_DIR CACHE_DIR BASE_URL RAW_OUT | compare RAW DECISION OUT | selftest DECISION"""
import argparse, copy, json, math, sys, tempfile, time
from pathlib import Path

def leaves(x, p=()):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, p + (str(k),))
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, p + (str(i),))
    else: yield p, x

def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool)

def compare(new, old):
    a, b = dict(leaves(new)), dict(leaves(old))
    out = {"only_in_recompute": [" / ".join(k) for k in a if k not in b],
           "only_in_decision": [" / ".join(k) for k in b if k not in a]}
    for name, sel in (("per_run", lambda k: k[0] == "runs"), ("arms_and_answers", lambda k: k[0] != "runs")):
        ks = [k for k in a if k in b and sel(k)]
        diff = [{"what": " / ".join(k), "recompute": a[k], "decision": b[k],
                 "abs_difference": abs(a[k] - b[k]) if num(a[k]) and num(b[k]) else None}
                for k in ks if type(a[k]) is not type(b[k]) or a[k] != b[k]]
        ds = [d["abs_difference"] for d in diff if d["abs_difference"] is not None]
        out[name] = {"values": len(ks), "numbers": sum(num(b[k]) for k in ks), "not_equal": len(diff),
                     "largest_difference": max(ds, default=0.0), "differences": diff}
    return out

def score(runs_dir, cache, url, raw):
    from tools.direct_test import decide, guard
    from omega_harness import s2_eval
    ap = argparse.ArgumentParser(); ap.add_argument("--cache-dir", type=Path); guard.add_embedder_args(ap)
    a = ap.parse_args(["--cache-dir", cache, "--base-url", url]); guard.check_embedder_args(ap, a)
    runs, missing = decide.collect(Path(runs_dir), decide.SEEDS)
    assert len(runs) == 24 and not missing
    files = lambda: sum(1 for _ in Path(cache).rglob("*.npy"))
    n0, t0 = files(), time.time(); emb = s2_eval.make_embedder(a)
    with tempfile.TemporaryDirectory() as tmp: m = decide.measure(runs, emb, tmp)
    res = {"stopped_after_batch_1": False, **decide.answers(m)}
    res["runs"] = {f"{x} seed {s}": {v: m[v].get((x, s)) for v in ("full", "equal", "trimmed", "invalid")}
                   for x, s in sorted(runs)}
    meta = {"seconds": round(time.time() - t0), "cache_files_before": n0, "cache_files_after": files(),
            **{k: getattr(emb, k, None) for k in ("hits", "api_calls", "api_texts")}}
    Path(raw).write_text(json.dumps({"meta": meta, "result": res}, indent=1)); print(json.dumps(meta))

if __name__ == "__main__":
    c, *r = sys.argv[1:]
    if c == "score": score(*r)
    elif c == "compare":
        w = json.load(open(r[0])); cmp_ = compare(w["result"], json.load(open(r[1])))
        json.dump({"meta": w["meta"], "comparison": cmp_, "result": w["result"]}, open(r[2], "x"), indent=1)
        print(json.dumps({"meta": w["meta"], **{k: (v if isinstance(v, list) else {x: y for x, y in v.items() if x != "differences"}) for k, v in cmp_.items()}}, indent=1))
    else:
        d = json.load(open(r[0])); s = compare(d, d); assert s["per_run"]["not_equal"] == s["arms_and_answers"]["not_equal"] == 0
        e = copy.deepcopy(d); e["runs"]["R seed 11"]["equal"]["primary"] += 0.001; t = compare(e, d)
        assert t["per_run"]["not_equal"] == 1 and math.isclose(t["per_run"]["largest_difference"], 0.001, rel_tol=1e-9)
        del e["runs"]["B seed 11"]["full"]["primary"]; assert len(compare(e, d)["only_in_decision"]) == 1
        print("selftest ok; per-run numbers:", s["per_run"]["numbers"])
