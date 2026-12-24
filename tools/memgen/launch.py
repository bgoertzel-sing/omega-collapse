"""Launch a list of M1 generation runs (omega_harness.s1_run), N at a time, resumable (MEMGEN_SPEC.md section 7).

usage: python tools/memgen/launch.py RUNS.json --root DIR [--jobs N] [--log DIR/launch_log.jsonl] [--python PY]

Endpoint load (the hive key is one key shared by several agents): at most --jobs runs at once, default 2, never more
than MAX_JOBS (4). Each run's endpoint calls wait after an HTTP 429, and the wait grows with each 429
(omega_harness/hive_endpoint.py wait_429; tests/test_endpoint_backoff.py checks it with a mocked endpoint).
Endpoint variables: EMBEDDING_BASE_URL and EMBEDDING_API_KEY come from the launcher's environment only (the runs
inherit it). A run list with a run that is not --mock is refused when either is unset, and any run list whose
arguments contain the key's value is refused. The launcher never prints or logs either variable, nor names which
argument held the key.

RUNS.json: [{"id": "<run id>", "args": ["--arm", "R", "--seed", "0", "--rounds", "200", "--agents", "2",
             "--topic", "...", "--plan", "/sealed/plans/x.json", "--length", "short"]}, ...]
Each run goes to DIR/<id> (s1_run --out). Run ids must not name or hint at a topic: they are the only run-specific
text this launcher prints or logs.

Resume: a run whose folder holds flags.json is finished (s1_run writes it last, also for a failed run) and is never
started again; its status is logged as "skip". A folder without flags.json is a run that was killed: it is moved
aside to DIR/<id>.killed-<k> (kept, never deleted) and the run starts again from round 0. (s1_run --resume does not
restore a plan's state, so a killed run is not continued; this holds for 2 to 5 agents alike.)
A lock file DIR/.launch.lock (holding the launcher's pid) refuses a second launcher on the same DIR while the first
is alive.

Memory (cos note 12-24 01:25Z): before each start of a run that is not --mock, the launcher waits on the machine-wide
memory gate (tools/memgen/memgate.py: at most 2 heavy jobs of this user, a third only while 3 GB would still be
available after it has grown to its full size; replays, load checks and test suites count as jobs; one lock file for
all launchers and scripts). It logs "memory_wait" once when it starts waiting and "memory_ok" when it starts the run,
with counts only (units, avail_gb, growth_gb, new_gb, headroom_gb). --no-memgate turns this off.
Adopt: a run folder without flags.json whose run is still alive (an s1_run process with --out that folder, e.g. left
by a launcher that was replaced) is not moved aside: the launcher logs "adopt", waits for that process to end and then
logs its "done" row as usual (exit null: it was not this launcher's child).
--repo DIR runs s1_run from DIR (default: this file's repository), so a launcher can drive runs pinned at another
worktree's commit.

Privacy: the run list holds topics and plan paths, and the runs write conversation text. None of it reaches the
launcher's screen output or its log: each run's console output goes to DIR/<id>.console.log (inside DIR, next to
the run), and the log holds per run only: id, event, time, wall_s, exit code, status, rounds_done, records and the
usage counters of the run's chat_stats.json (calls, retries, empty, length_cut, prompt_tokens, completion_tokens,
reasoning_tokens, rate_limited; null in mock runs, which make no endpoint call), and plant_retries (flags.json memgen). No error string (it could quote text), no
argument, no topic, no path from the run list.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memgate  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USAGE = ("calls", "retries", "empty", "length_cut", "prompt_tokens", "completion_tokens", "reasoning_tokens",
         "rate_limited")
DEFAULT_JOBS = 2
MAX_JOBS = 4
ENDPOINT_VARS = ("EMBEDDING_BASE_URL", "EMBEDDING_API_KEY")
_LOCK = threading.Lock()


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit(log_path, row):
    """One JSON line to the log and the same line on screen (the only things the launcher prints)."""
    line = json.dumps(row, sort_keys=True)
    with _LOCK:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print(line, flush=True)


def summary(out):
    """Counters of a finished run: status, rounds_done, records and endpoint usage (no text)."""
    row = {}
    fp = os.path.join(out, "flags.json")
    if os.path.exists(fp):
        with open(fp, encoding="utf-8") as f:
            fl = json.load(f)
        row["status"] = fl.get("status")
        row["plant_retries"] = (fl.get("memgen") or {}).get("plant_retries")   # re-asked planted turns (a count)
    gp = os.path.join(out, "gate.json")
    if os.path.exists(gp):
        with open(gp, encoding="utf-8") as f:
            g = json.load(f)
        row["rounds_done"], row["records"] = g.get("rounds_done"), g.get("transcript_records")
    sp = os.path.join(out, "chat_stats.json")
    st = {}
    if os.path.exists(sp):
        with open(sp, encoding="utf-8") as f:
            st = json.load(f)
    for k in USAGE:
        row[k] = st.get(k)
    return row


def check_ids(runs):
    ids = [r.get("id") for r in runs]
    for i in ids:
        if not isinstance(i, str) or not i or "/" in i or i.startswith(".") or ".killed-" in i:
            raise SystemExit("refused: every run needs a plain id (no '/', no leading '.', no '.killed-')")
    if len(set(ids)) != len(ids):
        raise SystemExit("refused: run ids are not unique")
    for r in runs:
        if "--out" in r.get("args", []) or "--resume" in r.get("args", []):
            raise SystemExit(f"refused: run {r['id']}: --out and --resume are set by the launcher")


def check_endpoint_env(runs, env=None):
    """Runs that call the endpoint need its variables in the environment; the key never goes on a command line."""
    env = os.environ if env is None else env
    key = env.get("EMBEDDING_API_KEY") or ""
    if key and any(key in str(x) for r in runs for x in r.get("args", [])):
        raise SystemExit("refused: a run argument holds the endpoint key; it is read from the environment only")
    live = [r["id"] for r in runs if "--mock" not in r.get("args", [])]
    missing = [v for v in ENDPOINT_VARS if not env.get(v)]
    if live and missing:
        raise SystemExit(f"refused: {len(live)} run(s) call the endpoint but {', '.join(missing)} is not set "
                         "(set -a; . <the env file>; set +a in the shell that starts the launcher)")


def move_aside(root, rid):
    k = 1
    while os.path.lexists(os.path.join(root, f"{rid}.killed-{k}")):
        k += 1
    os.rename(os.path.join(root, rid), os.path.join(root, f"{rid}.killed-{k}"))
    return k


def live_run_pid(out, procs=None):
    """pid of a live s1_run writing to the folder out, or None."""
    procs = memgate.read_procs() if procs is None else procs
    want = os.path.abspath(out)
    for pid, (_pp, argv, cwd, _rss) in procs.items():
        if "omega_harness.s1_run" in argv and "--out" in argv[:-1]:
            o = argv[argv.index("--out") + 1]
            if os.path.abspath(os.path.join(cwd, o)) == want:
                return pid
    return None


def run_one(r, root, py, log_path, repo=None, gate=True):
    rid = r["id"]
    out = os.path.join(root, rid)
    if os.path.exists(os.path.join(out, "flags.json")):
        emit(log_path, dict(id=rid, event="skip", t=_now(), **summary(out)))
        return
    pid = live_run_pid(out) if os.path.lexists(out) else None
    if pid:
        emit(log_path, {"id": rid, "event": "adopt", "t": _now()})
        t0 = time.monotonic()
        while os.path.exists(f"/proc/{pid}") and live_run_pid(out) == pid:
            time.sleep(30)
        emit(log_path, dict(id=rid, event="done", t=_now(), wall_s=round(time.monotonic() - t0, 1), exit=None,
                            adopted=True, **summary(out)))
        return
    if gate and "--mock" not in r["args"]:
        ag = r["args"][r["args"].index("--agents") + 1] if "--agents" in r["args"][:-1] else 2
        rep = lambda ev, f: emit(log_path, {"id": rid, "event": ev, "t": _now(), **f})
        g = memgate.Gate(memgate.run_size_gb(ag), rep)
    else:
        g = None
    if g:
        g.__enter__()
    try:
        _start_and_wait(r, root, py, log_path, out, repo or REPO, g)
    finally:
        if g:
            g.__exit__(None, None, None)


def _start_and_wait(r, root, py, log_path, out, repo, g):
    rid = r["id"]
    if os.path.lexists(out):
        k = move_aside(root, rid)
        emit(log_path, {"id": rid, "event": "moved_killed", "t": _now(), "to": f"{rid}.killed-{k}"})
    emit(log_path, {"id": rid, "event": "start", "t": _now()})
    t0 = time.monotonic()
    with open(os.path.join(root, f"{rid}.console.log"), "a", encoding="utf-8") as con:
        p = subprocess.Popen([py, "-m", "omega_harness.s1_run", *r["args"], "--out", out], cwd=repo,
                             stdout=con, stderr=subprocess.STDOUT)
        if g:
            g.__exit__(None, None, None)                # release the gate once the run is on /proc
        p.wait()
    emit(log_path, dict(id=rid, event="done", t=_now(), wall_s=round(time.monotonic() - t0, 1), exit=p.returncode,
                        **summary(out)))


def lock(root):
    path = os.path.join(root, ".launch.lock")
    if os.path.exists(path):
        try:
            pid = int(open(path).read().strip())
            os.kill(pid, 0)
            raise SystemExit(f"refused: another launcher (pid {pid}) holds {path}")
        except (ValueError, ProcessLookupError):
            pass                                    # a stale lock of a killed launcher
        except PermissionError:
            raise SystemExit(f"refused: {path} is held by a live process")
    with open(path, "w") as f:
        f.write(str(os.getpid()))
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("--root", required=True)
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    ap.add_argument("--log", default=None)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--no-memgate", action="store_true")
    a = ap.parse_args(argv)
    with open(a.runs, encoding="utf-8") as f:
        runs = json.load(f)
    if not 1 <= a.jobs <= MAX_JOBS:
        raise SystemExit(f"refused: --jobs must be 1 to {MAX_JOBS} (the endpoint key is shared)")
    check_ids(runs)
    check_endpoint_env(runs)
    root = os.path.abspath(a.root)
    os.makedirs(root, exist_ok=True)
    log_path = a.log or os.path.join(root, "launch_log.jsonl")
    lk = lock(root)
    try:
        emit(log_path, {"event": "launch", "t": _now(), "runs": len(runs), "jobs": a.jobs})
        t0 = time.monotonic()
        with ThreadPoolExecutor(max_workers=a.jobs) as ex:
            list(ex.map(lambda r: run_one(r, root, a.python, log_path, os.path.abspath(a.repo),
                                          not a.no_memgate), runs))
        emit(log_path, {"event": "end", "t": _now(), "wall_s": round(time.monotonic() - t0, 1)})
    finally:
        os.remove(lk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
