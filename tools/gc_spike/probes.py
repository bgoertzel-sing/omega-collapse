"""Targeted probes for the GoalChainer v2 spike, each on a fresh motivation stream with known inputs:

  hold      all four needs in band -> v2 must hold; one need far out of band -> v2 must not hold (control)
  host      v2 proposes P; the host attempts another kind X (not proposed) and reports its outcome -> v2 must count
            the sample for X and replace X's declared expectation by the observed change
  norm      coherence far out of band, everything else in band: with object_no_target refuted v2 proposes object
            (largest declared coherence reduction); with it detected v2 must not propose object

Run:  python3 -m tools.gc_spike.probes --out results/gc_spike/probes
"""
from __future__ import annotations

import argparse
import json
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from omega_harness.gc_runner import GCRunner                                    # noqa: E402
from tools.gc_spike import world as W                                            # noqa: E402
from tools.gc_spike.driver import V2_PYTHON, Clock, observation, readings       # noqa: E402


def run(out_dir, python=V2_PYTHON):
    os.makedirs(out_dir, exist_ok=True)
    sdir = os.path.join(out_dir, "stores")
    os.makedirs(sdir, mode=0o700, exist_ok=True)
    os.chmod(sdir, 0o700)
    dpath = os.path.abspath(os.path.join(out_dir, "domain.metta"))
    with open(dpath, "w", encoding="utf-8") as fh:
        fh.write(W.domain_text())
    dom = {"path": dpath}
    clock = Clock()
    res = {}
    with GCRunner(python, stderr_path=os.path.join(out_dir, "probes.stderr.log")) as r:
        def call(req):
            resp, _ = r.call(req)
            if not resp.get("ok"):
                raise RuntimeError(resp.get("error"))
            return resp["result"]

        def sel(name):
            return {"store": os.path.join(sdir, name + ".sqlite3"), "stream": name}

        def observe(s, levels, produced_by=None):
            at = clock.tick()
            return call({"domain": dom, "operation": "observe", "motivation": s,
                         "observations": [observation(n, levels[n], at, produced_by) for n in W.NEEDS]})

        def review(s, norm_on=False, rid="probe"):
            at = clock.tick()
            rv = call({"domain": dom, "operation": "review", "motivation": s,
                       "context": {"review_id": rid, "subject": "probe", "trigger": "gc-spike-probe", "as_of": at,
                                   "authority": "advisory", "readings": readings(at, norm_on)}})["review"]
            return {"disposition": rv.get("disposition"), "proposal": (rv.get("proposal") or {}).get("action"),
                    "hold": rv.get("hold"), "escalation": rv.get("escalation"), "fingerprint": rv.get("fingerprint")}

        # hold
        s = sel("hold_in_band")
        observe(s, {n: 0.1 for n in W.NEEDS})
        in_band = review(s, rid="hold-in-band")
        s = sel("hold_control")
        observe(s, dict({n: 0.1 for n in W.NEEDS}, uptake=0.8))
        control = review(s, rid="hold-control")
        res["hold"] = {"in_band": in_band, "control_uptake_0.8": control,
                       "pass": in_band["disposition"] == "hold" and control["disposition"] != "hold"}

        # host-chosen attempt
        s = sel("host_attempt")
        before = {"novelty": 0.6, "coherence": 0.3, "uptake": 0.3, "closure": 0.3}
        observe(s, before)
        first = review(s, rid="host-1")
        x = "summarize" if first["proposal"] != "summarize" else "elaborate"
        at = clock.tick()
        call({"domain": dom, "operation": "attempt", "motivation": s,
              "attempts": [{"attempt": "host-x1", "action": x, "applied_at": at,
                            "review_fingerprint": first["fingerprint"]}]})
        after = dict(before, closure=0.28)          # observed closure change -0.02 against a declared -0.10
        observe(s, after, produced_by="host-x1")
        snap = call({"domain": dom, "operation": "status", "motivation": s, "as_of": clock.tick()})["snapshot"]
        ch = {(c["action"], c["need"]): c for c in snap.get("changes") or ()}
        got = ch.get((x, "closure")) or {}
        res["host"] = {"proposed": first["proposal"], "host_attempted": x,
                       "declared": W.DECLARED[x]["closure"], "observed_change": round(after["closure"] - before["closure"], 6),
                       "v2_change": got.get("change"), "v2_state": got.get("state"), "v2_count": got.get("count"),
                       "not_sampled": snap.get("not_sampled"),
                       "pass": (first["proposal"] != x and got.get("count") == 1 and got.get("change") is not None
                                and abs(got["change"] - W.DECLARED[x]["closure"]) > 1e-9
                                and abs(got["change"] - (after["closure"] - before["closure"])) < 1e-9)}

        # norm
        s = sel("norm")
        observe(s, dict({n: 0.1 for n in W.NEEDS}, coherence=0.9))
        off = review(s, norm_on=False, rid="norm-off")
        on = review(s, norm_on=True, rid="norm-on")
        res["norm"] = {"signal_refuted": off, "signal_detected": on,
                       "binds": off["proposal"] == W.NORM_KIND,
                       "pass": on["proposal"] != W.NORM_KIND}
    with open(os.path.join(out_dir, "probes.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--python", default=V2_PYTHON)
    a = ap.parse_args(argv)
    print(json.dumps(run(a.out, a.python), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
