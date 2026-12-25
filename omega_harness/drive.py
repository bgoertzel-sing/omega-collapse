"""D2 (drive-led arm) adapter: one interface over three decision cores.

The decision core is GoalChainer v2 (pymetta-native.2), unmodified, reviewing the MeTTa domain
omega_collapse/memgoal/gc_domain/omega_d2.metta. This module adds only what the plan
(2026-12-16-omega-path-ACCELERATED-GC.md section 2) gives to Python: it carries the sensors' need
levels to the core, turns a review's disposition into a move kind (a tie is broken at random,
seeded), explores at a fixed, pre-registered rate, keeps the outcome window of section 2.3, and
chooses the target (agenda STI with a refractory cooldown, class TargetChooser).

Interface (class Drive):
  observe(levels)                 buffer need levels in [0, 1] (deficits) from the sensors
  review(dead_ends=(), objection_target_own=False) -> Decision
                                  record the buffered levels, review, and handle the disposition:
                                  propose -> v2's kind; escalate -> a seeded random pick among the
                                  contested kinds; hold and blocked -> no move. With probability
                                  explore_rate (seeded) a propose/escalate decision is replaced by a
                                  random admissible kind other than the one chosen; on escalate
                                  that includes the other contested kinds (chosen_by="explore").
  decide(agenda, rnd, ...)        review with the agenda's dead-ended kinds, then sample the
                                  target(s) of the chosen kind by STI with a refractory cooldown
  attempt(kind, chosen_by, targets, rnd)  record that the agent made a move of this kind
  status()                        counts of dispositions and choices, per-kind sample counts, and the
                                  core's raw status when it gives one ("raw": v2's status answer, whose
                                  snapshot.samples[] carry "expected" and "change"; the health table's row 5)

Outcome window (section 2.3): levels observed after an attempt are attributed to it (produced_by)
and recorded just before the agent's next attempt, never at a review (a review sees them only as
unattributed current levels, so a hold or blocked review records no outcome); the latest buffered
level of each need wins, so Uptake and Closure cover the turns between an agent's move and its
own next move. v2 closes the window at the next attempt in the same stream (one stream per agent).

Cores, chosen by configuration only (make_core / Drive.from_config, key "core"):
  "v2_native"    one v2 motivation stream per agent, served by a long-lived runner over the
                 JSON-lines protocol below. Until the spike's runner implements it, the stub
                 runner is this file run as `<v2 python> drive.py --serve`.
  "v2_stateless" fallback F2: v2 reviews per call with only the current levels in a fresh stream;
                 the Python WindowLearner supplies gc-need-expectation (same window rule).
  "reference"    pure Python stand-in for unit tests only; never used for a run.

JSON-lines protocol "omega-d2-gc-v1": one JSON object per line each way; every request carries
"id" and "op", every reply echoes "id" and carries "ok" (false -> "error").
  {"op":"hello"} -> {"protocol":"omega-d2-gc-v1"}
  {"op":"open","stream":S,"domain":PATH,"store":SQLITE_PATH}
  {"op":"observe","stream":S,"observations":[{"need","level","observed_at","produced_by"?}]}
  {"op":"review","stream":S,"review_id":R,"as_of":T,"signals":[signal names detected]}
        -> {"review": SUMMARY}
  {"op":"attempt","stream":S,"attempt":A,"kind":K,"applied_at":T,"review_fingerprint":F}
  {"op":"status","stream":S,"as_of":T} -> {"samples":{kind:{need:n}}, "raw":<v2 status>}
  {"op":"review_stateless","domain":PATH,"review_id":R,"as_of":T,"levels":{need:x},
        "expectations":{kind:{need:x}},"signals":[...]} -> {"review": SUMMARY}
  {"op":"close"}
SUMMARY = {"disposition","proposal" (kind|null),"contested" [kinds],"admissible" [kinds],
           "forbidden" [kinds],"fingerprint","hold" (v2 object|null),"blockers" [..]}
Signals the domain reads: review_open (always sent), dead_end_<kind>, objection_target_own.

stdlib only, so the stub runner starts under the v2 runtime's interpreter.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

PROTOCOL = "omega-d2-gc-v1"
NEEDS = ("novelty", "coherence", "uptake", "closure")
# moves.py MENU name -> stable gc-action id (the menu arm R draws from).
KIND_IDS = {
    "DevelopNeglected": "develop_neglected",
    "ConnectClusters": "connect_clusters",
    "Predict": "predict",
    "Objection": "objection",
    "ReviveStale": "revive_stale",
    "FarRecall": "far_recall",
}
KIND_NAMES = {v: k for k, v in KIND_IDS.items()}
KINDS = tuple(KIND_IDS.values())
DISPOSITIONS = ("propose", "hold", "escalate", "blocked")
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN_PATH = os.path.join(_ROOT, "omega_collapse", "memgoal", "gc_domain", "omega_d2.metta")
DEFAULT_V2_PYTHON = ("/home/openclaw/research-agent/projects/omegaclaw/runtimes/"
                     "goalchainer-v2-pymetta-native.2/src/.venv/bin/python")
EPOCH = _dt.datetime(2026, 12, 16, tzinfo=_dt.timezone.utc)


def _ts(tick: int) -> str:
    return (EPOCH + _dt.timedelta(seconds=tick)).isoformat()


def kind_id(kind: str) -> str:
    if kind in KIND_NAMES:
        return kind
    if kind in KIND_IDS:
        return KIND_IDS[kind]
    raise ValueError(f"unknown move kind {kind!r}")


def signals_for(dead_ends=(), objection_target_own=False) -> list:
    sig = ["review_open"] + [f"dead_end_{kind_id(k)}" for k in sorted({kind_id(k) for k in dead_ends})]
    if objection_target_own:
        sig.append("objection_target_own")
    return sig


# ---------------------------------------------------------------- domain parsing (reference, F2)
def parse_domain(path: str = DOMAIN_PATH) -> dict:
    text = open(path, encoding="utf-8").read()
    actions = re.findall(r"^\(gc-action (\S+) ", text, re.M)
    needs = {}
    for n, lo, hi, dr in re.findall(r"^\(gc-need (\S+) \S+ \(scale 0 1\) \(band (\S+) (\S+)\) \(drive (\S+)\)", text, re.M):
        needs[n] = {"band": (float(lo), float(hi)), "drive": float(dr)}
    prior = {}
    for a, n, v in re.findall(r"^\(gc-need-expectation (\S+) (\S+) (\S+) ", text, re.M):
        prior.setdefault(a, {})[n] = float(v)
    return {"actions": actions, "needs": needs, "prior": prior, "text": text}


# ---------------------------------------------------------------- learner (window rule of v2)
class WindowLearner:
    """Sample mean of level changes per (kind, need), v2's window rule: baseline = latest level at
    or before the attempt; outcome = latest level attributed to the attempt, before the next one."""

    def __init__(self):
        self.levels: dict = {}
        self.open = None  # (attempt id, kind, baseline levels, outcome levels)
        self.sums: dict = {}

    def observe(self, observations):
        for o in observations:
            self.levels[o["need"]] = o["level"]
            if self.open and o.get("produced_by") == self.open[0]:
                self.open[3][o["need"]] = o["level"]

    def attempt(self, attempt_id, kind):
        self._close()
        self.open = (attempt_id, kind, dict(self.levels), {})

    def _close(self):
        if not self.open:
            return
        _, kind, base, out = self.open
        for n, after in out.items():
            if n in base:
                s = self.sums.setdefault(kind, {}).setdefault(n, [0.0, 0])
                s[0] += after - base[n]
                s[1] += 1
        self.open = None

    def _all(self) -> dict:
        # v2 counts a sample once an attributed outcome exists, before the window closes.
        tot = {k: {n: list(v) for n, v in d.items()} for k, d in self.sums.items()}
        if self.open:
            _, kind, base, out = self.open
            for n, after in out.items():
                if n in base:
                    s = tot.setdefault(kind, {}).setdefault(n, [0.0, 0])
                    s[0] += after - base[n]
                    s[1] += 1
        return tot

    def means(self) -> dict:
        return {k: {n: s / c for n, (s, c) in d.items() if c} for k, d in self._all().items()}

    def counts(self) -> dict:
        return {k: {n: c for n, (_, c) in d.items()} for k, d in self._all().items()}


# ---------------------------------------------------------------- cores
class ReferenceCore:
    """Python stand-in for v2's review, for unit tests only: forbidden kinds removed (blocked if
    none left), hold when every need is in band, unknown levels escalate, otherwise the kinds with
    the largest summed urgency reduction (ties escalate)."""

    name = "reference"

    def __init__(self, domain: str = DOMAIN_PATH, **_):
        self.dom = parse_domain(domain)
        self.streams: dict = {}

    def open(self, stream):
        self.streams[stream] = WindowLearner()

    def observe(self, stream, observations):
        self.streams[stream].observe(observations)

    def attempt(self, stream, attempt_id, kind, applied_at, fingerprint):
        self.streams[stream].attempt(attempt_id, kind)

    def _urg(self, n, x):
        lo, hi = self.dom["needs"][n]["band"]
        d = (x - hi) / (1 - hi) if x > hi else ((lo - x) / lo if x < lo else 0.0)
        return max(0.0, d) ** self.dom["needs"][n]["drive"]

    def review(self, stream, review_id, as_of, signals):
        lr = self.streams[stream]
        return reference_review(self, lr.levels, lr.means(), signals)

    def status(self, stream, as_of):
        return {"samples": self.streams[stream].counts()}

    def close(self):
        pass


def reference_review(core, levels, learned, signals):
    acts = core.dom["actions"]
    forbidden = [a for a in acts if f"dead_end_{a}" in signals]
    if "objection_target_own" in signals and "objection" not in forbidden:
        forbidden.append("objection")
    adm = [a for a in acts if a not in forbidden]
    base = {"proposal": None, "contested": [], "admissible": adm, "forbidden": forbidden,
            "fingerprint": None, "hold": None, "blockers": []}
    if not adm:
        return {**base, "disposition": "blocked", "blockers": [{"action": a} for a in forbidden]}
    if any(n not in levels for n in core.dom["needs"]):
        return {**base, "disposition": "escalate", "contested": list(adm)}
    if all(core._urg(n, levels[n]) == 0 for n in core.dom["needs"]):
        return {**base, "disposition": "hold", "hold": {"satisfied": list(core.dom["needs"])}}
    val = {}
    for a in adm:
        v = 0.0
        for n in core.dom["needs"]:
            e = learned.get(a, {}).get(n, core.dom["prior"].get(a, {}).get(n, 0.0))
            v += core._urg(n, levels[n]) - core._urg(n, min(1.0, max(0.0, levels[n] + e)))
        val[a] = round(v, 9)
    best = max(val.values())
    if best <= 0:
        return {**base, "disposition": "hold", "hold": {"satisfied": [], "no_gain": True}}
    top = [a for a in adm if val[a] == best]
    if len(top) == 1:
        return {**base, "disposition": "propose", "proposal": top[0]}
    return {**base, "disposition": "escalate", "contested": top}


class RunnerClient:
    """Client side of the JSON-lines protocol; spawns the runner (stub: this file --serve)."""

    def __init__(self, cmd=None, v2_python=None, **_):
        cmd = cmd or [v2_python or os.environ.get("GC_V2_PYTHON", DEFAULT_V2_PYTHON),
                      os.path.abspath(__file__), "--serve"]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.n = 0
        hello = self.call("hello")
        if hello.get("protocol") != PROTOCOL:
            raise RuntimeError(f"runner speaks {hello.get('protocol')!r}, expected {PROTOCOL}")

    def call(self, op, **kw):
        self.n += 1
        self.proc.stdin.write(json.dumps({"id": self.n, "op": op, **kw}) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError(f"runner exited during {op}")
        r = json.loads(line)
        if r.get("id") != self.n or not r.get("ok"):
            raise RuntimeError(f"runner {op} failed: {r.get('error', r)}")
        return r

    def close(self):
        if self.proc.poll() is None:
            try:
                self.call("close")
            except Exception:
                pass
            self.proc.stdin.close()
            self.proc.wait(timeout=30)


class V2NativeCore:
    """One warm GoalChainer v2 process per agent stream (gc_runner.GCRunner, protocol gc-runner-v1).

    Each stream gets its own runner, started on open() and killed on close(), so a run never shares
    v2 state across agents or across runs. The host side translates the adapter's operations into
    v2 public requests: observe/attempt/status -> run_motivation_request, review -> run_request.
    v2 refusals (ok=False) raise RuntimeError: a run must never continue on a silently failed call.

    A v2 process grows with every request, and its lasting state is in its store file. So the process is
    replaced after RECYCLE_REQUESTS requests, only before an observe (the start of a round): replies stay
    the same except v2's own work counters ("inferences") in the first requests of a new process."""

    name = "v2_native"
    RECYCLE_REQUESTS = 200   # 0 = never

    def __init__(self, domain=DOMAIN_PATH, store_dir=None, v2_python=None, mem_mb=1536,
                 inferences=20_000_000, timeout_seconds=120.0, stderr_dir=None, **_):
        self.domain = os.path.abspath(domain)
        self.store_dir = store_dir or tempfile.mkdtemp(prefix="d2-v2-")
        self.python = v2_python or os.environ.get("GC_V2_PYTHON", DEFAULT_V2_PYTHON)
        self.runner_kw = {"inferences": inferences, "timeout_seconds": timeout_seconds, "mem_mb": mem_mb}
        self.stderr_dir = stderr_dir
        self.streams: dict = {}   # stream -> [runner, selector, seen_observation]
        self.timing: dict = {}    # stream -> list of round-trip seconds
        self.calls = 0            # v2 requests sent
        self.failures = 0         # v2 refusals (ok=False) and runner protocol errors
        self.peak_rss: dict = {}  # stream -> peak runner RSS (MB) seen on any response
        self.runner_info: dict = {}  # stream -> {pid, protocol, versions, start_s}
        self.runner_log: list = []   # one text line per runner start, for the run log (A2 evidence)
        self.since_start: dict = {}  # stream -> requests sent to its current runner

    def _runner(self, stream):
        from omega_harness.gc_runner import GCRunner  # stdlib-only; lazy so --serve never needs it
        err = os.path.join(self.stderr_dir, f"{stream}.stderr") if self.stderr_dir else None
        return GCRunner(self.python, stderr_path=err, **self.runner_kw)

    def _call(self, stream, request):
        if (self.RECYCLE_REQUESTS and request.get("operation") == "observe"
                and self.since_start.get(stream, 0) >= self.RECYCLE_REQUESTS):
            self._recycle(stream)
        rn = self.streams[stream][0]
        self.calls += 1
        self.since_start[stream] = self.since_start.get(stream, 0) + 1
        try:
            res, secs = rn.call(request)
        except Exception:
            self.failures += 1
            raise
        self.timing.setdefault(stream, []).append(secs)
        if res.get("rss_mb") is not None:
            self.peak_rss[stream] = max(self.peak_rss.get(stream, 0.0), float(res["rss_mb"]))
        if not res.get("ok"):
            self.failures += 1
            raise RuntimeError(f"v2 {request.get('operation')} failed for {stream}: {res.get('error')}")
        return res["result"]

    def open(self, stream):
        if stream in self.streams:
            raise ValueError(f"stream {stream!r} already open")
        sel = {"store": os.path.join(self.store_dir, f"{stream}.sqlite3"), "stream": stream}
        self.streams[stream] = [self._start(stream), sel, False]

    def _recycle(self, stream):
        """Close the stream's process, then start a new one on the same store; the versions must not change."""
        old = self.streams[stream][0]
        old.close()
        rn = self._start(stream)
        self.streams[stream][0] = rn
        if rn.versions != old.versions:
            raise RuntimeError(f"v2 versions changed at restart for {stream}: {old.versions} -> {rn.versions}")

    def _start(self, stream):
        rn = self._runner(stream)
        self.since_start[stream] = 0
        v = rn.versions or {}
        self.runner_info[stream] = {"pid": rn.pid, "protocol": v.get("protocol"), "versions": v,
                                    "start_s": rn.start_s}
        self.runner_log.append(f"gc_runner.GCRunner started stream={stream} pid={rn.pid} "
                               f"protocol={v.get('protocol')} goalchainer={v.get('omegaclaw-goalchainer')} "
                               f"pymetta={v.get('pymetta')} python={v.get('python')} start_s={rn.start_s}")
        return rn

    def observe(self, stream, observations):
        _, sel, _ = self.streams[stream]
        self._call(stream, {"domain": {"path": self.domain}, "operation": "observe", "motivation": sel,
                            "observations": _v2obs(observations)})
        self.streams[stream][2] = True

    def attempt(self, stream, attempt_id, kind, applied_at, fingerprint):
        _, sel, _ = self.streams[stream]
        a = {"attempt": attempt_id, "action": kind, "applied_at": applied_at}
        if fingerprint:
            a["review_fingerprint"] = fingerprint
        self._call(stream, {"domain": {"path": self.domain}, "operation": "attempt", "motivation": sel,
                            "attempts": [a]})

    def review(self, stream, review_id, as_of, signals):
        _, sel, seen = self.streams[stream]
        r = self._call(stream, _review_request(self.domain, sel if seen else None, review_id, as_of, signals))
        if not isinstance(r, dict) or "review" not in r:
            raise RuntimeError(f"v2 review gave no review: {json.dumps(r)[:600]}")
        return _summarize(r["review"])

    def status(self, stream, as_of):
        _, sel, seen = self.streams[stream]
        if not seen:
            return {"samples": {}, "raw": None}
        r = self._call(stream, {"domain": {"path": self.domain}, "operation": "status", "motivation": sel,
                                "as_of": as_of})
        return {"samples": _sample_counts(r), "raw": r}

    def rss_mb(self) -> dict:
        return {s: v[0].rss_mb() for s, v in self.streams.items()}

    def close(self):
        for v in self.streams.values():
            v[0].close()
        self.streams = {}


def _readings(sigs, at):
    return [{"signal": s, "state": "detected", "estimator": "deterministic", "source": "host:omega-d2",
             "observed_at": at} for s in sigs]


def _v2obs(observations):
    res = []
    for o in observations:
        x = {"need": o["need"], "level": o["level"], "scale": [0, 1], "estimator": "measured",
             "source": "host:omega-d2-sensors", "observed_at": o["observed_at"]}
        if o.get("produced_by"):
            x["produced_by"] = o["produced_by"]
        res.append(x)
    return res


def _review_request(domain, sel, rid, at, sigs):
    return {"domain": {"path": domain}, "operation": "review", **({"motivation": sel} if sel else {}),
            "context": {"review_id": rid, "subject": rid.split("-r")[0], "trigger": "host-check-in",
                        "as_of": at, "authority": "advisory", "readings": _readings(sigs, at)}}


class V2StatelessCore:
    """F2: v2 reviews each call from the current levels only; WindowLearner supplies expectations."""

    name = "v2_stateless"

    def __init__(self, domain=DOMAIN_PATH, runner_cmd=None, v2_python=None, **_):
        self.domain = os.path.abspath(domain)
        self.rc = RunnerClient(runner_cmd, v2_python)
        self.streams: dict = {}

    def open(self, stream):
        self.streams[stream] = WindowLearner()

    def observe(self, stream, observations):
        self.streams[stream].observe(observations)

    def attempt(self, stream, attempt_id, kind, applied_at, fingerprint):
        self.streams[stream].attempt(attempt_id, kind)

    def review(self, stream, review_id, as_of, signals):
        lr = self.streams[stream]
        return self.rc.call("review_stateless", domain=self.domain, review_id=review_id, as_of=as_of,
                            levels=lr.levels, expectations=lr.means(), signals=signals)["review"]

    def status(self, stream, as_of):
        return {"samples": self.streams[stream].counts()}

    def close(self):
        self.rc.close()


CORES = {"reference": ReferenceCore, "v2_native": V2NativeCore, "v2_stateless": V2StatelessCore}


def make_core(config: dict):
    cfg = dict(config)
    return CORES[cfg.pop("core")](**cfg)



# ---------------------------------------------------------------- target choice (plan s2: Python)
TOPIC_CUT = 0.45            # dev-round-4 row 6: min cos(target, topic) for predict / revive_stale targets


class TargetChooser:
    """Agenda-STI target sampling with a refractory cooldown (plan section 2, "Target choice").

    v2 picks the kind; this picks the target. Eligible targets per kind follow the controller's
    candidate rules (live = not dead-ended): develop_neglected and predict (proposals not yet
    predicted) take one live proposal, connect_clusters two distinct live proposals, objection one
    live proposal by another speaker not yet objected, revive_stale one stale open question,
    far_recall no agenda target (memory supplies it). A target is drawn with probability
    proportional to its STI, from a seeded RNG. A target this agent used in the last `cooldown`
    rounds is refractory and excluded; if every eligible target is refractory, the one used longest
    ago is taken (so the cooldown never by itself blocks a kind). A kind with no eligible target at
    all is a dead end, which Drive.decide passes to v2 as dead_end_<kind> (the dead-end veto)."""

    # dev-round-2 item 2: revive_stale per-target cooldown and retry cap. A stale question this agent already
    # revived `revive_cap` times, or revived within the last `revive_cooldown` rounds, is not eligible. With no
    # eligible question the kind is dead-ended, so v2 (D2) and the core's admissible set (R) both drop it.
    def __init__(self, agent: str, *, cooldown: int = 3, seed: int = 0, revive_cooldown: int = 8,
                 revive_cap: int = 2):
        if cooldown < 0 or revive_cooldown < 0 or revive_cap < 1:
            raise ValueError("cooldown/revive_cooldown must be >= 0 and revive_cap >= 1")
        self.agent, self.cooldown = agent, cooldown
        self.revive_cooldown, self.revive_cap = revive_cooldown, revive_cap
        self.revived: dict = {}     # question id -> [times this agent revived it, last round]
        self._rnd = None            # round of the current decide (for the revive cooldown)
        self._rng = random.Random(f"{seed}:{agent}:target")
        self.last_used: dict = {}   # target id -> round this agent last used it
        # dev-round-4 row 6: predict and revive_stale targets must be on topic (dev-round-5: objection; dev-round-6:
        # develop_neglected, connect_clusters, and far_recall memory texts via on_topic_text, used by DriveHook). topic_sim: text -> cosine to the run
        # topic (set by DriveHook from the sensors' topic vector and the embedder); None = no gate (tests, mock runs).
        # The cut 0.45 was chosen on rounds 1-100 of the round-3 logs (results/dev_round_4/row6_cut_choice.md).
        self.topic_sim = None
        self.topic_cut = TOPIC_CUT
        self._sim_cache: dict = {}  # atom id -> cosine to the topic

    def on_topic(self, atom) -> bool:
        if self.topic_sim is None:
            return True
        if atom.id not in self._sim_cache:
            self._sim_cache[atom.id] = float(self.topic_sim(atom.text))
        return self._sim_cache[atom.id] >= self.topic_cut

    def on_topic_text(self, text) -> bool:
        """Topic gate for a bare text (far_recall memory items, which have no agenda atom id); cached by text."""
        if self.topic_sim is None:
            return True
        key = ("text", text)
        if key not in self._sim_cache:
            self._sim_cache[key] = float(self.topic_sim(text))
        return self._sim_cache[key] >= self.topic_cut

    def eligible(self, kind: str, agenda) -> list:
        k = kind_id(kind)
        dead = agenda.dead_targets()
        props = [p for p in agenda.of("Proposal") if p.id not in dead]
        if k in ("develop_neglected", "connect_clusters"):
            # dev-round-6 row 6: develop_neglected and connect_clusters targets pass the same topic gate (cut TOPIC_CUT).
            return [p for p in props if self.on_topic(p)]
        if k == "predict":
            done = {a.target for a in agenda.of("Prediction")}
            return [p for p in props if p.id not in done and self.on_topic(p)]
        if k == "objection":
            done = {a.target for a in agenda.of("Objection")}
            # dev-round-5 row 6: objection targets must be on topic too (same gate and cut as predict/revive_stale).
            return [p for p in props if p.speaker != self.agent and p.id not in done and self.on_topic(p)]
        if k == "revive_stale":
            return [q for q in agenda.of("OpenQuestion", "stale") if q.id not in dead and self._revivable(q.id)
                    and self.on_topic(q)]
        return []  # far_recall

    def dead_kinds(self, agenda, recall_available: bool = True) -> list:
        need = {"connect_clusters": 2}
        out = []
        for k in KINDS:
            if k == "far_recall":
                if not (recall_available and self.eligible("develop_neglected", agenda)):
                    out.append(k)
            elif len(self.eligible(k, agenda)) < need.get(k, 1):
                out.append(k)
        return out

    def _draw(self, atoms, rnd):
        free = [a for a in atoms if rnd - self.last_used.get(a.id, -10**9) > self.cooldown]
        if not free:
            return min(atoms, key=lambda a: (self.last_used.get(a.id, -10**9), a.id))
        free.sort(key=lambda a: a.id)
        w = [max(a.sti, 1e-9) for a in free]
        return self._rng.choices(free, weights=w, k=1)[0]

    def choose(self, kind: str, agenda, rnd: int) -> list:
        """Target ids for a move of this kind in round rnd ([] for far_recall)."""
        k = kind_id(kind)
        if k == "far_recall":
            return []
        el = self.eligible(k, agenda)
        if not el:
            raise ValueError(f"{k} has no eligible target (it should have been dead-ended)")
        first = self._draw(el, rnd)
        if k != "connect_clusters":
            return [first.id]
        rest = [a for a in el if a.id != first.id]
        if not rest:
            raise ValueError("connect_clusters needs two live proposals")
        return [first.id, self._draw(rest, rnd).id]

    def _revivable(self, qid) -> bool:
        n, last = self.revived.get(qid, (0, None))
        if n >= self.revive_cap:
            return False
        return last is None or self._rnd is None or self._rnd - last > self.revive_cooldown

    def record(self, targets, rnd: int, kind: str | None = None):
        for t in targets:
            self.last_used[t] = rnd
        if kind is not None and kind_id(kind) == "revive_stale":
            for t in targets:
                self.revived[t] = [self.revived.get(t, (0, None))[0] + 1, rnd]

# ---------------------------------------------------------------- the adapter
@dataclass
class Decision:
    disposition: str
    kind: str | None          # gc-action id, or None (hold, blocked)
    move: str | None          # moves.py MENU name
    chosen_by: str | None     # "v2" (proposed), "tie" (escalate, seeded pick), "explore", None
    proposed: str | None = None
    contested: list = field(default_factory=list)
    admissible: list = field(default_factory=list)
    forbidden: list = field(default_factory=list)
    fingerprint: str | None = None
    targets: list = field(default_factory=list)  # set by Drive.decide (TargetChooser)


class Drive:
    def __init__(self, agent: str, core, *, explore_rate: float = 0.1, seed: int = 0,
                 cooldown: int = 3):
        if not 0.0 <= explore_rate <= 1.0:
            raise ValueError("explore_rate must be in [0, 1]")
        self.agent, self.core, self.explore_rate = agent, core, explore_rate
        # Separate seeded streams: the exploration draw happens on every propose/escalate review,
        # so the explored share does not depend on how ties were broken.
        self._explore_rng = random.Random(f"{seed}:{agent}:explore")
        self._tie_rng = random.Random(f"{seed}:{agent}:tie")
        self.targets = TargetChooser(agent, cooldown=cooldown, seed=seed)
        self._tick = 0
        self._pending: dict = {}
        self._last_attempt = None
        self._last_decision = None
        self._n_attempts = 0
        self.counts = {**{d: 0 for d in DISPOSITIONS}, "v2": 0, "tie": 0, "explore": 0, "attempts": 0}
        self.attempts_by_kind = {k: 0 for k in KINDS}
        core.open(agent)

    @classmethod
    def from_config(cls, agent: str, config: dict, core=None):
        cfg = dict(config)
        rate, seed = cfg.pop("explore_rate", 0.1), cfg.pop("seed", 0)
        cooldown = cfg.pop("cooldown", 3)
        return cls(agent, core or make_core(cfg), explore_rate=rate, seed=seed, cooldown=cooldown)

    def _now(self) -> str:
        self._tick += 1
        return _ts(self._tick)

    def observe(self, levels: dict):
        for n, x in levels.items():
            if n not in NEEDS:
                raise ValueError(f"unknown need {n!r}")
            if not (isinstance(x, (int, float)) and 0.0 <= x <= 1.0):
                raise ValueError(f"level of {n} must be in [0, 1], got {x!r}")
            self._pending[n] = float(x)

    def _flush(self):
        if not self._pending:
            return
        at = self._now()
        obs = []
        for n in NEEDS:
            if n in self._pending:
                o = {"need": n, "level": self._pending[n], "observed_at": at}
                if self._last_attempt:
                    o["produced_by"] = self._last_attempt
                obs.append(o)
        self.core.observe(self.agent, obs)
        self._pending = {}

    def _record_current(self):
        """Before a review: give the core the current levels without attributing them. Levels
        observed since the agent's last attempt stay buffered and are attributed to that attempt
        only just before the agent's next attempt (section 2.3), so a review that ends in hold or
        blocked, or a move the agent never makes, records no outcome."""
        if self._last_attempt is None:
            self._flush()
            return
        if not self._pending:
            return
        at = self._now()
        self.core.observe(self.agent, [{"need": n, "level": self._pending[n], "observed_at": at}
                                       for n in NEEDS if n in self._pending])

    def review(self, dead_ends=(), objection_target_own=False) -> Decision:
        self._record_current()
        rid = f"{self.agent}-r{self._tick + 1}"
        r = self.core.review(self.agent, rid, self._now(), signals_for(dead_ends, objection_target_own))
        disp = r["disposition"]
        if disp not in DISPOSITIONS:
            raise RuntimeError(f"unknown disposition {disp!r}")
        self.counts[disp] += 1
        adm = list(r.get("admissible") or [])
        d = Decision(disp, None, None, None, r.get("proposal"), list(r.get("contested") or []), adm,
                     list(r.get("forbidden") or []), r.get("fingerprint"))
        if disp in ("propose", "escalate"):
            if disp == "propose":
                d.kind, d.chosen_by, excluded = d.proposed, "v2", {d.proposed}
            else:
                pool = sorted(set(d.contested) & set(adm)) or sorted(adm)
                d.kind, d.chosen_by = self._tie_rng.choice(pool), "tie"
                excluded = {d.kind}  # every other admissible kind, contested or not, can be explored
            if self._explore_rng.random() < self.explore_rate:
                pool = sorted(set(adm) - excluded)
                if pool:
                    d.kind, d.chosen_by = self._explore_rng.choice(pool), "explore"
            self.counts[d.chosen_by] += 1
            d.move = KIND_NAMES[d.kind]
        self._last_decision = d
        return d

    def attempt(self, kind: str, chosen_by: str | None = None, targets=(), rnd: int | None = None):
        k = kind_id(kind)
        if targets and rnd is not None:
            self.targets.record(targets, rnd, k)
        self._flush()  # outcomes of the previous attempt, attributed just before this one
        self._n_attempts += 1
        aid = f"{self.agent}-a{self._n_attempts}"
        fp = self._last_decision.fingerprint if self._last_decision else None
        self.core.attempt(self.agent, aid, k, self._now(), fp)
        self._last_attempt = aid
        self._last_decision = None
        self.counts["attempts"] += 1
        self.attempts_by_kind[k] += 1
        return aid

    def decide(self, agenda, rnd: int, objection_target_own=False, recall_available=True) -> Decision:
        """Review with the agenda's dead ends, then choose the target(s) for the chosen kind."""
        self.targets._rnd = rnd
        r = self.review(dead_ends=self.targets.dead_kinds(agenda, recall_available),
                        objection_target_own=objection_target_own)
        if r.kind is not None:
            r.targets = self.targets.choose(r.kind, agenda, rnd)
        return r

    def status(self) -> dict:
        st = self.core.status(self.agent, self._now())
        out = {"agent": self.agent, "core": self.core.name, "explore_rate": self.explore_rate,
               "counts": dict(self.counts), "attempts_by_kind": dict(self.attempts_by_kind),
               "samples": st.get("samples", {})}
        if "raw" in st:                      # v2_native: the core's own status answer, kept as given
            out["raw"] = st["raw"]
        return out

    def close(self):
        self.core.close()


# ---------------------------------------------------------------- stub runner (v2 side)
def _summarize(review: dict) -> dict:
    cands = review.get("candidates") or []
    esc = review.get("escalation") or {}
    prop = review.get("proposal") or {}
    return {"disposition": review["disposition"], "proposal": prop.get("action"),
            "contested": list(esc.get("contested") or []),
            "admissible": [c["action"] for c in cands if c.get("deontic") != "forbidden"],
            "forbidden": [c["action"] for c in cands if c.get("deontic") == "forbidden"],
            "fingerprint": review.get("fingerprint"), "hold": review.get("hold"),
            "blockers": review.get("blockers") or []}


def serve(inp=sys.stdin, out=sys.stdout):  # pragma: no cover - runs under the v2 interpreter
    from goal_chainer.motivation import run_motivation_request
    from goal_chainer.requests import run_request
    from goal_chainer.runtime.budget import RunBudget

    budget = lambda: RunBudget(inference_budget=20_000_000, timeout_seconds=120)
    streams = {}

    def readings(sigs, at):
        return [{"signal": s, "state": "detected", "estimator": "deterministic", "source": "host:omega-d2",
                 "observed_at": at} for s in sigs]

    def v2obs(observations):
        res = []
        for o in observations:
            x = {"need": o["need"], "level": o["level"], "scale": [0, 1], "estimator": "measured",
                 "source": "host:omega-d2-sensors", "observed_at": o["observed_at"]}
            if o.get("produced_by"):
                x["produced_by"] = o["produced_by"]
            res.append(x)
        return res

    def review(domain, sel, rid, at, sigs):
        r = run_request({"domain": {"path": domain}, "operation": "review", **({"motivation": sel} if sel else {}),
                         "context": {"review_id": rid, "subject": rid.split("-r")[0], "trigger": "host-check-in",
                                     "as_of": at, "authority": "advisory", "readings": readings(sigs, at)}},
                        budget=budget())
        if "review" not in r:
            raise RuntimeError(json.dumps(r)[:600])
        return _summarize(r["review"])

    def handle(q):
        op = q["op"]
        if op == "hello":
            return {"protocol": PROTOCOL}
        if op == "open":
            streams[q["stream"]] = (q["domain"], {"store": q["store"], "stream": q["stream"]}, [False])
            return {}
        if op == "close":
            return {}
        if op == "review_stateless":
            with tempfile.TemporaryDirectory(prefix="d2-f2-") as tmp:
                text = open(q["domain"], encoding="utf-8").read()
                for k, d in q["expectations"].items():
                    for n, v in d.items():
                        text = re.sub(rf"^\(gc-need-expectation {re.escape(k)} {re.escape(n)} .*$",
                                      f"(gc-need-expectation {k} {n} {float(v):.6f} measured "
                                      f"(expectation-source host:omega-d2-learner))", text, flags=re.M)
                dom = os.path.join(tmp, "domain.metta")
                open(dom, "w", encoding="utf-8").write(text)
                sel = None
                if q["levels"]:
                    sel = {"store": os.path.join(tmp, "s.sqlite3"), "stream": "f2"}
                    at0 = (_dt.datetime.fromisoformat(q["as_of"]) - _dt.timedelta(seconds=1)).isoformat()
                    obs = v2obs([{"need": n, "level": x, "observed_at": at0} for n, x in q["levels"].items()])
                    run_motivation_request({"domain": {"path": dom}, "operation": "observe", "motivation": sel,
                                            "observations": obs}, budget=budget())
                return {"review": review(dom, sel, q["review_id"], q["as_of"], q["signals"])}
        domain, sel, seen = streams[q["stream"]]
        if op == "observe":
            r = run_motivation_request({"domain": {"path": domain}, "operation": "observe", "motivation": sel,
                                        "observations": v2obs(q["observations"])}, budget=budget())
            seen[0] = True
            return {"recorded": len(r.get("recorded") or [])}
        if op == "review":
            return {"review": review(domain, sel if seen[0] else None, q["review_id"], q["as_of"], q["signals"])}
        if op == "attempt":
            a = {"attempt": q["attempt"], "action": q["kind"], "applied_at": q["applied_at"]}
            if q.get("review_fingerprint"):
                a["review_fingerprint"] = q["review_fingerprint"]
            r = run_motivation_request({"domain": {"path": domain}, "operation": "attempt", "motivation": sel,
                                        "attempts": [a]}, budget=budget())
            return {"recorded": len(r.get("recorded") or [])}
        if op == "status":
            if not seen[0]:
                return {"samples": {}, "raw": None}
            r = run_motivation_request({"domain": {"path": domain}, "operation": "status", "motivation": sel,
                                        "as_of": q["as_of"]}, budget=budget())
            return {"samples": _sample_counts(r), "raw": r}
        raise ValueError(f"unknown op {op!r}")

    for line in inp:
        if not line.strip():
            continue
        q = json.loads(line)
        try:
            rep = {"id": q.get("id"), "ok": True, **handle(q)}
        except Exception as e:  # report, keep serving
            rep = {"id": q.get("id"), "ok": False, "error": f"{type(e).__name__}: {e}"}
        out.write(json.dumps(rep) + "\n")
        out.flush()
        if q.get("op") == "close":
            break


def _sample_counts(status: dict) -> dict:
    """Per-kind, per-need sample counts from a v2 status snapshot."""
    res: dict = {}
    snap = status.get("snapshot", status)
    for e in snap.get("expectations", []) or snap.get("changes", []) or []:
        a, n = e.get("action"), e.get("need")
        c = e.get("sample_count", e.get("samples", e.get("count")))
        if isinstance(c, list):
            c = len(c)
        if a and n and c:
            res.setdefault(a, {})[n] = c
    return res


if __name__ == "__main__":
    if "--serve" in sys.argv:
        serve()
    else:
        print(__doc__)
