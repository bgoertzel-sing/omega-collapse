"""Batch-1 guard step and memory check (docs/DIRECT_TEST_PLAN.md) on made-up runs."""
import json

import pytest

from omega_collapse.eval import pipeline
from omega_collapse.metrics import lexical, semantic, vendi
from omega_harness import s2_eval
from tools.direct_test import guard, memcheck

NAMES = ("ada", "bo", "cy")


def make_run(root, arm, seed, turnover=True, held_from=151, failed=0):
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
    assert set(res) == {"view", "stop_if_R_jumps_above", "arms", "runs", "decision", "left_out"}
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


def test_invalid_d2_and_p_runs_are_left_out(batch1, tmp_path):
    import shutil
    shutil.rmtree(batch1 / "D2_s12")
    make_run(batch1, "D2", 12, failed=300)
    for s in (12, 13):                                  # one valid P run is left: no jump rate for P
        (batch1 / f"P_s{s}" / "gate.json").unlink()
    code, out = run_guard(batch1, tmp_path)
    res = json.loads(out.read_text())
    assert code in (0, 3) and set(res["left_out"]) == {"D2 seed 12", "P seed 12", "P seed 13"}
    assert len(res["runs"]) == 9 and res["arms"]["P"]["jumps"] is None and res["arms"]["R"]["jumps"] is not None


def test_a_missing_run_needs_a_failed_memory_check(batch1, tmp_path):
    import shutil
    shutil.rmtree(batch1 / "P_s13")
    assert run_guard(batch1, tmp_path)[0] == 2
    shutil.rmtree(batch1 / "D2_s12")
    make_run(batch1, "D2", 12, turnover=False)
    code, out = run_guard(batch1, tmp_path)
    assert code in (0, 3) and set(json.loads(out.read_text())["left_out"]) == {"D2 seed 12", "P seed 13"}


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


@pytest.mark.parametrize("late,last,ok", [(25, 10, True), (24, 10, False), (25, 9, False), (20, 3, False), (38, 30, True)])
def test_memory_mark_is_25_and_10(tmp_path, late, last, ok):
    d = make_run(tmp_path, "R", 1)
    rounds = [195] * last + [150] * (late - last) + [50] * (60 - late)
    for f in d.glob("mem/agents/*/wmtm/_wmtm_state.json"):
        f.write_text(json.dumps({"store": {"items": [{"content": f"[round {r}] ada: hello"} for r in rounds]}}))
    assert memcheck.check(str(d))["ok"] is ok


def test_the_counts_are_judged_only_at_200_rounds(tmp_path):
    d = make_run(tmp_path, "R", 1, held_from=1)
    assert not memcheck.check(str(d))["ok"] and memcheck.check(str(d), rounds=12)["ok"]
    assert guard.run_problems(d, "R") and guard.run_problems(d, "R", rounds=12) == []
    off = make_run(tmp_path, "R", 2, turnover=False)
    assert not memcheck.check(str(off), rounds=12)["ok"]        # the setting is still checked


def die(d, done=50):
    g = json.loads((d / "gate.json").read_text())
    (d / "gate.json").write_text(json.dumps({**g, "status": "failed", "rounds_done": done}))


def test_a_dead_run_is_invalid_but_not_a_failed_memory_check(tmp_path):
    d = make_run(tmp_path, "D2", 11, held_from=1)
    die(d)
    bad = guard.run_problems(d, "D2")
    assert bad and not guard.ends_launches("D2", bad) and guard.ends_launches("R", bad)
    off = make_run(tmp_path, "D2", 12, turnover=False)
    die(off)
    assert guard.ends_launches("D2", guard.run_problems(off, "D2"))


def test_guard_step_names_a_dead_run_without_closing_files(batch1, tmp_path):
    for f in ("gate.json", "flags.json"):
        (batch1 / "P_s12" / f).unlink()
    code, out = run_guard(batch1, tmp_path)
    assert code in (0, 3) and set(json.loads(out.read_text())["left_out"]) == {"P seed 12"}


@pytest.mark.parametrize("arm", ["R", "B"])
def test_guard_step_refuses_an_invalid_r_or_b_run(batch1, tmp_path, arm):
    die(batch1 / f"{arm}_s12")
    code, out = run_guard(batch1, tmp_path)
    assert code == 2 and not out.exists()
