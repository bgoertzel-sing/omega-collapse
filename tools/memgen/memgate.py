"""Machine-wide memory gate for memgen work on one machine (cos note 12-24 01:25Z on M2a).

The machine has no swap and crashed for lack of memory on 12-21. Every heavy job of this agent counts as one unit:
a generation run (omega_harness.s1_run, not --mock), a replay (tools/memgen/replay.py), a load check
(tools/memgen/score.py) and a test suite run (python -m pytest in an omega-collapse worktree). Units are found by
scanning /proc (this user's processes), so they count whoever started them: either launcher, a script, a hand-started
replay.

Rule, checked under one lock file before each start:
  growth   = for each running unit, its expected full size minus its present memory (never below 0);
  headroom = MemAvailable - growth - expected full size of the new job.
  - fewer than 2 units: start when headroom >= FLOOR_GB (1 GB);
  - exactly 2 units:    start a third only when headroom >= THIRD_GB (3 GB), i.e. 3 GB would still be available
                        after everything, the new job included, has grown to its full size;
  - 3 or more:          never.
  Otherwise wait and check again every POLL_S seconds.

Expected full sizes (resident memory of the job with its helper processes; measured on vm2 12-24 01:25Z):
a run 0.6 + 0.35 GB per agent (2 agents 1.3 GB, 5 agents 2.35 GB; observed 1.2-1.4 and 2.3), a replay 0.9 GB,
a load check (score.py) 0.6 GB, a test suite 1.0 GB. A unit already bigger than its estimate counts at its size.

CLI (for scripts):  python tools/memgen/memgate.py run --kind replay|score|suite|run [--agents N] -- CMD ARGS...
                    python tools/memgen/memgate.py status
"""
from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time

GB = 1024 ** 3
FLOOR_GB = 1.0
THIRD_GB = 3.0
MAX_UNITS = 3
POLL_S = 60
# One lock per user and machine. MEMGATE_LOCK overrides; the default lies in the system temporary directory, which
# exists on every checkout (review 1 of t-2026-12-23-omega-collapse-memgen-practice: the earlier default was a
# folder private to one worker, so the launcher failed elsewhere).
LOCK_PATH = os.environ.get("MEMGATE_LOCK") or os.path.join(tempfile.gettempdir(), f"memgate-{os.getuid()}.lock")
SIZES_GB = {"replay": 0.9, "score": 0.6, "suite": 1.0}


def run_size_gb(agents):
    return 0.6 + 0.35 * int(agents)


def size_gb(kind, agents=None):
    return run_size_gb(agents or 2) if kind == "run" else SIZES_GB[kind]


def classify(argv, cwd=""):
    """(kind, expected GB) of a process's argument list, or None when it is not a unit."""
    if any(a.endswith("memgate.py") for a in argv[:3]):
        return None                                    # the gate's own wrapper process; its child is the unit
    if "omega_harness.s1_run" in argv:
        if "--mock" in argv:
            return None
        try:
            return "run", run_size_gb(argv[argv.index("--agents") + 1] if "--agents" in argv[:-1] else 2)
        except ValueError:
            return "run", run_size_gb(5)
    for a in argv:
        if a.endswith("tools/memgen/replay.py"):
            return "replay", SIZES_GB["replay"]
        if a.endswith("tools/memgen/score.py"):
            return "score", SIZES_GB["score"]
    if "pytest" in argv and "-m" in argv and "omega-collapse" in cwd:
        return "suite", SIZES_GB["suite"]
    return None


def mem_available(meminfo="/proc/meminfo"):
    with open(meminfo) as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    raise RuntimeError("no MemAvailable")


def read_procs(proc="/proc", uid=None):
    """{pid: (ppid, argv, cwd, rss_bytes)} for this user's processes."""
    uid = os.getuid() if uid is None else uid
    out = {}
    for d in os.listdir(proc):
        if not d.isdigit():
            continue
        try:
            if os.stat(os.path.join(proc, d)).st_uid != uid:
                continue
            with open(os.path.join(proc, d, "cmdline"), "rb") as f:
                argv = [x.decode("utf-8", "replace") for x in f.read().split(b"\0") if x]
            ppid, rss = 0, 0
            with open(os.path.join(proc, d, "status")) as f:
                for line in f:
                    if line.startswith("PPid:"):
                        ppid = int(line.split()[1])
                    elif line.startswith("VmRSS:"):
                        rss = int(line.split()[1]) * 1024
            try:
                cwd = os.readlink(os.path.join(proc, d, "cwd"))
            except OSError:
                cwd = ""
            out[int(d)] = (ppid, argv, cwd, rss)
        except (OSError, ValueError):
            continue
    return out


def units(procs):
    """Running units: topmost matching processes, with the resident memory of their whole process tree."""
    kids = {}
    for pid, p in procs.items():
        kids.setdefault(p[0], []).append(pid)
    match = {pid: classify(p[1], p[2]) for pid, p in procs.items()}

    def under_unit(pid):
        seen, p = set(), procs[pid][0]
        while p in procs and p not in seen:
            if match.get(p):
                return True
            seen.add(p)
            p = procs[p][0]
        return False

    def tree_rss(pid):
        tot, stack = 0, [pid]
        while stack:
            q = stack.pop()
            tot += procs[q][3]
            stack.extend(kids.get(q, []))
        return tot

    res = [{"pid": pid, "kind": m[0], "expect_gb": round(m[1], 2), "rss_gb": round(tree_rss(pid) / GB, 2)}
           for pid, m in match.items() if m and not under_unit(pid)]
    return sorted(res, key=lambda u: u["pid"])


def decide(units_now, avail_bytes, new_gb):
    """(allowed, facts) for starting a job of new_gb next to units_now."""
    n = len(units_now)
    growth = sum(max(0.0, u["expect_gb"] - u["rss_gb"]) for u in units_now)
    headroom = avail_bytes / GB - growth - new_gb
    if n >= MAX_UNITS:
        ok = False
    elif n == MAX_UNITS - 1:
        ok = headroom >= THIRD_GB
    else:
        ok = headroom >= FLOOR_GB
    return ok, {"units": n, "avail_gb": round(avail_bytes / GB, 2), "growth_gb": round(growth, 2),
                "new_gb": round(new_gb, 2), "headroom_gb": round(headroom, 2)}


class Gate:
    """with Gate(new_gb, report): <start the job>  -- waits for room; holds the lock until the job has started."""

    def __init__(self, new_gb, report=None, poll_s=POLL_S, lock_path=None, probe=None, settle_s=2.0):
        self.new_gb, self.report, self.poll_s, self.settle_s = new_gb, report, poll_s, settle_s
        self.lock_path = lock_path or LOCK_PATH
        self.probe = probe or (lambda: (units(read_procs()), mem_available()))
        self.fd = None

    def __enter__(self):
        waiting = False
        while True:
            self.fd = open(self.lock_path, "a")
            fcntl.flock(self.fd, fcntl.LOCK_EX)
            u, avail = self.probe()
            ok, facts = decide(u, avail, self.new_gb)
            if ok:
                if self.report:
                    self.report("memory_ok", facts)
                return self
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            self.fd.close()
            self.fd = None
            if not waiting and self.report:
                self.report("memory_wait", facts)
            waiting = True
            time.sleep(self.poll_s)

    def __exit__(self, *exc):
        if self.fd:
            time.sleep(self.settle_s)                  # the new process is on /proc before the next check
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            self.fd.close()
            self.fd = None
        return False


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["status"]:
        u = units(read_procs())
        print(json.dumps({"units_list": u, **decide(u, mem_available(), 0.0)[1]}))
        return 0
    if argv[:1] != ["run"] or "--" not in argv:
        print(__doc__, file=sys.stderr)
        return 2
    i = argv.index("--")
    opts, cmd = argv[1:i], argv[i + 1:]
    kind = opts[opts.index("--kind") + 1] if "--kind" in opts else "replay"
    agents = int(opts[opts.index("--agents") + 1]) if "--agents" in opts else None

    def rep(ev, f):
        print(json.dumps({"event": ev, "kind": kind, "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **f}),
              file=sys.stderr, flush=True)

    with Gate(size_gb(kind, agents), rep):
        p = subprocess.Popen(cmd)
    return p.wait()


if __name__ == "__main__":
    sys.exit(main())
