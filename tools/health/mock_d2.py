"""D2's 200-round mock run with the health logging, and the decision comparison (order
t-2026-12-17-omega-collapse-health-logging, Do 4 and Acceptance 3).

    python -m tools.health.mock_d2 run --rounds 200 --seed 7 --out DIR [--core v2_native] [--stub-sensors]
    python -m tools.health.mock_d2 extract CONTROLLER_LOG DECISIONS_OUT
    python -m tools.health.mock_d2 compare DECISIONS_A DECISIONS_B

run: omega_collapse.memgoal.drive_controller.mock_run unchanged (mock agent LLM, mock extractor, HashEmbedder, the
v2_native core through gc_runner), with the topic added to flags.json. --stub-sensors replaces the sensors with the
StubSensors fallback, which is what every D2 mock run used before sensors.py reached main (the committed
evidence/d2-controller/run200a was made that way); without it the run uses NeedSensors with the calibrated params of
results/sensor_calib/thresholds.json (drive_controller.make_sensors; flags.json sensor_params names the file's sha256
and the params) on hash embeddings (flags.json sensor_embedder says so).
Afterwards the v2 sqlite stores are deleted (only reviewable files stay) and DIR/decisions.jsonl and DIR/mock_summary.json
are written.

decisions.jsonl: one line per "move" event, the keys of evidence/d2-controller/run200a_decisions.jsonl
(agent, chosen_by, contested, core, disposition, kind, levels, proposed, round, targets), sorted keys.
compare: line-by-line equality and the first differing line; exit 0 iff identical.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

KEYS = ("agent", "chosen_by", "contested", "core", "disposition", "kind", "levels", "proposed", "round", "targets")


def decisions(log) -> list:
    return [{k: e.get(k) for k in KEYS} for e in log if e.get("event") == "move"]


def write_decisions(log, path) -> str:
    text = "".join(json.dumps(d, sort_keys=True) + "\n" for d in decisions(log))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return hashlib.sha256(text.encode()).hexdigest()


def read_jsonl(path) -> list:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def compare(a, b) -> dict:
    A, B = read_jsonl(a), read_jsonl(b)
    first = next((i for i, (x, y) in enumerate(zip(A, B)) if x != y), None)
    if first is None and len(A) != len(B):
        first = min(len(A), len(B))
    disp = lambda L: [(x["round"], x["agent"], x["disposition"], x["kind"]) for x in L]  # noqa: E731
    return {"a": a, "b": b, "lines": [len(A), len(B)], "identical": first is None and len(A) == len(B),
            "first_difference": first, "dispositions_identical": disp(A) == disp(B),
            "a_line": A[first] if first is not None and first < len(A) else None,
            "b_line": B[first] if first is not None and first < len(B) else None}


def run(rounds, seed, out, core="v2_native", stub_sensors=False) -> dict:
    from omega_collapse.memgoal import drive_controller as C
    from omega_collapse.memgoal.smoke import TOPIC
    if stub_sensors:
        C.make_sensors = lambda sensors, topic_vec, thresholds=None: None   # DriveD2 then builds StubSensors
    r = C.mock_run(rounds, out, seed, core_config={"core": core})
    flags_p = os.path.join(out, "flags.json")
    flags = json.load(open(flags_p, encoding="utf-8"))
    flags.update(topic=TOPIC, sensors_mode="StubSensors (forced)" if stub_sensors else "default (make_sensors)")
    with open(flags_p, "w", encoding="utf-8") as fh:
        json.dump(flags, fh, indent=1, default=str)
    shutil.rmtree(os.path.join(out, "v2"), ignore_errors=True)
    log = r["hook"].log
    tsha = hashlib.sha256(open(os.path.join(out, "transcript.jsonl"), "rb").read()).hexdigest()
    summary = {"rounds": rounds, "seed": seed, "core": core, "sensors": flags.get("d2_sensors"),
               "stub_sensors_forced": stub_sensors, "digest": C.decision_digest(log),
               "decisions_sha256": write_decisions(log, os.path.join(out, "decisions.jsonl")),
               "transcript_sha256": tsha, "events": {ev: sum(e.get("event") == ev for e in log)
                                                    for ev in sorted({e.get("event") for e in log})},
               "d2_dispositions": flags.get("d2_dispositions"), "d2_v2_calls": flags.get("d2_v2_calls"),
               "d2_v2_failures": flags.get("d2_v2_failures"), "elapsed_s": flags.get("elapsed_s")}
    with open(os.path.join(out, "mock_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--rounds", type=int, default=200)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", required=True)
    p.add_argument("--core", default="v2_native")
    p.add_argument("--stub-sensors", action="store_true")
    p = sub.add_parser("extract")
    p.add_argument("log")
    p.add_argument("dest")
    p = sub.add_parser("compare")
    p.add_argument("a")
    p.add_argument("b")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        print(json.dumps(run(a.rounds, a.seed, a.out, a.core, a.stub_sensors), indent=1))
        return 0
    if a.cmd == "extract":
        print(write_decisions(read_jsonl(a.log), a.dest))
        return 0
    c = compare(a.a, a.b)
    print(json.dumps(c, indent=1))
    return 0 if c["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
