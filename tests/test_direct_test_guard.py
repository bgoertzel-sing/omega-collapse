"""Batch-1 guard step and memory check (docs/DIRECT_TEST_PLAN.md) on made-up runs."""
import json

import pytest

from omega_collapse.eval import pipeline
from omega_collapse.metrics import lexical, semantic, vendi
from omega_harness import s2_eval
from tools.direct_test import guard, memcheck

NAMES = ("ada", "bo", "cy")


def make_run(root, arm, seed, turnover=True, held_from=150, failed=0):
    d = root / f"{arm}_s{seed}"
    d.mkdir(parents=True)
    recs = [{"run_id": d.name, "arm": arm, "round": r, "turn": 3 * (r - 1) + i, "speaker": n,
             "text": f"{arm} {seed} says word{r} and word{r + 1} number {i}"}
            for r in range(1, 201) for i, n in enumerate(NAMES)]
    (d / "transcript.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    (d / "gate.json").write_text(json.dumps({"zero_embeddings": 0, "records_written": 600, "records_indexed": 600,
                                             "seed": seed, "status": "ok", "rounds_done": 200, "rounds_target": 200}))
    pf = None
    if arm in guard.MEMORY_ARMS:
        pf = {"wmtm_effective": {n: {"wm_turnover": turnover} for n in NAMES}}
        if arm == "D2":         # as the real D2: log in d2/, a failed move has only the disposition, no count in flags
            (d / "d2").mkdir()
            (d / "d2" / "controller_log.jsonl").write_text("".join(
                json.dumps({"event": "move", "disposition": "failed" if i < failed else "accepted"}) + "\n"
                for i in range(600)))
        else:
            pf["controller_turns"] = {"turns": 600, "failed": failed}
        for n in NAMES:
            s = d / "mem" / "agents" / n / "wmtm"
            s.mkdir(parents=True)
            items = {str(i): {"content": f"[round {held_from + i}] ada: hello"} for i in range(50)}
            (s / "_wmtm_state.json").write_text(json.dumps({"store": {"items": items}}))
    (d / "flags.json").write_text(json.dumps({"arm": arm, "seed": seed, "topic": "t", "provider_flags": pf}))
    return d


@pytest.fixture
def batch1(tmp_path):
    root = tmp_path / "runs"
    for a in guard.ARMS:
        for s in guard.BATCH1:
            make_run(root, a, s)
    return root


def run_guard(root, tmp_path):
    out = tmp_path / "guard.json"
    code = guard.main(["--results", str(root), "--cache-dir", str(tmp_path / "c"), "--out", str(out), "--fake-embed"])
    return code, out


def test_guard_step_computes_and_prints_no_other_score(batch1, tmp_path, monkeypatch, capsys):
    def forbidden(*a, **k):
        raise AssertionError("a score other than jumps and continuity was computed")
    for mod in (semantic, vendi, lexical):
        for name, f in list(vars(mod).items()):
            if callable(f) and getattr(f, "__module__", None) == mod.__name__:
                monkeypatch.setattr(mod, name, forbidden)
    for mod, name in ((pipeline, "score_run"), (s2_eval, "score_one"), (s2_eval, "window_values"),
                      (s2_eval, "run_judge")):
        monkeypatch.setattr(mod, name, forbidden)
    code, out = run_guard(batch1, tmp_path)
    assert code in (0, 3)
    res = json.loads(out.read_text())
    assert json.loads(capsys.readouterr().out) == res
    assert set(res) == {"view", "stop_if_R_jumps_above", "arms", "runs", "decision"}
    assert set(res["arms"]) == set(guard.ARMS) and len(res["runs"]) == 12
    for row in list(res["arms"].values()) + list(res["runs"].values()):
        assert set(row) == {"jumps", "continuity"}
    assert (code == 3) == (res["arms"]["R"]["jumps"] > 0.16)


def test_stop_rule_is_above_16_percent():
    assert guard.decide(0.16) == "run batch 2"
    assert guard.decide(0.1601) == "stop"
    assert guard.decide(0.0) == "run batch 2"


@pytest.mark.parametrize("change", ["missing", "extra", "flag_off", "engine", "short"])
def test_refuses_and_computes_nothing(batch1, tmp_path, monkeypatch, capsys, change):
    import shutil
    if change == "extra":
        make_run(batch1, "R", 14)
    else:
        shutil.rmtree(batch1 / "R_s12")
        if change == "flag_off":
            make_run(batch1, "R", 12, turnover=False)
        elif change == "engine":
            make_run(batch1, "R", 12, failed=60)
        elif change == "short":
            d = make_run(batch1, "R", 12)
            g = json.loads((d / "gate.json").read_text())
            (d / "gate.json").write_text(json.dumps({**g, "rounds_done": 120}))
    monkeypatch.setattr(guard, "evaluate", lambda *a: pytest.fail("computed"))
    code, out = run_guard(batch1, tmp_path)
    assert code == 2 and not out.exists()
    assert "refused" in capsys.readouterr().out


def test_failed_d2_moves_count(tmp_path):
    assert guard.run_problems(make_run(tmp_path, "D2", 1), "D2") == []
    d = make_run(tmp_path, "D2", 2, failed=300)
    assert guard.controller_turns(d, "D2")["failed"] == 300
    assert guard.run_problems(d, "D2")


def test_memcheck(tmp_path):
    assert memcheck.check(str(make_run(tmp_path, "R", 1)))["ok"]
    assert not memcheck.check(str(make_run(tmp_path, "R", 2, turnover=False)))["ok"]
    assert not memcheck.check(str(make_run(tmp_path, "R", 3, held_from=1)))["ok"]      # filled early and froze
    assert not memcheck.check(str(make_run(tmp_path, "R", 4, held_from=120)))["ok"]    # nothing from the last 10 rounds
    assert not memcheck.check(str(tmp_path / "none"))["ok"]
