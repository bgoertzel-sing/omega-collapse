"""Report tables from the CSV files written by tools.paper_way.run. Computes no new measure.
Usage: python make_tables.py OUT_DIR > TABLES.md"""
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path


def rows(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def num(x, n=3):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return x or "-"
    return f"{x:.{n}f}" if math.isfinite(x) else "-"


def table(head, body):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for b in body:
        print("| " + " | ".join(str(x) for x in b) + " |")
    print()


def mean(xs):
    xs = [x for x in xs if math.isfinite(x)]
    return sum(xs) / len(xs) if xs else math.nan


out = Path(sys.argv[1])
for d in sorted({p.parent for p in out.rglob("runs.csv")}):
    print(f"## {d.relative_to(out)}\n\n### Reference Vendi (effective number) and interval size\n")
    views = json.loads((d / "result.json").read_text())["views"]
    table(["view", "reference Vendi", "messages per interval", "fewest words in an interval"],
          [[k, num(v["reference_vendi"]), v["messages_per_interval"], v["fewest_words_in_an_interval"]] for k, v in views.items()])
    print("### Labels per run\n")
    rs = rows(d / "runs.csv")
    cols = [c for c in rs[0] if c not in ("view", "run", "arm")]
    table(["view", "run", "arm"] + cols, [[r["view"], r["run"], r["arm"]] + [num(r[c]) for c in cols] for r in rs])
    print("### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value\n")
    c = defaultdict(list)
    for r in rows(d / "curves.csv"):
        v = float(r["value"]) if r["value"] else math.nan
        c[r["measure"], r["view"], r["arm"], r["run"]].append((int(r["interval"]), v))
    body = []
    for k, xs in sorted(c.items()):
        xs = [v for i, v in sorted(xs) if i > 1 and math.isfinite(v)]
        body.append([*k, num(mean(xs[:5]), 4), num(mean(xs[-5:]), 4)])
    table(["measure", "view", "arm", "run", "early", "late"], body)
    if (d / "contrasts_B.csv").exists():
        print("### Contrasts for question B (98.75% intervals)\n")
        rs = rows(d / "contrasts_B.csv")
        table(list(rs[0]), [[num(x) for x in r.values()] for r in rs])
    if (d / "regression.csv").exists():
        print("### Regression against the reference arm (95% intervals)\n")
        rs = rows(d / "regression.csv")
        cols = ["view", "measure/span", "arm", "ref", "coef", "low", "high", "p_holm", "note"]
        table(cols, [[num(r[c], 4) for c in cols] for r in rs])
