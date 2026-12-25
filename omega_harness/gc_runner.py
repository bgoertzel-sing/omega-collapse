"""Long-lived GoalChainer v2 runner: one warm v2 process per agent stream, JSON lines over stdin/stdout.

Two roles in one standard-library file:

* Server. Runs INSIDE the GoalChainer v2 environment, never in omega-collapse's interpreter:

      <v2 env>/bin/python -I -B gc_runner.py serve [--mem-mb N] [--inferences N] [--timeout-seconds S]

  It reads one JSON object per line from stdin and writes one JSON object per line to stdout. It only calls
  v2's public request API (goal_chainer.requests.run_request for a "review", goal_chainer.motivation.
  run_motivation_request for "observe", "attempt" and "status"), the same API wmtm's v2_runner.py uses. The
  difference from wmtm's runner is that this one loops over requests, so the engine stays warm for a whole run.
  -B keeps the read-only runtime free of new bytecode files (the v2 package is an editable install).

* Client (GCRunner). Used by the host (omega-collapse code, any Python >= 3.10). It starts the server as a
  separate process in its own session, sends requests, measures round-trip time, reads the server's RSS from
  /proc and kills the process group on close or timeout. omega-collapse never imports goal_chainer: v2 is
  GPL-3.0-only AND MIT AND Apache-2.0 and is installed separately; nothing of it is copied here.

Line protocol (gc-runner-v1):
  request   {"id": any, "request": <a v2 request object>, "full": false}
            {"id": any, "op": "ping" | "exit"}
  response  {"id": ..., "ok": true, "result": <v2 answer>, "s": seconds inside the server, "rss_mb": float}
            {"id": ..., "ok": false, "error": "<Type>: <message>", "s": ..., "rss_mb": ...}
A review answer drops review.domain, review.review_policy, review.readset and review.readings unless "full" is
true (as wmtm's v2_runner does): they repeat the domain and the inputs and only cost pipe bandwidth.
"""
from __future__ import annotations

import json
import os
import selectors
import signal
import subprocess
import sys
import time

PROTOCOL = "gc-runner-v1"
DROP = ("domain", "review_policy", "readset", "readings")
DEFAULT_INFERENCES = 50_000_000
DEFAULT_TIMEOUT_S = 120.0


def rss_mb(pid=None):
    """Current resident set size of a process in MB (VmRSS from /proc), or None."""
    try:
        with open("/proc/%s/status" % (pid or "self"), encoding="ascii") as fh:
            for line in fh:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except OSError:
        return None
    return None


# ----------------------------------------------------------------------------------------------- server

def _cap(mb):
    if not mb:
        return
    try:
        import resource
        lim = int(mb) * 1024 * 1024
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        if hard != resource.RLIM_INFINITY:
            lim = min(lim, hard)
        resource.setrlimit(resource.RLIMIT_AS, (lim, hard))
    except Exception:   # noqa: BLE001
        pass


def _versions():
    out = {"python": sys.version.split()[0], "protocol": PROTOCOL}
    try:
        from importlib import metadata
        for d in ("pymetta", "omegaclaw-goalchainer"):
            try:
                out[d] = metadata.version(d)
            except Exception:   # noqa: BLE001
                out[d] = None
    except Exception:   # noqa: BLE001
        pass
    return out


def serve(inferences=DEFAULT_INFERENCES, timeout_seconds=DEFAULT_TIMEOUT_S, mem_mb=0, stdin=None, stdout=None):
    _cap(mem_mb)
    out = stdout or sys.stdout
    sys.stdout = sys.stderr          # anything the library prints goes to stderr, never into the protocol
    inp = stdin or sys.stdin
    from goal_chainer.motivation import run_motivation_request
    from goal_chainer.requests import run_request
    from goal_chainer.runtime.budget import RunBudget

    def send(obj):
        out.write(json.dumps(obj, allow_nan=False) + "\n")
        out.flush()

    send({"id": None, "ok": True, "ready": True, "versions": _versions(), "pid": os.getpid(), "rss_mb": rss_mb()})
    for line in inp:
        line = line.strip()
        if not line:
            continue
        t0 = time.perf_counter()
        rid = None
        try:
            msg = json.loads(line)
            rid = msg.get("id")
            op = msg.get("op")
            if op == "exit":
                send({"id": rid, "ok": True, "bye": True, "rss_mb": rss_mb()})
                break
            if op == "ping":
                send({"id": rid, "ok": True, "s": 0.0, "rss_mb": rss_mb()})
                continue
            req = msg["request"]
            budget = RunBudget(inference_budget=int(msg.get("inferences") or inferences),
                               timeout_seconds=float(msg.get("timeout_seconds") or timeout_seconds))
            if req.get("operation") == "review":
                res = run_request(req, budget=budget)
                rv = res.get("review") if isinstance(res, dict) else None
                if isinstance(rv, dict) and not msg.get("full"):
                    res = dict(res)
                    res["review"] = {k: v for k, v in rv.items() if k not in DROP}
            else:
                res = run_motivation_request(req, budget=budget)
            send({"id": rid, "ok": True, "result": res, "s": round(time.perf_counter() - t0, 6), "rss_mb": rss_mb()})
        except Exception as e:   # noqa: BLE001  errors are reported on the line, never raised out of the loop
            send({"id": rid, "ok": False, "error": "%s: %s" % (type(e).__name__, str(e)[:2000]),
                  "s": round(time.perf_counter() - t0, 6), "rss_mb": rss_mb()})


# ----------------------------------------------------------------------------------------------- client

class RunnerError(RuntimeError):
    pass


class GCRunner:
    """Host-side handle on one warm v2 runner process (one per agent stream)."""

    def __init__(self, python, *, inferences=DEFAULT_INFERENCES, timeout_seconds=DEFAULT_TIMEOUT_S, mem_mb=1536,
                 start_timeout=180.0, script=None, cwd=None, stderr_path=None):
        self.python = python
        self.script = script or os.path.abspath(__file__)
        self.timeout_seconds = float(timeout_seconds)
        # v2 starts one evaluation worker per CPU it sees, each with its own memory; requests come one at a time
        args = [python, "-I", "-B", "-X", "cpu_count=1", self.script, "serve", "--inferences", str(int(inferences)),
                "--timeout-seconds", str(float(timeout_seconds)), "--mem-mb", str(int(mem_mb))]
        env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": os.environ.get("HOME", "/tmp"), "TZ": "UTC"}
        # glibc allocator settings only (memory use, never results); absent unless the run's environment sets them
        env.update({k: v for k, v in os.environ.items() if k.startswith("MALLOC_")})
        self._err = open(stderr_path, "ab") if stderr_path else subprocess.DEVNULL
        self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._err,
                                     cwd=cwd, env=env, start_new_session=True)
        self._sel = selectors.DefaultSelector()
        self._sel.register(self.proc.stdout, selectors.EVENT_READ)
        self._buf = b""
        self._n = 0
        t0 = time.perf_counter()
        hello = self._read(start_timeout)
        self.start_s = round(time.perf_counter() - t0, 3)
        if not hello.get("ready"):
            raise RunnerError("runner did not start: %r" % (hello,))
        self.versions = hello.get("versions")
        self.pid = self.proc.pid

    def _read(self, timeout):
        deadline = time.monotonic() + timeout
        while b"\n" not in self._buf:
            left = deadline - time.monotonic()
            if left <= 0:
                self.kill()
                raise RunnerError("runner timeout after %.1f s" % timeout)
            if not self._sel.select(left):
                continue
            chunk = os.read(self.proc.stdout.fileno(), 1 << 20)
            if not chunk:
                raise RunnerError("runner exited (rc=%s)" % self.proc.poll())
            self._buf += chunk
        line, self._buf = self._buf.split(b"\n", 1)
        return json.loads(line.decode("utf-8"))

    def call(self, request, *, full=False, timeout=None):
        """Send one v2 request; -> (response dict, round-trip seconds). Raises RunnerError on a protocol failure;
        a v2 refusal comes back as response["ok"] == False."""
        self._n += 1
        msg = {"id": self._n, "request": request}
        if full:
            msg["full"] = True
        t0 = time.perf_counter()
        self.proc.stdin.write((json.dumps(msg, allow_nan=False) + "\n").encode("utf-8"))
        self.proc.stdin.flush()
        resp = self._read(timeout or self.timeout_seconds + 30.0)
        dt = time.perf_counter() - t0
        if resp.get("id") != self._n:
            raise RunnerError("out-of-order response %r != %r" % (resp.get("id"), self._n))
        return resp, dt

    def rss_mb(self):
        return rss_mb(self.proc.pid)

    def kill(self):
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.write(b'{"id": "exit", "op": "exit"}\n')
                self.proc.stdin.flush()
                self.proc.wait(timeout=10)
            except Exception:   # noqa: BLE001
                pass
        self.kill()
        try:
            self.proc.wait(timeout=5)
        except Exception:   # noqa: BLE001
            pass
        if self._err not in (None, subprocess.DEVNULL):
            self._err.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="GoalChainer v2 long-lived runner (" + PROTOCOL + ")")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--inferences", type=int, default=DEFAULT_INFERENCES)
    s.add_argument("--timeout-seconds", type=float, default=DEFAULT_TIMEOUT_S)
    s.add_argument("--mem-mb", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        serve(a.inferences, a.timeout_seconds, a.mem_mb)


if __name__ == "__main__":
    main()
