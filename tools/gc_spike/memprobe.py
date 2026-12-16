"""Memory diagnostic for the spike's stability test: does a warm v2 runner's RSS grow with the number of requests or
with the number of records in its stream?

  phase reviews   one stream with 4 observations; N reviews, no new records
  phase observes  the same stream; N observe requests of 4 observations each, no reviews
  phase fresh     a new runner process; one review of a copy of a long runA stream (>= 1,000 records)

Run:  python3 -m tools.gc_spike.memprobe --out results/gc_spike/memprobe --runa results/gc_spike/runA [--n 300]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from omega_harness.gc_runner import GCRunner                               # noqa: E402
from tools.gc_spike import world as W                                       # noqa: E402
from tools.gc_spike.driver import V2_PYTHON, Clock, observation, readings  # noqa: E402


def run(out_dir, runa, n=300, python=V2_PYTHON):
    os.makedirs(out_dir, exist_ok=True)
    sdir = os.path.join(out_dir, "stores")
    os.makedirs(sdir, mode=0o700, exist_ok=True)
    os.chmod(sdir, 0o700)
    dpath = os.path.abspath(os.path.join(runa, "domain.metta"))
    dom = {"path": dpath}
    clock = Clock()
    res = {"n": n, "reviews": [], "observes": []}
    sel = {"store": os.path.join(sdir, "mem.sqlite3"), "stream": "mem"}

    def ok(r, req):
        resp, rt = r.call(req)
        if not resp.get("ok"):
            raise RuntimeError(resp.get("error"))
        return resp, rt

    with GCRunner(python) as r:
        at = clock.tick()
        ok(r, {"domain": dom, "operation": "observe", "motivation": sel,
               "observations": [observation(k, 0.5, at) for k in W.NEEDS]})
        res["rss_start"] = r.rss_mb()
        for i in range(n):
            at = clock.tick()
            _, rt = ok(r, {"domain": dom, "operation": "review", "motivation": sel,
                           "context": {"review_id": "m%d" % i, "subject": "m", "trigger": "mem", "as_of": at,
                                       "authority": "advisory", "readings": readings(at, False)}})
            if i % 25 == 0 or i == n - 1:
                res["reviews"].append({"i": i, "rss_mb": r.rss_mb(), "rt": round(rt, 3)})
        for i in range(n):
            at = clock.tick()
            _, rt = ok(r, {"domain": dom, "operation": "observe", "motivation": sel,
                           "observations": [observation(k, round(0.3 + 0.001 * (i % 300), 6), at) for k in W.NEEDS]})
            if i % 25 == 0 or i == n - 1:
                res["observes"].append({"i": i, "rss_mb": r.rss_mb(), "rt": round(rt, 3)})
    src = os.path.join(runa, "stores", "agent0.sqlite3")
    dst = os.path.join(sdir, "agent0_copy.sqlite3")
    for suf in ("", "-wal", "-shm"):
        if os.path.exists(src + suf):
            shutil.copy2(src + suf, dst + suf)
    with GCRunner(python) as r:
        at = "2026-12-18T00:00:00+00:00"
        resp, rt = ok(r, {"domain": dom, "operation": "review", "motivation": {"store": dst, "stream": "agent0"},
                          "context": {"review_id": "fresh", "subject": "m", "trigger": "mem", "as_of": at,
                                      "authority": "advisory", "readings": readings(at, False)}})
        res["fresh"] = {"rss_mb": r.rss_mb(), "rt_cold": round(rt, 3),
                        "event_count": ((resp["result"]["review"].get("motivation") or {}).get("history") or {}).get("event_count")}
        resp, rt = ok(r, {"domain": dom, "operation": "review", "motivation": {"store": dst, "stream": "agent0"},
                          "context": {"review_id": "fresh2", "subject": "m", "trigger": "mem", "as_of": at,
                                      "authority": "advisory", "readings": readings(at, False)}})
        res["fresh"].update({"rss_mb_2": r.rss_mb(), "rt_warm": round(rt, 3)})
    with open(os.path.join(out_dir, "memprobe.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--runa", required=True)
    ap.add_argument("--n", type=int, default=300)
    a = ap.parse_args(argv)
    print(json.dumps(run(a.out, a.runa, a.n), sort_keys=True))


if __name__ == "__main__":
    main()
