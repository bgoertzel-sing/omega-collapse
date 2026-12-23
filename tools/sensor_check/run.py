"""Tuning, freeze and the one judging of F1 (docs/SENSOR_CHECK_PLAN.md, section 6), on files made by read_memory.py.

python -m tools.sensor_check.run tune  FREEZE_JSON READS...     practice runs only; writes the freeze file
python -m tools.sensor_check.run judge FREEZE_JSON RESULT_JSON READS...    once; refuses if RESULT_JSON exists
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from . import judge as j
from .rows import rows_for
from .sensors import CANDIDATES, GRID, Item

CODE = ("sensors.py", "rows.py", "judge.py", "read_memory.py", "run.py")
PRACTICE_RUNS = 12
MIXES = {(a, s) for a in (2, 3, 5) for s in ("short", "long")}


def code_sha():
    here = Path(__file__).resolve().parent
    return {f: hashlib.sha256((here / f).read_bytes()).hexdigest() for f in CODE}


def load(path):
    d = json.loads(Path(path).read_text())
    for r in d["reads"]:
        r["items"] = [Item(**{**i, "toks": frozenset(i["toks"])}) for i in r["items"]]
    return d


def mix(d):
    w = d["median_words"]
    return d["agents"], "short" if w <= 80 else "long" if w >= 250 else "neither"


def check_set(D, n):
    """n runs, all different, equally many of each mix, one memory version."""
    if len(D) != n or len({d["run"] for d in D}) != n or len({d["transcript_sha256"] for d in D}) != n:
        raise SystemExit(f"refused: need {n} different runs")
    if Counter(map(mix, D)) != Counter({m: n // len(MIXES) for m in MIXES}):
        raise SystemExit(f"refused: mixes {dict(Counter(map(mix, D)))}")
    if len({d["wmtm"] for d in D}) != 1:
        raise SystemExit("refused: more than one memory version")


def tune(D):
    check_set(D, PRACTICE_RUNS)
    chosen, table = {}, {}
    for n in j.NEEDS:
        opts = [(c, h, [x for d in D for x in rows_for(d["run"], d["reads"], n, c, h)])
                for c in CANDIDATES[n] for h in GRID["half"]]
        chosen[n] = j.select(opts, n)
        table[n] = {f"{c} half {h}": {"spread": j.spread(R)["share_of_runs_ok"], "response": j.response(R, n)}
                    for c, h, R in opts}
    return {"chosen": chosen, "options": table, "code": code_sha(), "wmtm": D[0]["wmtm"],
            "practice": sorted(d["transcript_sha256"] for d in D)}


def report_only(D, rows):
    """Figures that decide nothing: mean change after each left-out move, and the response per mix (3 runs each)."""
    mixes, out = {d["run"]: "%d agents, %s" % mix(d) for d in D}, {}
    for n in sorted({x["need"] for x in rows}):
        R = [x for x in rows if x["need"] == n]
        left = {k: [j.mean(v) for v in ([x["after"] - x["before"] for x in S if x["kind"] == k]
                                        for S in j.by_run(R).values()) if v] for k in sorted(j.LEFT_OUT.get(n, ()))}
        per = {m: j.effects([x for x in R if mixes[x["run"]] == m], n) for m in sorted(set(mixes.values()))}
        out[n] = {"left_out_moves": {k: {"runs": len(v), "mean": j.mean(v) if v else None} for k, v in left.items()},
                  "per_mix": {m: e and {k: j.mean(v) for k, v in e.items()} for m, e in per.items()}}
    return out


def judge(D, fr):
    if fr["code"] != code_sha():
        raise SystemExit("refused: the code differs from the freeze file")
    check_set(D, j.RUNS)
    if D[0]["wmtm"] != fr["wmtm"]:
        raise SystemExit("refused: not the frozen memory version")
    if {d["transcript_sha256"] for d in D} & set(fr["practice"]):
        raise SystemExit("refused: a practice run is among the judging runs")
    rows = [x for n, c in fr["chosen"].items() if c for d in D
            for x in rows_for(d["run"], d["reads"], n, c["candidate"], c["half"])]
    if not rows:
        return {"needs": {}, "verdict": "no", "why": "no candidate met the spread marks in tuning"}
    return {**j.judge(rows, fr["chosen"]), "reported_only": report_only(D, rows)}


def main(argv):
    out = Path(argv[1] if argv[0] == "tune" else argv[2])
    if out.exists():
        raise SystemExit(f"refused: {out} exists")
    if argv[0] == "tune":
        res = tune([load(p) for p in argv[2:]])
        print(json.dumps(res["chosen"]))
    else:
        res = judge([load(p) for p in argv[3:]], json.loads(Path(argv[1]).read_text()))
        print(res["verdict"])
    out.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
