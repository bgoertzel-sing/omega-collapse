"""Final analysis of the direct test (tools/direct_test/decide.py) on made-up numbers and made-up runs."""
import json

import pytest

from tools.direct_test import decide as D
from tools.direct_test import guard, rules

from tests.test_direct_test_guard import make_run

NOISE = (0.000, 0.002, -0.002, 0.001, -0.001, 0.000)


def numbers(b=0.20, p=0.20, r=0.25, d2=0.30, full=None, trimmed=None, decline=0.05, jumps=0.05, invalid=None):
    """What measure() returns, with the given arm means."""
    mean = {"B": b, "P": p, "R": r, "D2": d2}
    bad = invalid or {}

    def view(m):
        return {(a, s): {"primary": m[a] + e} for a in m for s, e in zip(D.SEEDS, NOISE) if (a, s) not in bad}
    return {"invalid": bad, "equal": view(mean), "full": view({**mean, **(full or {})}),
            "trimmed": {k: v["primary"] for k, v in view({**mean, **(trimmed or {})}).items()},
            "decline": {("B", s): decline + e for s, e in zip(D.SEEDS, NOISE)}, "decline_error": None,
            "guards": {a: {"jumps": jumps if a in ("R", "D2") else 0.0, "continuity": 0.9} for a in mean}}


def test_both_pass():
    a = D.answers(numbers())
    assert a["Q1"]["conclusion"] == a["Q2"]["conclusion"] == rules.PASS
    assert "did lose diversity" in a["Q1"]["headline"]
    assert a["Q1"]["equal"]["difference"] == pytest.approx(0.05)
    assert a["Q2"]["equal"]["difference"] == pytest.approx(0.05)       # D2g against R, not against B


def test_no_decline_in_b_changes_the_words_not_the_pass():
    a = D.answers(numbers(decline=0.0))
    assert a["Q1"]["conclusion"] == rules.PASS and "lose diversity" not in a["Q1"]["headline"]


def test_jumping_blocks_the_pass():
    a = D.answers(numbers(jumps=0.10))
    assert a["Q1"]["conclusion"] == a["Q2"]["conclusion"] == rules.JUMPING


def test_length_check_only_adds_words():
    a = D.answers(numbers(trimmed={"R": 0.21}))
    assert a["Q1"]["conclusion"] == rules.PASS and rules.REPLY_LENGTH in a["Q1"]["headline"]


def test_view_notes_reach_the_headline():
    assert rules.NOT_ALL_TEXT in D.answers(numbers(full={"R": 0.21}))["Q1"]["headline"]
    assert rules.TEXT_AMOUNT in D.answers(numbers(r=0.21, full={"R": 0.25}))["Q1"]["headline"]


def test_random_better_than_goals():
    assert "random clearly better" in D.answers(numbers(d2=0.20))["Q2"]["headline"]


@pytest.mark.parametrize("arm,no_answer", [("B", ("Q1",)), ("R", ("Q1", "Q2")), ("D2", ("Q2",)), ("P", ())])
def test_invalid_run_takes_its_questions(arm, no_answer):
    a = D.answers(numbers(invalid={(arm, 12): ["gate: short run"]}))
    for q in ("Q1", "Q2"):
        assert (rules.NO_ANSWER in a[q]["headline"]) == (q in no_answer)


def test_an_arm_with_one_valid_run_has_no_jump_rate():
    m = numbers(invalid={("P", s): ["gate: x"] for s in D.SEEDS[1:]})
    m["guards"]["P"]["jumps"] = None
    a = D.answers(m)
    assert "P" not in a["arms"] and a["Q1"]["conclusion"] == a["Q2"]["conclusion"] == rules.PASS
    assert "not_computed" in a["secondary"]["R - P"]


def test_memory_failure_is_named():
    a = D.answers(numbers(invalid={("R", 12): ["memory: ada: wm_turnover is False"]}))
    assert "memory did not work as intended" in a["Q1"]["headline"]


def test_trim(tmp_path):
    d = tmp_path / "x"
    d.mkdir()
    (d / "transcript.jsonl").write_text(json.dumps({"round": 1, "text": "w " * 400}) + "\n")
    out = D.trim(d, tmp_path / "t")
    assert len(json.loads((out / "transcript.jsonl").read_text())["text"].split()) == D.TRIM_WORDS == 250


def command(tmp_path, seeds, jumps, decision=None):
    root = tmp_path / "runs"
    for a in guard.ARMS:
        for s in seeds:
            make_run(root, a, s)
    g = tmp_path / "guard.json"
    g.write_text(json.dumps({"arms": {"R": {"jumps": jumps}}, "decision": decision or guard.decide(jumps)}))
    out = tmp_path / "decision.json"
    return ["--results", str(root), "--guard", str(g), "--cache-dir", str(tmp_path / "c"), "--out", str(out),
            "--fake-embed"], out


def test_command_on_24_runs_once_only(tmp_path):
    args, out = command(tmp_path, D.SEEDS, 0.05)
    assert D.main(args) == 0
    res = json.loads(out.read_text())
    assert len(res["runs"]) == 24 and not res["stopped_after_batch_1"]
    assert all(r["invalid"] is None and r["equal"] and r["full"] for r in res["runs"].values())
    assert res["Q1"]["headline"].startswith("Q1: ") and res["Q2"]["headline"].startswith("Q2: ")
    before = out.read_text()
    assert D.main(args) == 2 and out.read_text() == before


def test_command_after_a_stop(tmp_path):
    args, out = command(tmp_path, guard.BATCH1, 0.20)
    assert D.main(args) == 0
    res = json.loads(out.read_text())
    assert res["stopped_after_batch_1"] and res["answers"] == rules.stopped() and "Q1" not in res


def test_an_invalid_run_that_ended_batch_2(tmp_path):
    import shutil
    args, out = command(tmp_path, D.SEEDS, 0.05)
    root = tmp_path / "runs"
    shutil.rmtree(root / "D2_s15")
    make_run(root, "D2", 15, turnover=False)
    shutil.rmtree(root / "D2_s16")                      # never started
    assert D.main(args) == 0
    res = json.loads(out.read_text())
    assert rules.NO_ANSWER in res["Q2"]["headline"] and "memory" in res["Q2"]["headline"]
    assert "conclusion" in res["Q1"]                    # R and B have all six
    assert res["runs"]["D2 seed 16"]["invalid"] and res["runs"]["D2 seed 16"]["equal"] is None


def test_an_invalid_p_run_does_not_excuse_missing_runs(tmp_path, monkeypatch):
    import shutil
    monkeypatch.setattr(D, "measure", lambda *a: pytest.fail("computed"))
    args, out = command(tmp_path, D.SEEDS, 0.05)
    (tmp_path / "runs" / "P_s15" / "gate.json").unlink()
    shutil.rmtree(tmp_path / "runs" / "D2_s16")
    assert D.main(args) == 2 and not out.exists()


@pytest.mark.parametrize("seeds,jumps,decision", [
    (guard.BATCH1, 0.05, None),                 # batch 2 missing
    (D.SEEDS, 0.20, None),                      # stopped, but batch 2 was run
    (guard.BATCH1, 0.20, "run batch 2"),        # the decision was edited
])
def test_command_refuses(tmp_path, monkeypatch, seeds, jumps, decision):
    monkeypatch.setattr(D, "measure", lambda *a: pytest.fail("computed"))
    args, out = command(tmp_path, seeds, jumps, decision)
    assert D.main(args) == 2 and not out.exists()


def test_no_valid_b_run_gives_no_answer_and_no_error():
    m = numbers(invalid={("B", s): ["gate: x"] for s in D.SEEDS})
    del m["guards"]["B"]
    m["decline"] = {}
    a = D.answers(m)
    assert all(rules.NO_ANSWER in a[q]["headline"] for q in ("Q1", "Q2"))
    assert a["B_decline"]["declines"] is False and "not_computed" in a["secondary"]["B - P"]
    assert "equal" in a["secondary"]["R - P"]


def test_command_when_every_b_run_is_invalid(tmp_path):
    args, out = command(tmp_path, D.SEEDS, 0.05)
    for s in D.SEEDS:
        (tmp_path / "runs" / f"B_s{s}" / "gate.json").unlink()
    assert D.main(args) == 0
    res = json.loads(out.read_text())
    assert all(rules.NO_ANSWER in res[q]["headline"] for q in ("Q1", "Q2"))
