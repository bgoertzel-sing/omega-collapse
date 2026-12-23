"""F1 reader, freeze and refusals, on invented data (docs/SENSOR_CHECK_PLAN.md, section 6)."""
import copy
import types

import pytest

from tests.test_sensor_check_dialogue import dialogue
from tools.sensor_check import judge as j
from tools.sensor_check import read_memory as rm
from tools.sensor_check import run as r
from tools.sensor_check.rows import rows_for

MIXES = sorted(r.MIXES)


def runs(tag, n, wmtm="m3"):
    out = []
    for k in range(n):
        ag, size = MIXES[k % 6]
        out.append({"run": f"{tag}{k}", "wmtm": wmtm, "agents": ag, "median_words": 60 if size == "short" else 300,
                    "transcript_sha256": f"{tag}-{k}", "reads": dialogue(f"{tag}{k}", rounds=20, agents="ABCDE"[:ag])})
    return out


@pytest.fixture(scope="module")
def frozen():
    return {"code": r.code_sha(), "wmtm": "m3", "practice": ["p-0"],
            "chosen": {"novelty": {"candidate": "N-a", "half": 1}, "relatedness": None, "uptake": None, "closure": None}}


@pytest.fixture(scope="module")
def judging():
    return runs("t", j.RUNS)


def test_judge_runs_on_the_frozen_choice(judging, frozen):
    res = r.judge(judging, frozen)
    assert res["verdict"] in ("partly", "no") and res["needs"]["closure"]["pass"] is False
    rep = res["reported_only"]["novelty"]
    have = sum(any(x["kind"] == "FarRecall" for x in rows_for(d["run"], d["reads"], "novelty", "N-a", 1)) for d in judging)
    assert have == 17                    # one short invented run happens to draw no FarRecall
    assert set(rep["left_out_moves"]) == {"FarRecall"} and rep["left_out_moves"]["FarRecall"]["runs"] == have
    assert len(rep["per_mix"]) == 6
    assert r.judge(judging, {**frozen, "chosen": dict.fromkeys(j.NEEDS)})["verdict"] == "no"


@pytest.mark.parametrize("change", ["code", "memory", "practice run", "one run short", "mix", "same run twice"])
def test_judge_refuses(judging, frozen, change):
    D, fr = [dict(d) for d in judging], copy.deepcopy(frozen)
    if change == "code":
        fr["code"]["sensors.py"] = "0"
    elif change == "memory":
        fr["wmtm"] = "other"
    elif change == "practice run":
        fr["practice"] = ["t-3"]
    elif change == "one run short":
        D.pop()
    elif change == "mix":
        D[0]["median_words"] = 150
    else:
        D[6]["transcript_sha256"] = D[0]["transcript_sha256"]
    with pytest.raises(SystemExit):
        r.judge(D, fr)


def test_no_overwriting_a_result(tmp_path):
    out = tmp_path / "result.json"
    out.write_text("{}")
    with pytest.raises(SystemExit):
        r.main(["judge", "freeze.json", str(out)])


def test_reads_are_taken_before_the_move_and_without_the_current_round():
    """A stand-in memory that holds past rounds only, like the provider with hide_current_round."""
    recs = [{"round": n, "speaker": a, "text": f"word{n}{a} said here", "move": {"kind": "Predict", "task": "t",
             "hide_current_round": True}} for n in (1, 2, 3) for a in "AB"]

    class Mem:
        def __init__(self):
            self.log, self.mem = [], {}
            for a in "AB":
                store = types.SimpleNamespace(get_active_set=lambda: [
                    types.SimpleNamespace(id=str(k), content=f"[round {u['round']}] {u['speaker']}: {u['text']}",
                                          attention=types.SimpleNamespace(sti=1.0))
                    for k, u in enumerate(self.log) if u["round"] < self.hide])
                self.mem[a] = types.SimpleNamespace(orchestrator=types.SimpleNamespace(store=store),
                                                    context_for=lambda p: "")

        def context_for(self, a, q, hide_round=None):
            self.hide = hide_round
            return self.mem[a].context_for(q)

        def observe(self, a, u):
            if a == "A":
                self.log.append(u)

    reads = rm.read_run(recs, Mem(), lambda t: set(t.split()), lambda t: False,
                        {(n, a): ["Predict"] for n in (1, 2, 3) for a in "AB"})
    assert [(x["agent"], x["round"], x["kind"]) for x in reads] == [(a, n, "Predict") for n in (1, 2, 3) for a in "AB"]
    assert [len(x["items"]) for x in reads] == [0, 0, 2, 2, 4, 4]
    assert [i["turn"] for i in reads[-1]["items"]] == [0, 1, 2, 3]
    with pytest.raises(SystemExit):
        rm.read_run(recs, Mem(), lambda t: set(t.split()), lambda t: False, {})


def test_allowed_kinds_come_from_the_move_records():
    log = [{"event": "observe", "round": 1, "speaker": "A"},
           {"event": "move", "round": 1, "agent": "A", "admissible": ["predict", "revive_stale"]},
           {"event": "move", "round": 1, "agent": "B", "failed": True}]
    assert rm.allowed_kinds(log) == {(1, "A"): ["Predict", "ReviveStale"], (1, "B"): []}


TEXTS = ['You said "the tide turns" and I agree', 'The path C:\\\\new\\dir is "odd" to me', "It's plain text here", 'A \\" raw pair']


@pytest.mark.parametrize("escaped", [True, False])
def test_quotes_and_backslashes_are_read(escaped):
    """WMTM stores double quotes and backslashes escaped; such items must reach the sensors with their own words."""
    from tools.memgen.replay import esc
    recs = [{"round": 1, "speaker": "ABCD"[k], "text": t} for k, t in enumerate(TEXTS)]
    held = [(str(k), (esc if escaped else str)(f"[round 1] {x['speaker']}: {x['text']}"), 1.0) for k, x in enumerate(recs)]
    items, n = rm.snapshot(held, rm.turns(recs), lambda t: set(t.split()), lambda t: False)
    assert [i["turn"] for i in items] == [0, 1, 2, 3] and n == {"bare": 0, "task": 0, "unmapped": 0}
    if escaped:
        assert [i["toks"] for i in items] == [sorted(set(t.split())) for t in TEXTS]


def test_unmatched_items_are_counted_and_a_gap_is_refused():
    recs = [{"round": 1, "speaker": "A", "text": 'Say "yes" now'}]
    held = [("1", '[round 1] A: Say \\"yes\\" now', 1.0), ("2", 'Say \\"yes\\" now', 1.0), ("3", "[round 9] A: unknown", 1.0),
            ("4", 'Connect \\"a\\" to b', 1.0), ("5", "Connect c to d", 1.0)]
    items, n = rm.snapshot(held, rm.turns(recs), lambda t: set(t.split()), lambda t: False, {'Connect "a" to b'})
    assert len(items) == 1 and n == {"bare": 1, "task": 1, "unmapped": 2}
    read = lambda total, bad: {"n_resident": total, "bare": 0, "task": 0, "unmapped": bad}
    assert rm.coverage([read(0, 0), read(100, 1)])["unmapped_share"] == rm.MAX_UNMAPPED
    for bad in ([read(100, 2)], [read(0, 0)]):
        with pytest.raises(SystemExit):
            rm.coverage(bad)
