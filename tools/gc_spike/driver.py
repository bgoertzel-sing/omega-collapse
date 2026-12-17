"""Synthetic 3-agent, 200-round driver for the GoalChainer v2 spike.

One warm v2 runner (omega_harness/gc_runner.py) per agent stream. Each agent turn is one decision:

  1. observe   all four needs at tick t (tagged produced_by the agent's previous attempt, if that attempt has had no
               outcome yet: the outcome is recorded just before the agent's next move, ACCELERATED-GC.md §2 item 3)
  2. review    at tick t+1, readings: review_open detected, object_no_target detected on a seeded 30% of reviews
  3. choose    propose -> v2's action; escalate with a contested set -> seeded random choice among it (as wmtm's
               continue_on_tie surfaces it); hold / blocked / other escalation -> no move.
               On a seeded 10% of moves the host replaces the kind by a random admissible kind (exploration).
  4. attempt   at tick t+2 (only when there is a move), carrying the review's fingerprint
  5. world     the move's intrinsic effect, then one round of drift

The clock is synthetic: one tick (one second) per event from 2026-12-17T00:00:00Z, shared by all agents. Latency is
the host's round-trip time of observe + review + attempt for the decision. Status snapshots (not part of a
decision's latency) are taken every 25 rounds and at the end.

Run:  python3 -m tools.gc_spike.driver --out results/gc_spike/runA [--rounds 200] [--seed 1] [--extend-to 1050]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from omega_harness.gc_runner import GCRunner   # noqa: E402
from tools.gc_spike import world as W          # noqa: E402

V2_PYTHON = os.environ.get(
    "GC_V2_PYTHON",
    "/home/openclaw/research-agent/projects/omegaclaw/runtimes/goalchainer-v2-pymetta-native.2/src/.venv/bin/python")
T0 = dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc)
SOURCE = "host:gc-spike"


class Clock:
    def __init__(self):
        self.t = 0

    def tick(self):
        self.t += 1
        return (T0 + dt.timedelta(seconds=self.t)).isoformat()


def observation(need, level, at, produced_by=None):
    o = {"need": need, "level": float(level), "scale": [W.SCALE[0], W.SCALE[1]], "estimator": "deterministic",
         "source": SOURCE, "observed_at": at}
    if produced_by:
        o["produced_by"] = produced_by
    return o


def readings(at, norm_on):
    return [{"signal": "review_open", "state": "detected", "estimator": "deterministic", "source": SOURCE,
             "observed_at": at},
            {"signal": W.NORM_SIGNAL, "state": "detected" if norm_on else "refuted", "estimator": "deterministic",
             "source": SOURCE, "observed_at": at}]


def contested_ids(rv):
    out = []
    for x in (rv.get("escalation") or {}).get("contested") or ():
        a = x.get("action") if isinstance(x, dict) else x
        if isinstance(a, str) and a not in out:
            out.append(a)
    return out


def compact_changes(snapshot):
    """status snapshot -> {action: {need: {state, change, count}}} without the sample lists."""
    out = {}
    for c in (snapshot or {}).get("changes") or ():
        out.setdefault(c["action"], {})[c["need"]] = {"state": c.get("state"), "change": c.get("change"),
                                                     "count": c.get("count")}
    return out


class Stream:
    """One agent, its warm runner, its motivation stream and its host-side bookkeeping."""

    def __init__(self, agent, out_dir, domain_path, python, clock, log, recycle_every=0):
        self.agent = agent
        self.recycle_every = recycle_every
        self.python = python
        self.stderr_path = os.path.join(out_dir, agent.name + ".stderr.log")
        self.restarts = 0
        self.clock = clock
        self.log = log
        sdir = os.path.join(out_dir, "stores")
        os.makedirs(sdir, mode=0o700, exist_ok=True)
        os.chmod(sdir, 0o700)
        self.sel = {"store": os.path.join(sdir, agent.name + ".sqlite3"), "stream": agent.name}
        self.domain = {"path": domain_path}
        self.runner = GCRunner(python, stderr_path=self.stderr_path)
        self.records = 0
        self.pending = None          # attempt id still waiting for its outcome observation
        self.n_attempts = 0
        self.decisions = 0

    def call(self, req):
        resp, rt = self.runner.call(req)
        if not resp.get("ok"):
            raise RuntimeError("%s: v2 refused %s: %s" % (self.agent.name, req.get("operation"), resp.get("error")))
        return resp, rt

    def status(self):
        resp, rt = self.call({"domain": self.domain, "operation": "status", "motivation": self.sel,
                              "as_of": self.clock.tick()})
        return resp["result"]["snapshot"], rt

    def decide(self, rnd, extension=False):
        a = self.agent
        rec = {"agent": a.name, "round": rnd, "decision": self.decisions, "extension": extension,
               "records_before": self.records, "levels": dict(a.levels)}
        if self.recycle_every and self.decisions and self.decisions % self.recycle_every == 0:
            # host-side mitigation for runner RSS growth: a fresh process on the same stream (v2 keeps no state
            # outside the stream, so the decisions must not change)
            self.runner.close()
            self.runner = GCRunner(self.python, stderr_path=self.stderr_path)
            self.restarts += 1
            rec["runner_restarted"] = True
        # 1. observe all four needs
        at = self.clock.tick()
        obs = [observation(n, a.levels[n], at, self.pending) for n in W.NEEDS]
        resp, t_obs = self.call({"domain": self.domain, "operation": "observe", "motivation": self.sel,
                                 "observations": obs})
        rec["outcome_of"] = self.pending
        self.pending = None
        self.records += len(resp["result"].get("recorded") or ())
        # 2. review
        norm_on = a.norm_signal()
        at = self.clock.tick()
        req = {"domain": self.domain, "operation": "review", "motivation": self.sel,
               "context": {"review_id": "%s-r%03d" % (a.name, rnd), "subject": a.name, "trigger": "gc-spike-turn",
                           "as_of": at, "authority": "advisory", "readings": readings(at, norm_on)}}
        resp, t_rev = self.call(req)
        rv = resp["result"]["review"]
        disp = rv.get("disposition")
        prop = (rv.get("proposal") or {}).get("action") if disp == "propose" else None
        contested = contested_ids(rv) if disp == "escalate" else []
        hist = ((rv.get("motivation") or {}).get("history") or {})
        rec.update({"norm_signal": norm_on, "disposition": disp, "proposed": prop, "contested": contested,
                    "fingerprint": rv.get("fingerprint"), "v2_event_count": hist.get("event_count"),
                    "review_server_s": resp.get("s")})
        if disp == "propose":
            rec["predicted"] = {c["need"]: {"expected_change": c.get("expected_change"),
                                            "estimator": c.get("change_estimator")}
                                for c in (rv.get("proposal") or {}).get("predicted_need_changes") or ()}
        if disp == "hold":
            rec["hold"] = rv.get("hold")
        if disp in ("escalate", "blocked"):
            rec["escalation"] = rv.get("escalation")
            rec["blockers"] = rv.get("blockers")
        # 3. choose
        admissible = [k for k in W.KINDS if not (norm_on and k == W.NORM_KIND)]
        kind, source = None, None
        if prop:
            kind, source = prop, "v2"
        elif contested:
            kind, source = a.pick([k for k in contested if k in admissible]), "tie"
        if kind is not None and a.explore():
            kind, source = a.pick(admissible), "explore"
        rec.update({"kind": kind, "source": source})
        # 4. attempt
        t_att = 0.0
        if kind is not None:
            self.n_attempts += 1
            aid = "%s-a%04d" % (a.name, self.n_attempts)
            at = self.clock.tick()
            resp, t_att = self.call({"domain": self.domain, "operation": "attempt", "motivation": self.sel,
                                     "attempts": [{"attempt": aid, "action": kind, "applied_at": at,
                                                   "review_fingerprint": rv.get("fingerprint")}]})
            self.records += len(resp["result"].get("recorded") or ())
            self.pending = aid
            rec["attempt"] = aid
            rec["deltas"] = a.apply(kind)
        # 5. drift
        a.drift()
        rec.update({"t_observe": round(t_obs, 6), "t_review": round(t_rev, 6), "t_attempt": round(t_att, 6),
                    "latency": round(t_obs + t_rev + t_att, 6), "rss_mb": self.runner.rss_mb(),
                    "records_after": self.records})
        self.decisions += 1
        self.log.write(json.dumps(rec, sort_keys=True) + "\n")
        self.log.flush()
        return rec


def run(out_dir, rounds=200, seed=1, n_agents=3, extend_to=0, status_every=25, python=V2_PYTHON, recycle_every=0):
    os.makedirs(out_dir, exist_ok=True)
    domain_path = os.path.abspath(os.path.join(out_dir, "domain.metta"))
    with open(domain_path, "w", encoding="utf-8") as fh:
        fh.write(W.domain_text())
    clock = Clock()
    t_start = time.time()
    meta = {"seed": seed, "rounds": rounds, "agents": n_agents, "extend_to": extend_to, "python": python,
            "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "planted": list(W.PLANTED),
            "planted_mean": W.PLANTED_MEAN, "declared_planted": W.DECLARED[W.PLANTED[0]][W.PLANTED[1]],
            "explore_p": W.EXPLORE_P, "norm_p": W.NORM_P, "recycle_every": recycle_every}
    log = open(os.path.join(out_dir, "decisions.jsonl"), "w", encoding="utf-8")
    slog = open(os.path.join(out_dir, "status_checkpoints.jsonl"), "w", encoding="utf-8")
    streams = []
    try:
        for i in range(n_agents):
            s = Stream(W.Agent(seed, i), out_dir, domain_path, python, clock, log, recycle_every)
            streams.append(s)
        meta["runner_start_s"] = [s.runner.start_s for s in streams]
        meta["versions"] = streams[0].runner.versions

        def checkpoint(rnd):
            for s in streams:
                if s.records == 0:
                    continue
                snap, rt = s.status()
                slog.write(json.dumps({"agent": s.agent.name, "round": rnd, "records": s.records, "status_s": rt,
                                       "changes": compact_changes(snap),
                                       "not_sampled": len(snap.get("not_sampled") or ()),
                                       "excluded": len(snap.get("excluded") or ()),
                                       "event_count": (snap.get("history") or {}).get("event_count")},
                                      sort_keys=True) + "\n")
                slog.flush()

        rnd = 0
        for rnd in range(1, rounds + 1):
            for s in streams:
                s.decide(rnd)
            if rnd == 1 or rnd % status_every == 0:
                checkpoint(rnd)
            print("round %d records %s t=%.0fs" % (rnd, [s.records for s in streams], time.time() - t_start),
                  file=sys.stderr, flush=True)
        while extend_to and min(s.records for s in streams) < extend_to:
            rnd += 1
            for s in streams:
                if s.records < extend_to:
                    s.decide(rnd, extension=True)
            print("ext round %d records %s" % (rnd, [s.records for s in streams]), file=sys.stderr, flush=True)
        if extend_to:
            checkpoint(rnd)
        # final full snapshots (with samples and not_sampled lists) for the sampling tests
        for s in streams:
            snap, rt = s.status()
            with open(os.path.join(out_dir, "status_final_%s.json" % s.agent.name), "w", encoding="utf-8") as fh:
                json.dump({"status_s": rt, "records": s.records, "snapshot": snap}, fh, sort_keys=True)
        meta["rss_end_mb"] = [s.runner.rss_mb() for s in streams]
        meta["ok"] = True
    except Exception as e:   # noqa: BLE001  a crash is a stability result: record it, then re-raise
        meta["ok"] = False
        meta["error"] = "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        for s in streams:
            s.runner.close()
        log.close()
        slog.close()
        meta["wall_s"] = round(time.time() - t_start, 1)
        meta["final_records"] = [s.records for s in streams]
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=1, sort_keys=True)
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--rounds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--agents", type=int, default=3)
    ap.add_argument("--extend-to", type=int, default=0)
    ap.add_argument("--python", default=V2_PYTHON)
    ap.add_argument("--recycle-every", type=int, default=0,
                    help="restart each agent's runner process every N decisions (0: never)")
    a = ap.parse_args(argv)
    meta = run(a.out, a.rounds, a.seed, a.agents, a.extend_to, python=a.python, recycle_every=a.recycle_every)
    print(json.dumps(meta, sort_keys=True))


if __name__ == "__main__":
    main()
