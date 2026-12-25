"""Per-round memory table from sample.py files: the last sample of each round, one column group per run.
Usage: python tools/harness_memory/table.py NAME=FILE.tsv [NAME=FILE.tsv ...] [--every 10]
MB. main = main process RSS, children = sum of children RSS, total = main + children RSS (shared pages counted
once per process), s = seconds since start. The last line gives the peak over the
per-round rows; the peak over all 1 s samples is in FILE.tsv.peak.json, written when the run ends."""
import argparse
import csv


def read(path):
    with open(path, encoding="ascii") as fh:
        rows = [r for r in csv.DictReader(fh, delimiter="\t") if None not in r.values()]
    return [{k: int(float(v)) for k, v in r.items()} for r in rows]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--every", type=int, default=10)
    a = ap.parse_args(argv)
    runs = [(n, read(p)) for n, p in (x.split("=", 1) for x in a.runs)]
    cols = [("s", "s"), ("main_rss", "main"), ("children_rss", "children"), ("total_rss", "total")]
    print("| round | " + " | ".join(f"{n} {c}" for n, _ in runs for _, c in cols) + " |")
    print("|" + "---|" * (1 + len(runs) * len(cols)))
    last = [{r["round"]: r for r in rows} for _, rows in runs]
    top = max(max(d) for d in last)
    for k in sorted({k for k in range(0, top + 1, a.every) if k} | {top}):
        print(f"| {k} | " + " | ".join(str(d[k][c]) if k in d else "-" for d in last for c, _ in cols) + " |")
    print("| peak | " + " | ".join("" if c == "s" else str(max(r[c] for r in rows))
                                   for _, rows in runs for c, _ in cols) + " |")


if __name__ == "__main__":
    main()
