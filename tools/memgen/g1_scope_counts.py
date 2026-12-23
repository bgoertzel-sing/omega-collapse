"""Item 6, row 1 from structure: what falls inside each G1b sensor's window. All counts are pooled over every read;
the move kind is never read (chief of staff's limit, 2026-12-22 21:57 UTC).
Usage: g1_scope_counts.py WMTM_CHECKOUT OUT.json REPLAY.jsonl...   (g1_scope.py replay outputs; reads from cycle 20 on)"""
import importlib.util as u, json, statistics as st, sys
from pathlib import Path


def main(wmtm, out, paths):
    s = u.spec_from_file_location("g1b_calibrate", Path(wmtm) / "tools/g1b_calibrate.py")
    c = u.module_from_spec(s); s.loader.exec_module(c); m = c.m
    res = {}
    for p in map(Path, paths):
        content, rows = c.load(p); cache, n = {}, {}
        for r in rows:
            if r["cycle"] < 20:
                continue
            I, cyc, a = c.snaps(r, content, cache), r["cycle"], r["agent"]
            v = {"novelty_new_K13": len(m._recent(I, cyc, m.CONST["novelty"][0])),
                 "relatedness_own_K5": len(m._recent(I, cyc, m.CONST["relatedness"][0], a)),
                 "uptake_own_K13": len(m._recent(I, cyc, m.CONST["uptake"][0], a)),
                 "others_K13": sum(1 for i in m._recent(I, cyc, 13) if i.rnd is not None and i.speaker != a),
                 "closure_open_K13": sum(1 for i in m._recent(I, cyc, m.CONST["closure"][0])
                                         if i.rnd is not None and m.g1.open_atoms(i.text))}
            for k, x in v.items():
                n.setdefault(k, []).append(x)
        res[p.stem] = {k: {"median": st.median(x), "share_empty": round(x.count(0) / len(x), 3)} for k, x in n.items()}
    json.dump(res, open(out, "w"), indent=1)
    for k, v in res.items():
        print(k, {a: (b["median"], b["share_empty"]) for a, b in v.items()})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
