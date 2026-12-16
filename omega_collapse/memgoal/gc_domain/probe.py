"""Acceptance A1 evidence: load omega_d2.metta on the GoalChainer v2 runtime and review it.

Run from the repo root: python3 omega_collapse/memgoal/gc_domain/probe.py > omega_collapse/memgoal/gc_domain/probe.log
Each line is one v2 review through the v2_native core (stub runner under the v2 interpreter)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from omega_harness.drive import KINDS, Drive  # noqa: E402

LOW = {"novelty": 0.1, "coherence": 0.1, "uptake": 0.1, "closure": 0.1}
CASES = [
    ("unobserved levels", None, {}),
    ("novelty deficit 0.9", {**LOW, "novelty": 0.9}, {}),
    ("coherence deficit 0.9", {**LOW, "coherence": 0.9}, {}),
    ("closure 0.9, objection target own", {**LOW, "closure": 0.9}, {"objection_target_own": True}),
    ("novelty 0.9, dead ends develop_neglected+far_recall", {**LOW, "novelty": 0.9},
     {"dead_ends": ("develop_neglected", "far_recall")}),
    ("every kind dead-ended", None, {"dead_ends": KINDS}),
    ("all needs in band", LOW, {}),
]
d = Drive.from_config("probe", {"core": "v2_native", "explore_rate": 0.0})
try:
    print(f"domain {d.core.domain}")
    for label, levels, kw in CASES:
        if levels:
            d.observe(levels)
        r = d.review(**kw)
        print(f"{label}: disposition={r.disposition} proposal={r.proposed} contested={r.contested} "
              f"forbidden={r.forbidden} fingerprint={r.fingerprint}")
finally:
    d.close()
