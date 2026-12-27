"""Run list and launcher of the direct test (docs/DIRECT_TEST_PLAN.md section 9).

usage: python -m tools.direct_test.launch --machine vm3|vm2 --batch 1|2 --out-root DIR
           [--guard guard.json] [--seeds 13] [--restart NAME] [--mock]

Needs WMTM_PATH, GC_V2_PYTHON and HF_HOME. Starts nothing if code, models or packages differ from
results/direct_test/ (versions.py), or for batch 2 without a guard.json that says "run batch 2".
A run starts only with 3 GB free. No second memory arm (R, D2) starts beside another before a finished R run has given
the peak memory, and then only if two such peaks and 3 GB fit.
A failed check of a finished R or B run, or a failed memory check, ends all further starts (exit 4). So does a run that
died before its last round, with exit 5: restart it, or after two restarts tell cos. After two restarts a dead D2 or P
run no longer ends the starts. A finished D2 or P run that is invalid for another reason is logged; the rest goes on.
On vm2 the launcher gives up after 60 minutes of waiting for 3 GB with nothing started (exit 6); cos moves the seed.
A file DIR/stop does the same, for a failed check on the other machine.
DIR/slots, if it holds "1", limits the machine to one run at a time (after lasting 429s). Runs survive the launcher:
start it again with the same arguments and it picks them up. It reads no score.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import guard, versions

ROOT = Path(__file__).resolve().parents[2]
TOPIC_FILE = ROOT / "results" / "s2_ready" / "pilot_topic.txt"
ROUNDS, MAX_TOKENS = 200, 512
FREE = 3 * 1000 ** 3
SLOTS = {"vm3": 2, "vm2": 1}
MAX_RESTARTS = 2
GIVE_UP = {"vm3": None, "vm2": 3600}     # seconds of waiting for memory before the first run
SEEDS = {("vm3", 1): (11, 12), ("vm2", 1): (13,), ("vm3", 2): (14, 15), ("vm2", 2): (16,)}
ORDER = {11: ("R", "B", "D2", "P"), 12: ("P", "D2", "B", "R"), 13: ("R", "B", "P", "D2"),
         14: ("P", "D2", "R", "B"), 15: ("B", "P", "D2", "R"), 16: ("D2", "R", "B", "P")}
MALLOC = {"MALLOC_ARENA_MAX": "1", "MALLOC_TRIM_THRESHOLD_": "131072", "MALLOC_MMAP_THRESHOLD_": "131072"}


class Refuse(SystemExit):
    """Nothing was started."""


def run_list(seeds):
    """(arm, seed) in starting order: the seeds take turns."""
    return [(ORDER[s][i], s) for i in range(4) for s in seeds]


def run_name(arm, seed):
    return f"{arm}_s{seed}"


def free_bytes(cgroup=None):
    """memory.max - memory.current + inactive_file (file cache the kernel can reclaim)."""
    if cgroup is None:
        rel = next(x for x in open("/proc/self/cgroup") if x.startswith("0::")).strip()[3:].lstrip("/")
        cgroup = Path("/sys/fs/cgroup") / rel
        if not (cgroup / "memory.max").exists():
            cgroup = Path("/sys/fs/cgroup")
    cgroup = Path(cgroup)
    top = (cgroup / "memory.max").read_text().strip()
    if top == "max":
        raise Refuse(f"REFUSE: {cgroup} has no memory limit; start the launcher inside the limited container")
    stat = dict(x.split() for x in (cgroup / "memory.stat").read_text().splitlines())
    return int(top) - int((cgroup / "memory.current").read_text()) + int(stat["inactive_file"]), int(top)


def next_run(pending, running, slots, free, total, r_peak):
    """The first run of the list that may start now, or None. running: arms running; r_peak: bytes or None."""
    if len(running) >= slots or free < FREE:
        return None
    memory_running = any(a in guard.MEMORY_ARMS for a in running)
    for arm, seed in pending:
        if arm in guard.MEMORY_ARMS and memory_running:
            if r_peak is None or 2 * r_peak + FREE > total:
                continue
        return arm, seed
    return None


def run_rss(pid):
    """Resident bytes of a run: its process and all descendants. The GoalChainer workers start their own sessions, so
    neither the session nor the process group finds them. 0 once the run's own process is gone."""
    procs = {}
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                f = (p / "stat").read_text().rsplit(")", 1)[1].split()
            except OSError:
                continue
            if f[0] != "Z":
                procs[int(p.name)] = (int(f[1]), int(f[3]), int(f[21]) * os.sysconf("SC_PAGE_SIZE"))
    if pid not in procs or procs[pid][1] != pid:        # gone, or the number now belongs to another process
        return 0
    tree, new = {pid}, {pid}
    while new:
        new = {q for q, (parent, _, _) in procs.items() if parent in new} - tree
        tree |= new
    return sum(procs[q][2] for q in tree)


def read_pid(root, name):
    f = root / f"{name}.pid"
    try:
        return int(f.read_text())
    except (OSError, ValueError):
        raise Refuse(f"REFUSE: {f} is missing or holds no process number, so it is not known whether {name} is still "
                     f"running. Look for its process (ps -ef | grep {name}). If there is none, write 0 into that file "
                     "and start again; otherwise write its process number.") from None


def stops(root, name, arm, bad):
    """Does this failed check end all further starts? A run that died early does while it may still be restarted."""
    died = not guard.reached_end(root / name) and len(list(root.glob(f"stopped*_{name}"))) < MAX_RESTARTS
    return bool(bad) and (died or guard.ends_launches(arm, bad))


def nothing_ran(root, runs):
    return not any(list(root.glob(f"{p}{run_name(*r)}.pid")) for r in runs for p in ("", "stopped*_"))


def restart(root, name):
    """Keep the old folder under another name; refuse for a finished run and after MAX_RESTARTS."""
    d = root / name
    if not d.exists() or guard.reached_end(d):
        raise Refuse(f"REFUSE: {name} is finished or was never started; no run is repeated for its content")
    if run_rss(read_pid(root, name)):
        raise Refuse(f"REFUSE: {name} is still running")
    n = len(list(root.glob(f"stopped*_{name}"))) + 1
    if n > MAX_RESTARTS:
        raise Refuse(f"REFUSE: {name} was already restarted {MAX_RESTARTS} times")
    for f in (name, f"{name}.pid", f"{name}.log", f"{name}.peak", f"{name}.check"):
        if (root / f).exists():
            (root / f).rename(root / f"stopped{n}_{f}")


def command(arm, seed, out, mock, rounds):
    c = [sys.executable, "-m", "omega_harness.s1_run", "--arm", arm, "--seed", str(seed), "--rounds", str(rounds),
         "--max-tokens", str(MAX_TOKENS), "--topic", TOPIC_FILE.read_text(encoding="utf-8").strip(), "--out", str(out)]
    return c + (["--mock", "v2_native", "--mock-memory", "wmtm"] if mock else [])


def run_check(root, name, arm, rounds):
    d = root / name
    c = subprocess.run([sys.executable, str(ROOT / "tools" / "launcher" / "check_run.py"), str(d), arm, str(rounds)],
                       capture_output=True, text=True)
    bad = [] if c.returncode == 0 else [f"check_run: {(c.stdout or c.stderr).strip()[-400:]}"]
    try:
        bad += guard.run_problems(d, arm, rounds)
    except (OSError, ValueError, KeyError) as e:
        bad.append(f"unreadable: {type(e).__name__}: {e}")
    (root / f"{name}.check").write_text(json.dumps({"ok": not bad, "bad": bad}) + "\n")
    return bad


def log(m):
    print(f"{time.strftime('%m-%d %H:%M:%S', time.gmtime())} {m}", flush=True)


def loop(root, runs, slots, mock, rounds, poll, give_up=None):
    env = {**{k: v for k, v in os.environ.items() if k != "PYTHONPATH"}, **MALLOC, "HF_HUB_OFFLINE": "1"}
    children, peaks, code, began = {}, {}, 0, time.monotonic()
    while True:
        running, pending = [], []
        for arm, seed in runs:
            name = run_name(arm, seed)
            pid_file, check_file = root / f"{name}.pid", root / f"{name}.check"
            if not pid_file.exists() and not (root / name).exists():
                pending.append((arm, seed))
                continue
            if name in children:
                children[name].poll()
            rss = run_rss(read_pid(root, name))
            if rss:
                running.append(arm)
                if rss > peaks.get(name, 0):
                    old = root / f"{name}.peak"
                    peaks[name] = max(rss, int(old.read_text()) if old.exists() else 0)
                    old.write_text(str(peaks[name]))
                continue
            if not check_file.exists():
                bad = run_check(root, name, arm, rounds)
                log(f"END {name} {'ok' if not bad else 'FAILED ' + '; '.join(bad)}")
            if stops(root, name, arm, json.loads(check_file.read_text())["bad"]):
                code = 4 if code == 4 or guard.reached_end(root / name) else 5
        if code or (root / "stop").exists():
            pending = []
        if not pending and not running:
            return code
        r_peaks = [int((root / f"{p.stem}.peak").read_text()) for p in root.glob("R_s*.check")
                   if json.loads(p.read_text())["ok"] and (root / f"{p.stem}.peak").exists()]
        f = root / "slots"
        n = min(slots, int(f.read_text())) if f.exists() else slots
        free, total = free_bytes()
        nxt = next_run(pending, running, n, free, total, max(r_peaks, default=None))
        if nxt:
            name = run_name(*nxt)
            with open(root / f"{name}.log", "a") as lf:
                p = subprocess.Popen(command(*nxt, root / name, mock, rounds), stdout=lf, stderr=subprocess.STDOUT,
                                     env=env, cwd=ROOT, start_new_session=True)
            (root / f"{name}.pid").write_text(str(p.pid))
            children[name] = p
            log(f"START {name} pid={p.pid} free={free / 1e9:.1f}GB")
        elif give_up is not None and time.monotonic() - began >= give_up and nothing_ran(root, runs):
            log(f"GIVE UP: nothing started in {give_up / 60:.0f} minutes, free={free / 1e9:.1f}GB; tell cos")
            return 6
        time.sleep(poll)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--machine", choices=tuple(SLOTS), required=True)
    ap.add_argument("--batch", type=int, choices=(1, 2), required=True)
    ap.add_argument("--out-root", type=Path, required=True)
    ap.add_argument("--guard", type=Path)
    ap.add_argument("--seeds", help="only if a whole seed moves to the other machine before it starts, e.g. 11,12,13")
    ap.add_argument("--restart", help="name of a run that was killed or lost its endpoint before the last round")
    ap.add_argument("--mock", action="store_true", help="no model; for tests")
    ap.add_argument("--rounds", type=int, default=ROUNDS, help="with --mock only")
    ap.add_argument("--poll", type=float, default=10)
    a = ap.parse_args(argv)
    if a.rounds != ROUNDS and not a.mock:
        raise Refuse("REFUSE: --rounds needs --mock")
    seeds = tuple(int(s) for s in a.seeds.split(",")) if a.seeds else SEEDS[(a.machine, a.batch)]
    batch = {s for (_, b), ss in SEEDS.items() if b == a.batch for s in ss}
    if not set(seeds) <= batch or len(set(seeds)) != len(seeds):
        raise Refuse(f"REFUSE: seeds {seeds} are not all in batch {a.batch}")
    if a.batch == 2:
        try:
            g = json.loads(a.guard.read_text())
            go = g["decision"] == guard.decide(g["arms"]["R"]["jumps"]) == "run batch 2"
        except (AttributeError, OSError, ValueError, KeyError, TypeError):
            go = False
        if not go:
            raise Refuse("REFUSE: batch 2 needs the guard step's guard.json saying 'run batch 2'")
    bad = versions.differences()
    if bad:
        raise Refuse("REFUSE: this machine differs from results/direct_test: " + "; ".join(bad))
    a.out_root.mkdir(parents=True, exist_ok=True)
    root = a.out_root.resolve()
    if a.restart:
        restart(root, a.restart)
    runs = run_list(seeds)
    log(f"LIST {[run_name(*r) for r in runs]} slots={SLOTS[a.machine]}")
    rc = loop(root, runs, SLOTS[a.machine], a.mock, a.rounds, a.poll, GIVE_UP[a.machine])
    log(f"DONE rc={rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
