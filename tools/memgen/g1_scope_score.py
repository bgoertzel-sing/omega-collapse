"""Item 6: score g1_scope.py replays with wmtm's unchanged g1b_needs.py and g1_analyze.py functions.
Usage: g1_scope_score.py WMTM_CHECKOUT OUT.json REPLAY.jsonl...
No effect of move kind is computed (chief of staff's limit, 2026-12-22 21:57 UTC).
Per case, pooled over all moves: each sensor's mean and share of reads at exactly 0 or 1 (a sensor stuck at an end
cannot move); what row 3 returns as written; and items from the last 20 rounds at the run's own last round, with the
number of records and main turns that existed in those rounds."""
import importlib.util as u, json, sys
from pathlib import Path


def mod(name, p):
    s = u.spec_from_file_location(name, p); m = u.module_from_spec(s); s.loader.exec_module(m); return m


def main(wmtm, out, paths):
    needs, an = mod("g1b_needs", Path(wmtm) / "tools/g1b_needs.py"), mod("g1_analyze", Path(wmtm) / "tools/g1_analyze.py")
    res = {}
    for p in map(Path, paths):
        scored = p.with_name("needs_" + p.name); needs.main(str(p), str(scored))
        R = [json.loads(l) for l in open(scored)]
        T = [json.loads(l) for l in open(p.with_suffix("") / "transcript.jsonl")]
        end = max(t["round"] for t in T); W = [t for t in T if t["round"] > end - 20]
        D = an.deltas([scored])
        last = {r["agent"]: r for r in R if r["phase"] == "after"}
        r3 = [x[1] for v in an.row3([scored]).values() for x in v.values() if x[0] >= 195]
        res[p.stem] = {
            "deltas": len(D),
            "share_of_turns_need_changed": {n: round(sum(abs(d[n]) > 1e-9 for d in D) / len(D), 3) for n in an.NEEDS},
            "sensor_mean": {n: round(sum(r["needs"][n] for r in R) / len(R), 3) for n in an.NEEDS},
            "sensor_at_0_or_1": {n: round(sum(r["needs"][n] in (0.0, 1.0) for r in R) / len(R), 3) for n in an.NEEDS},
            "row3_as_written": sum(r3) / len(r3) if r3 else None, "end_round": end,
            "last20_at_end": {a: [r["n_last20"], r["n_items"]] for a, r in last.items()},
            "last20_records": len(W), "last20_main": len({(t["round"], t["speaker"]) for t in W})}
    json.dump(res, open(out, "w"), indent=1)
    for k, v in res.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
