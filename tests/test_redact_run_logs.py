"""dev-round-2 item 3: move.task and move.context_items are redacted wholesale (any length); builder is kept."""
import json

from tools.rt_tools import redact_run_logs as R


def test_context_items_and_task_redacted_wholesale(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / "d2").mkdir(parents=True)
    rec = {"round": 3, "agent": "A1", "move": {"kind": "ReviveStale", "target_ids": ["Q1"], "task": "Answer Q1: why?",
                                              "context_items": ["Why do birds turn?", "short"]}}
    (src / "d2" / "controller_log.jsonl").write_text(json.dumps(rec) + "\n")
    (src / "flags.json").write_text(json.dumps({"builder": "omega_harness.config.arm_config + x.LazyD2", "seed": 0}))
    R.main(str(src), str(dst))
    out = json.loads((dst / "d2" / "controller_log.jsonl").read_text())
    mv = out["move"]
    assert mv["kind"] == "ReviveStale" and mv["target_ids"] == ["Q1"] and out["round"] == 3
    assert mv["task"].startswith("<text len=15 sha256:")
    assert all(x.startswith("<text len=") for x in mv["context_items"])
    flags = json.loads((dst / "flags.json").read_text())
    assert flags["builder"] == "omega_harness.config.arm_config + x.LazyD2"
