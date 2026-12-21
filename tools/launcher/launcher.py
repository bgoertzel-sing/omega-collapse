"""Run launcher (t-2026-12-17-omega-collapse-s1-third-seed-launcher).

Starts harness runs N at once (default 2) under three hard rules:
  * memory: a further run starts only if cgroup anon <= --mem-limit (default 7.5 GB) and oom_kill has
    not risen since launch; once oom_kill rises the launcher drops to 1 at a time for the rest of the batch.
  * money: USD cap read from the spend ledger; a run starts only if ledger + budgets in flight + its
    budget + score reserve <= --cap-total; otherwise the batch stops (exit 3), it never "squeezes" a run in.
  * check: after each run, check_run(out, arm) must pass, else no further run starts (exit 4).
No host paths in code: python = $GC_V2_PYTHON (or current), WMTM via $WMTM_PATH, ledger/key/out by args.
Usage: python -m tools.launcher.launcher --jobs jobs.json --out-root R [--n 2] [--resume NAME ...]
jobs.json: [{"name":..., "arm":..., "seed":..., "rounds":..., "topic":..., "budget_usd":..., "driver": "s1_run" (default; every arm via s1_run.py --arm X, no per-arm cases) | "s1_oa" (paid S1-OA seed runs), "mock": optional (v2_native|reference -> --mock, $0)}]
The USD cap applies to every paid job (any driver; only "mock" jobs are free).
"""
import argparse, json, os, subprocess, sys, time

MEM_LIMIT = int(7.5e9)
def own_cgroup(proc="/proc/self/cgroup", root="/sys/fs/cgroup"):
    """$LAUNCHER_CGROUP, else this process's cgroup-v2 dir if it has memory.events (vm3: a systemd service), else root."""
    if os.environ.get("LAUNCHER_CGROUP"):
        return os.environ["LAUNCHER_CGROUP"]
    try:
        for ln in open(proc):
            if ln.startswith("0::"):
                d = os.path.join(root, ln.strip()[3:].lstrip("/"))
                if os.path.exists(os.path.join(d, "memory.events")):
                    return d
    except OSError:
        pass
    return root


CGROUP = own_cgroup()


def anon_bytes(cg=None):
    with open(os.path.join(cg or CGROUP, "memory.stat")) as f:
        for ln in f:
            k, v = ln.split()
            if k == "anon":
                return int(v)
    raise RuntimeError("no anon in memory.stat")


def oom_kills(cg=None):
    with open(os.path.join(cg or CGROUP, "memory.events")) as f:
        for ln in f:
            k, v = ln.split()
            if k == "oom_kill":
                return int(v)
    return 0


def ledger_total(path):
    if not path or not os.path.exists(path):
        return 0.0
    return float(json.load(open(path)).get("total_usd", 0.0))


def may_start_mem(n_running, max_par, anon, oom_now, oom0, limit=MEM_LIMIT):
    """(ok, max_par) -- first run always may start; more only under the memory rule."""
    if oom_now > oom0:
        max_par = 1
    if n_running == 0:
        return True, max_par
    return (n_running < max_par and anon <= limit), max_par


def may_start_usd(ledger, inflight_budgets, budget, cap_total, score_reserve):
    """True if this run's whole budget still fits under the cap."""
    return ledger + inflight_budgets + budget + score_reserve <= cap_total + 1e-9


def run_cap(ledger, budget, cap_total, inflight_budgets, score_reserve):
    return round(min(ledger + budget, cap_total - inflight_budgets - score_reserve), 6)


ARMS5 = ("B", "P", "C", "R", "D2")
TRON_ARMS = ("D2",)          # default machine split: Tron runs D2 (1 at a time), vm3 the rest (2-3 at a time)


class Refuse(SystemExit):
    """Pre-flight refusal: nothing was started."""


def read_topics(path):
    """Topic file: one topic per line (blank lines and '#' comments ignored); at least one, no duplicates."""
    if not path or not os.path.isfile(path):
        raise Refuse(f"REFUSE: topic file missing: {path!r}")
    lines = [ln.strip() for ln in open(path) if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        raise Refuse(f"REFUSE: topic file {path} holds no topic line")
    if len(set(lines)) != len(lines):
        raise Refuse(f"REFUSE: topic file {path} repeats a topic")
    return lines


def check_manifest(path, build=None):
    """(manifest_sha, start_commit) of the tree; refuses if it differs from the frozen manifest file."""
    if not path or not os.path.isfile(path):
        raise Refuse(f"REFUSE: manifest file missing: {path!r}")
    if build is None:
        from tools.manifest.manifest import build
    want, now = json.load(open(path))["manifest_sha"], build()
    if now["manifest_sha"] != want:
        raise Refuse(f"REFUSE: manifest mismatch: tree {now['manifest_sha']} != frozen {want} ({path})")
    return now["manifest_sha"], now["start_commit"]


def plan_jobs(topic, seeds, arms, rounds, cap_run, machine, driver="s1_oa", mock=None, tron_arms=TRON_ARMS):
    if driver == "s1_oa" and (cap_run is None or cap_run <= 0):   # s1_oa's Meter enforces the cap even in --mock
        raise Refuse("REFUSE: paid driver needs a per-run USD cap (--cap-run > 0)")
    bad = [x for x in arms if x not in ARMS5]
    if bad:
        raise Refuse(f"REFUSE: unknown arms {bad}; allowed {ARMS5}")
    topics = [topic] if isinstance(topic, str) else list(topic)
    jobs = []
    for ti, top in enumerate(topics):
        for s in seeds:
            for arm in arms:
                m = "tron" if arm in tron_arms else "vm3"
                if machine not in (m, "all"):
                    continue
                name = f"{arm}_s{s}" if len(topics) == 1 else f"{arm}_t{ti}_s{s}"
                j = {"name": name, "arm": arm, "seed": s, "rounds": rounds, "topic": top, "topic_index": ti,
                     "driver": driver, "budget_usd": float(cap_run or 0), "machine": m}
                if mock:
                    j["mock"] = mock
                jobs.append(j)
    return jobs


def build_cmd(job, out, py, key_file, ledger, cap, resume):
    drv = job.get("driver", "s1_run")
    cmd = [py, "-m", f"omega_harness.{drv}", "--arm", job["arm"], "--seed", str(job["seed"]),
           "--rounds", str(job["rounds"]), "--out", out]
    if job.get("topic"):
        cmd += ["--topic", job["topic"]]
    if job.get("mock"):
        cmd += ["--mock", job["mock"]]
    if drv == "s1_oa":
        cmd += ["--key-file", key_file, "--ledger", ledger, "--cap", str(cap), "--reserve", "0"]
    if resume:
        cmd.append("--resume")
    return cmd


def status_line(name, out, rounds, t0):
    rnd = 0   # transcript.jsonl has one line per TURN, not per round: report the last round number
    p = os.path.join(out, "transcript.jsonl")
    if os.path.exists(p):
        with open(p) as f:
            for ln in f:
                try:
                    rnd = max(rnd, int(json.loads(ln).get("round", 0)))
                except (ValueError, TypeError):
                    pass
    return f"{time.strftime('%H:%M:%S', time.gmtime())} {name} round={rnd}/{rounds} elapsed={int(time.time()-t0)}s"


def load_check_run(path=None):
    """check_run.py: --check-run PATH, else $CHECK_RUN, else tools/launcher/check_run.py in this repo."""
    here = os.path.dirname(os.path.abspath(__file__))
    p = path or os.environ.get("CHECK_RUN") or os.path.join(here, "check_run.py")
    return [sys.executable, p]


def is_paid(job):
    """A run costs money unless it is a mock run: every paid driver (s1_run without mock, s1_oa) is capped."""
    return not job.get("mock")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default=None); ap.add_argument("--out-root", required=True)
    ap.add_argument("--topic-file", default=None); ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--arms", default=",".join(ARMS5)); ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--cap-run", type=float, default=None); ap.add_argument("--manifest", default=None)
    ap.add_argument("--machine", choices=("vm3", "tron", "all"), default="all")
    ap.add_argument("--driver", default="s1_oa"); ap.add_argument("--mock", default=None)
    ap.add_argument("--python", default=None, help="interpreter for runs (default $GC_V2_PYTHON, else this one)")
    ap.add_argument("--n", type=int, default=2); ap.add_argument("--mem-limit", type=int, default=MEM_LIMIT)
    ap.add_argument("--ledger", default=None); ap.add_argument("--key-file", default=None)
    ap.add_argument("--cap-total", type=float, required=True); ap.add_argument("--score-reserve", type=float, default=0.0)
    ap.add_argument("--resume", nargs="*", default=[]); ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--check-run", default=None)
    ap.add_argument("--status-every", type=int, default=60)
    a = ap.parse_args(argv)
    py = a.python or os.environ.get("GC_V2_PYTHON", sys.executable)   # s1_oa needs a python with openai
    if a.jobs:                     # legacy explicit job list (S1 batches)
        jobs, msha, scommit = json.load(open(a.jobs)), None, None
        if any(j.get("driver") == "s1_oa" and not j.get("mock") for j in jobs):
            # paid OpenAI jobs (S2) never start from a checkout that differs from the frozen manifest
            msha, scommit = check_manifest(a.manifest)
    else:                          # S2 path: all refusals happen before anything starts
        topic = read_topics(a.topic_file)
        msha, scommit = check_manifest(a.manifest)
        seeds = [int(x) for x in a.seeds.split(",") if x.strip()]
        arms = [x.strip() for x in a.arms.split(",") if x.strip()]
        jobs = plan_jobs(topic, seeds, arms, a.rounds, a.cap_run, a.machine, a.driver, a.mock)
        if not a.mock and a.cap_run * len(jobs) > a.cap_total + 1e-9:
            print(f"NOTE: {len(jobs)} runs x cap-run {a.cap_run} > cap-total {a.cap_total}; the batch stops at the cap")
    os.makedirs(a.out_root, exist_ok=True)
    env = dict(os.environ); env.pop("PYTHONPATH", None)
    oom0, max_par, running, rc_all = oom_kills(), max(1, a.n), {}, 0
    last_status = 0
    log = lambda m: print(f"{time.strftime('%H:%M:%S', time.gmtime())} {m}", flush=True)
    log(f"BATCH start_commit={scommit} manifest_sha={msha} jobs={[j['name'] for j in jobs]} cap_total={a.cap_total}")
    pending = list(jobs)
    while pending or running:
        for name, (p, job, out, t0) in list(running.items()):
            if p.poll() is not None:
                del running[name]
                log(f"END {name} rc={p.returncode} ledger={ledger_total(a.ledger):.6f}")
                if not a.no_check:
                    c = subprocess.run(load_check_run(a.check_run) + [out, job["arm"], str(job["rounds"])], capture_output=True, text=True)
                    log(f"CHECK {name} {'ok' if c.returncode == 0 else 'FAILED'} {c.stdout.strip()[-200:]}")
                    if c.returncode != 0:
                        pending, rc_all = [], 4
        if time.time() - last_status >= a.status_every:
            for name, (p, job, out, t0) in running.items():
                print(status_line(name, out, job["rounds"], t0), flush=True)
            last_status = time.time()
        if pending:
            job = pending[0]; name = job["name"]; out = os.path.join(a.out_root, name)
            resume = name in a.resume
            if not resume and os.path.lexists(out) and os.listdir(out):
                log(f"SKIP {name}: out exists (no re-runs; use --resume {name})"); pending.pop(0); continue
            ok, max_par = may_start_mem(len(running), max_par, anon_bytes(), oom_kills(), oom0, a.mem_limit)
            if ok:
                infl = sum(float(j.get("budget_usd", 0)) for _, j, _, _ in running.values())
                led, b = ledger_total(a.ledger), float(job.get("budget_usd", 0))
                if is_paid(job) and not may_start_usd(led, infl, b, a.cap_total, a.score_reserve):
                    log(f"BLOCK {name}: ledger {led:.4f} + inflight {infl} + budget {b} + reserve {a.score_reserve} > cap {a.cap_total}")
                    pending, rc_all = [], 3
                    continue
                cap = run_cap(led, b, a.cap_total, infl, a.score_reserve)
                lf = open(os.path.join(a.out_root, name + (".resume" if resume else "") + ".log"), "a")
                lf.write(f"LAUNCH {name} start_commit={scommit} manifest_sha={msha} cap={cap}\n"); lf.flush()
                p = subprocess.Popen(build_cmd(job, out, py, a.key_file, a.ledger, cap, resume),
                                     stdout=lf, stderr=subprocess.STDOUT, env=env, start_new_session=True)
                running[name] = (p, job, out, time.time()); pending.pop(0)
                log(f"START {name} pid={p.pid} resume={resume} anon={anon_bytes()} oom={oom_kills()} max_par={max_par}")
                time.sleep(5)
                continue
        time.sleep(5)
    log(f"DONE rc={rc_all} ledger={ledger_total(a.ledger):.6f}")
    return rc_all


if __name__ == "__main__":
    sys.exit(main())
