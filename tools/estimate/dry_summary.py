"""Per-run/per-arm wall time and peak RSS from a launcher dry run whose --python wraps /usr/bin/time -v,
plus a check that each run log's LAUNCH line carries start_commit and manifest_sha.
usage: python -m tools.estimate.dry_summary RUN_ROOT [--json OUT]"""
import argparse, glob, json, os, re


def hms(s):
    p = [float(x) for x in s.split(":")]
    return sum(v * 60 ** i for i, v in enumerate(reversed(p)))


def parse(log):
    t = open(log, errors="replace").read()
    first = t.splitlines()[0] if t else ""
    el = re.findall(r"Elapsed \(wall clock\) time .*?: (\S+)", t)
    rss = re.findall(r"Maximum resident set size \(kbytes\): (\d+)", t)
    return {"wall_s": hms(el[-1]) if el else None, "peak_rss_kb": int(rss[-1]) if rss else None,
            "start_commit": (re.search(r"start_commit=([0-9a-f]{40})", first) or [None, None])[1],
            "manifest_sha": (re.search(r"manifest_sha=([0-9a-f]{64})", first) or [None, None])[1]}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--json")
    a = ap.parse_args(argv)
    runs = {os.path.basename(f)[:-4]: parse(f) for f in sorted(glob.glob(os.path.join(a.root, "*.log")))}
    arms = {}
    for n, r in runs.items():
        arms.setdefault(n.split("_")[0], []).append(r)
    per_arm = {k: {"runs": len(v), "wall_s_max": max(r["wall_s"] or 0 for r in v),
                   "wall_s_mean": round(sum(r["wall_s"] or 0 for r in v) / len(v), 1),
                   "peak_rss_mb_max": round(max(r["peak_rss_kb"] or 0 for r in v) / 1024, 1)} for k, v in arms.items()}
    ok = all(r["start_commit"] and r["manifest_sha"] and r["wall_s"] and r["peak_rss_kb"] for r in runs.values())
    res = {"all_logs_ok": ok, "per_arm": per_arm, "runs": runs}
    print(json.dumps({"all_logs_ok": ok, "per_arm": per_arm}, indent=1))
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
