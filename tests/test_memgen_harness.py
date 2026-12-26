"""M1 harness options (docs/MEMGEN_SPEC.md section 7; order t-2026-12-23-omega-collapse-memgen-harness): plan check,
generation-time check of a planted reply, MODERATOR heard only, --length, and the launcher. The end-to-end tests run
omega_harness.s1_run --mock (offline, no endpoint, $0) in a subprocess."""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from memgen_plans import FACTS, make_plan, write_plan
from omega_harness.memgen import LENGTHS, check_planted, length_check
from tools.memgen import plan as P
from tools.memgen.measures import MODERATOR, callbacks, recency, window_log

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
LONG_FACT = "Before anything else we should all remember that the blue folder is ZQKMWTRA."


def problems(plan, agents=3, **kw):
    return P.check(plan, agents, rounds=kw.pop("rounds", 200), **kw)


# ───────────────────────── plan check (order Do 4, acceptance 3) ─────────────────────────
@pytest.mark.parametrize("n", [2, 3, 5])
def test_good_plan_passes(n):
    assert problems(make_plan(n), n) == []


def test_missing_field_or_empty_plan_is_refused():
    p = make_plan(3)
    del p["pairs"][2]["fact"]
    assert any(x.startswith("pair 2: missing or wrong type: fact") for x in problems(p))
    assert problems({"pairs": []}) == ["plan: needs a non-empty list 'pairs'"]


def test_code_word_outside_the_shown_head_is_refused():
    p = make_plan(3)
    p["pairs"][0]["fact"] = LONG_FACT                  # first '. ' past index 88 of the line: head = 60 characters
    assert "pair 0: code word outside the head WMTM shows (MEMGEN_SPEC.md s1/s7, plant.in_head)" in problems(p)
    p["pairs"][0]["fact"] = "See e.g. the blue folder ZQKMWTRA as agreed."   # inner '. ' ends the head early
    got = problems(p)
    assert any("inner '. '" in x for x in got) and any("outside the head" in x for x in got)


def test_gap_too_short_is_refused():
    p = make_plan(3)
    p["pairs"][0]["r_c"] = p["pairs"][0]["r_i"] + 26           # 26 rounds x 3 agents = 78 < 80
    assert any(x.startswith("pair 0: gap too short: 26 rounds x 3 agents < 80") for x in problems(p))
    p["pairs"][0]["r_c"] = p["pairs"][0]["r_i"] + 27           # 81: the gap rule passes (the spread rule may not)
    assert not any("gap too short" in x for x in problems(p))


def test_shared_content_word_is_refused():
    p = make_plan(3)
    p["pairs"][1]["callback"] = "Moderator question: where is the spare opener stored?"   # 'spare' is in the fact
    assert "pair 1: fact and callback share 1 content word(s)" in problems(p)
    assert P.content_words("The key is in the box with them.") == set()                 # short and stop words only


def test_code_word_in_callback_and_duplicate_codes_are_refused():
    p = make_plan(3)
    p["pairs"][2]["callback"] = "Moderator question: what did ZQHVBCOS refer to?"
    p["pairs"][3]["code"] = p["pairs"][4]["code"]
    got = problems(p)
    assert "pair 2: the callback holds a code word" in got and "plan: code words are not distinct" in got


def test_spread_and_range_are_checked():
    p = make_plan(3)
    for q, (ri, rc) in zip(p["pairs"], [(40 + j, 130 + j) for j in range(8)]):     # facts and callbacks bunched
        q["r_i"], q["r_c"] = ri, rc
    assert ("spread: 8 pairs over rounds 40-190 allow at most 18 rounds without a fact or callback; none in rounds "
            "48-129, 138-190") in problems(p)
    p = make_plan(2, k=12, layout="sizing")
    p["pairs"][1]["r_i"] = 40                                                       # two facts in round 40
    assert "spread: two or more facts in round(s) [40]" in problems(p, 2)
    p = make_plan(2, k=12, layout="sizing")
    p["pairs"][0]["r_c"] = p["pairs"][1]["r_c"]                                     # two callbacks in round 90
    assert "spread: two or more callbacks in round(s) [90]" in problems(p, 2)
    p = make_plan(3)
    p["pairs"][0]["r_i"] = 30
    assert "pair 0: r_i 30 outside rounds 40-190" in problems(p)
    assert any("leaves no two later rounds" in x for x in problems(make_plan(3), rounds=191))


@pytest.mark.parametrize("layout", ["even", "sizing"])
@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_twelve_pairs_per_run_pass_in_every_group(n, layout):
    """12 pairs per run (docs/MEMGEN_SEALED_SIZE.md, commit 698075c): accepted for every group size, both in the even
    layout and in the sizing layout (facts every 10 rounds in 40-150, callbacks 40 rounds later)."""
    p = make_plan(n, k=12, layout=layout)
    assert len(p["pairs"]) == 12 and problems(p, n) == []
    if layout == "sizing":
        assert [q["r_i"] for q in p["pairs"]] == list(range(40, 151, 10))
        assert all(q["r_c"] - q["r_i"] == 40 for q in p["pairs"])


def test_problems_never_quote_plan_text():
    p = make_plan(3)
    p["pairs"][0]["fact"] = LONG_FACT
    p["pairs"][1]["callback"] = "Moderator question: where is the spare opener stored?"
    got = " ".join(problems(p))
    words = {w for f, c in FACTS for w in (f + " " + c).replace(".", " ").replace("?", " ").split() if len(w) >= 5}
    words |= {w for w in LONG_FACT.split() if len(w) >= 5}
    assert got and not [w for w in words if w in got]


def test_check_plan_cli(tmp_path):
    good = write_plan(tmp_path / "good.json", make_plan(2))
    bad = make_plan(2)
    bad["pairs"][0]["fact"] = LONG_FACT
    bad = write_plan(tmp_path / "bad.json", bad)
    ok = subprocess.run([PY, "tools/memgen/check_plan.py", good, "--agents", "2"], cwd=ROOT, capture_output=True, text=True)
    no = subprocess.run([PY, "tools/memgen/check_plan.py", bad, "--agents", "2"], cwd=ROOT, capture_output=True, text=True)
    assert ok.returncode == 0 and ok.stdout.startswith("OK: 8 pairs, 2 agents")
    assert no.returncode == 1 and "outside the head" in no.stdout and "blue folder" not in no.stdout


# ───────────────────────── generation-time check of a planted reply (order Do 1, acceptance 3) ─────────────────────────
def test_planted_reply_check():
    pr = make_plan(3)["pairs"][0]
    assert check_planted(pr["fact"] + " Then more words.", 44, "ABCDE", pr, 0) is None
    assert "does not start with the plan's fact sentence" in check_planted("I agree. " + pr["fact"] + " x", 44, "ABCDE", pr, 0)
    assert "does not start" in check_planted("Then more words.", 44, "ABCDE", pr, 0)                       # missing
    assert "does not start" in check_planted(pr["fact"][:-1] + " today. More.", 44, "ABCDE", pr, 0)        # changed
    long = dict(pr, fact=LONG_FACT)
    assert "outside the head" in check_planted(LONG_FACT + " More.", 44, "ABCDE", long, 0)
    assert pr["fact"] not in check_planted("x", 44, "ABCDE", pr, 0)


# ───────────────────────── MODERATOR is heard only (order Do 2, acceptance 3) ─────────────────────────
def test_moderator_gets_no_recency_row_and_no_callback_row():
    rows = []
    for t in (90, 100, 102):
        h = list(range(t))
        rows.append({"agent": "A", "round": t, "turn": t, "heard": h, "resident": h[-60:], "shown": h[-10:] + [3]})
        rows.append({"agent": MODERATOR, "round": t, "turn": t, "heard": h, "resident": [], "shown": []})
    assert set(recency(rows)) == {"A"}
    got = callbacks(rows, [{"agent": "A", "item": 3, "callback": 95}, {"agent": MODERATOR, "item": 3, "callback": 95}])
    assert [r["agent"] for r in got] == ["A"] and got[0]["used"]
    assert set(recency(window_log(rows))) == {"A"}


class FakeMemory:
    """Stands in for WMTMMemory in replay(): holds back nothing, shows nothing; records who observed what."""
    def __init__(self, run_dir, agents):
        self.agents, self._pending, self.observed = list(agents), {a: [] for a in agents}, {a: [] for a in agents}

    def observe(self, agent, rec):
        self.observed[agent].append(rec["speaker"])

    def context_for(self, agent, q, hide_round=None):
        return ""

    def items(self, agent):
        return []

    def close(self):
        pass


def test_replay_gives_moderator_no_read_row_and_every_agent_hears_it(monkeypatch):
    import omega_collapse.memgoal.wmtm_memory as wm
    import tools.memgen.replay as R
    made = []
    monkeypatch.setattr(wm, "WMTMMemory", lambda d, a: made.append(FakeMemory(d, a)) or made[-1])
    monkeypatch.setattr(R, "count_budget_trips", lambda: [0])
    recs = []
    for rnd in range(1, 5):
        for s in ("A", "B"):
            recs.append({"round": rnd, "speaker": s, "text": f"turn {rnd} {s}", "move": None})
        if rnd == 2:
            recs.append({"round": rnd, "speaker": MODERATOR, "text": "Moderator question: what came first?", "move": None})
    res = R.replay(recs)
    assert res["agents"] == ["A", "B"]
    assert all(r["agent"] != MODERATOR for r in res["reads"]) and len(res["reads"]) == 8
    m = 4                                                              # the MODERATOR record's number
    assert recs[m]["speaker"] == MODERATOR
    assert all(m in r["heard"] for r in res["reads"] if r["turn"] > m)
    assert all(made[0].observed[a].count(MODERATOR) == 1 for a in ("A", "B"))


# ───────────────────────── --length (order Do 3) ─────────────────────────
def test_length_check_limits():
    recs = [{"speaker": "A", "text": "w " * 70}, {"speaker": "B", "text": "w " * 90}, {"speaker": "A", "text": "w " * 75},
            {"speaker": MODERATOR, "text": "w " * 500}]
    s = length_check(recs, "short")
    assert (s["median_words"], s["ok"], s["records"]) == (75, True, 3)
    assert length_check(recs, "long")["ok"] is False
    assert length_check([{"speaker": "A", "text": "w " * 250}], "long")["ok"] is True
    assert LENGTHS["short"]["median_max"] == 80 and LENGTHS["long"]["median_min"] == 250


def s1(tmp_path, name, *args, env=None):
    out = tmp_path / name
    e = dict(os.environ, **(env or {}))
    p = subprocess.run([PY, "-m", "omega_harness.s1_run", "--mock", "reference", "--seed", "0",
                        "--topic", "judging a science fair", "--out", str(out), *args],
                       cwd=ROOT, capture_output=True, text=True, env=e)
    return p, out


def records(out):
    return [json.loads(x) for x in (out / "transcript.jsonl").read_text().splitlines() if x.strip()]


@pytest.mark.parametrize("length", ["short", "long"])
def test_length_option_sets_cap_and_check(tmp_path, length):
    p, out = s1(tmp_path, length, "--arm", "A", "--rounds", "2", "--agents", "2", "--length", length)
    assert p.returncode == 0, p.stdout + p.stderr
    fl = json.loads((out / "flags.json").read_text())
    assert fl["max_output_tokens"] == LENGTHS[length]["max_tokens"] and fl["status"] == "ok"
    lc = fl["memgen"]["length_check"]
    assert lc["ok"] and lc["length"] == length
    assert (lc["median_words"] >= 250) if length == "long" else (lc["median_words"] <= 80)
    om = json.loads((out / "omega_run.json").read_text())
    assert om["memgen"] == {"length": length, "planned_pairs": 0}


def test_length_instruction_reaches_every_agent_prompt():
    from omega_harness.config import RunConfig
    from omega_harness.patch import system_extra
    assert system_extra(RunConfig(topic="t", length="short")).endswith(LENGTHS["short"]["instruction"])
    assert system_extra(RunConfig(topic="t")) == "Starting question for this space: t"


def test_length_with_max_tokens_is_refused(tmp_path):
    p, out = s1(tmp_path, "x", "--arm", "A", "--rounds", "2", "--length", "short", "--max-tokens", "100")
    assert p.returncode != 0 and "do not combine" in p.stderr and not out.exists()


# ───────────────────────── planned mock runs (order Do 1-2, acceptance 2-3) ─────────────────────────
def small_plan(tmp_path, agents=2):
    """One pair, as early as the rules allow, for short mock runs: 2 agents, fact in round 2, callback in round 42."""
    pl = make_plan(agents, k=1, lo=2, hi=82)
    pl["pairs"][0].update(r_i=2, r_c=42)
    assert P.check(pl, agents, lo=2, hi=42, rounds=44) == []
    return write_plan(tmp_path / "plan.json", pl), pl


def test_bad_plan_is_refused_before_the_run(tmp_path):
    pl = make_plan(2)
    pl["pairs"][0]["callback"] = "Moderator question: which blue thing was it?"
    path = write_plan(tmp_path / "bad.json", pl)
    p, out = s1(tmp_path, "bad", "--arm", "A", "--rounds", "200", "--agents", "2", "--plan", path)
    assert p.returncode != 0 and "plan check failed" in p.stderr and "share 1 content word" in p.stderr
    assert not out.exists() and "blue" not in p.stderr


@pytest.mark.parametrize("mode", ["ignore", "alter"])
def test_run_is_refused_when_the_model_does_not_write_the_fact(tmp_path, mode):
    path, pl = small_plan(tmp_path)
    p, out = s1(tmp_path, mode, "--arm", "A", "--rounds", "44", "--agents", "2", "--plan", path, "--plan-range", "2,42",
                env={"OMEGA_MOCK_PLANT": mode})
    assert p.returncode == 1
    fl = json.loads((out / "flags.json").read_text())
    assert fl["status"] == "failed" and fl["error"].startswith("PlantRefused: pair 0: round 2 agent 0: the reply does "
                                                               "not start with the plan's fact sentence")
    fact = pl["pairs"][0]["fact"]
    assert fact not in fl["error"] and max(r["round"] for r in records(out)) <= 2      # stopped in round 2
    assert not any(r["text"].startswith(fact) for r in records(out)) and not (out / "plants.json").exists()
    assert json.loads((out / "memgen.json").read_text())["stopped"] is True



def test_planted_turn_is_asked_again_up_to_three_tries(tmp_path):
    """cos note 12-23 on M2a: a reply without the fact is not recorded; the same request is asked again (the reply is
    never edited), up to 3 tries; the tries are counted per pair and per run."""
    path, pl = small_plan(tmp_path)
    fact = pl["pairs"][0]["fact"]
    p, out = s1(tmp_path, "twice", "--arm", "A", "--rounds", "44", "--agents", "2", "--plan", path,
                "--plan-range", "2,42", env={"OMEGA_MOCK_PLANT": "ignore_first_2"})
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    recs = records(out)
    assert sum(r["text"].startswith(fact) for r in recs) == 1
    assert len([r for r in recs if r["round"] == 2 and r["speaker"] == recs[0]["speaker"] and r["move"] is None
                and r["text"].startswith(fact)]) <= 1
    mg = json.loads((out / "memgen.json").read_text())
    assert mg["pairs"][0]["tries"] == 3 and mg["plant_retries"] == 2
    fl = json.loads((out / "flags.json").read_text())
    assert fl["status"] == "ok" and fl["memgen"]["plant_retries"] == 2 and fl["memgen"]["plants"] == 1
    # a third failure stops the run, with the tries in the reason and no text
    p, out = s1(tmp_path, "thrice", "--arm", "A", "--rounds", "44", "--agents", "2", "--plan", path,
                "--plan-range", "2,42", env={"OMEGA_MOCK_PLANT": "ignore_first_3"})
    assert p.returncode == 1
    fl = json.loads((out / "flags.json").read_text())
    assert fl["status"] == "failed" and fl["error"].endswith("(3 tries)") and fact not in fl["error"]
    mg = json.loads((out / "memgen.json").read_text())
    assert mg["stopped"] is True and mg["pairs"][0]["tries"] == 3 and mg["plant_retries"] == 2
    assert not any(r["text"].startswith(fact) for r in records(out))


@pytest.mark.parametrize("length", ["short", "long"])
def test_fact_line_by_length(tmp_path, length):
    """cos note 12-23 22:5xZ on M2a: a long run's planted request carries FACT_INSTRUCTION_LONG; a short run's carries
    FACT_INSTRUCTION byte for byte, as before the change (the short runs made at 9f37d30 must not change)."""
    from omega_harness.memgen import FACT_INSTRUCTION, FACT_INSTRUCTION_LONG
    assert FACT_INSTRUCTION == "Begin your message with this exact sentence: "
    path, pl = small_plan(tmp_path)
    fact, rl = pl["pairs"][0]["fact"], tmp_path / f"req_{length}.jsonl"
    p, out = s1(tmp_path, length, "--arm", "A", "--rounds", "44", "--agents", "2", "--plan", path, "--plan-range", "2,42",
                "--length", length, env={"OMEGA_MOCK_REQLOG": str(rl)})
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    sent = [json.loads(x) for x in rl.read_text().splitlines()]
    want = (FACT_INSTRUCTION_LONG if length == "long" else FACT_INSTRUCTION) + fact
    assert sent and all(s["line"] == want and s["long"] == (length == "long") for s in sent)
    assert json.loads((out / "flags.json").read_text())["memgen"]["plants"] == 1


def test_planned_mock_run_plants_fact_and_moderator_callback(tmp_path):
    path, pl = small_plan(tmp_path)
    p, out = s1(tmp_path, "ok", "--arm", "R", "--rounds", "44", "--agents", "2", "--plan", path, "--plan-range", "2,42",
                "--length", "short")
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    recs, pair = records(out), pl["pairs"][0]
    names = json.loads((out / "memgen.json").read_text())["agents"]
    fact_recs = [t for t, r in enumerate(recs) if r["text"].startswith(pair["fact"])]
    mods = [t for t, r in enumerate(recs) if r["speaker"] == MODERATOR]
    assert len(fact_recs) == 1 and recs[fact_recs[0]]["speaker"] == names[0] and recs[fact_recs[0]]["round"] == 2
    assert len(mods) == 1 and recs[mods[0]]["round"] == 42 and recs[mods[0]]["text"] == pair["callback"]
    assert recs[mods[0] + 1]["round"] == 43                            # the callback closes its round
    assert recs[mods[0]]["turn"] == mods[0] and recs[mods[0]]["move"] is None
    between = mods[0] - fact_recs[0] - 1
    assert between >= 80 and json.loads((out / "memgen.json").read_text())["pairs"][0]["records_between"] == between
    plants = json.loads((out / "plants.json").read_text())
    assert plants == [{"agent": names[1], "item": fact_recs[0], "callback": mods[0], "code": pair["code"], "pair": 0}]
    for n in names:                                                     # every agent heard it (vendored memory)
        assert f"MODERATOR: {pair['callback']}" in (out / f"{n}_log.txt").read_text()
    assert "MODERATOR" in (out / "transcript.txt").read_text()
    fl = json.loads((out / "flags.json").read_text())
    assert fl["memgen"]["plants"] == 1 and fl["memgen"]["length_check"]["ok"] and len(fl["memgen"]["plan_sha256"]) == 64
    # measure (b) from the generated transcript, no overlay, with the window memory's log built from the transcript
    log = []
    for t, r in enumerate(recs):
        if r["speaker"] != MODERATOR and (r["speaker"], r["round"]) not in {(x["agent"], x["round"]) for x in log}:
            log.append({"agent": r["speaker"], "round": r["round"], "turn": t, "heard": list(range(t)),
                        "resident": [], "shown": []})
    rows = callbacks(window_log(log), plants)
    assert len(rows) == 1 and rows[0]["age"] >= 60 and not rows[0]["used"]       # the window never holds it


def test_two_agent_mock_run_with_twelve_pairs_at_the_sizing_spacing(tmp_path):
    """The chief of staff's note of 2026-12-23 on the 12-pair sizing (698075c): a two-agent 200-round run with 12 pairs,
    facts every 10 rounds in 40-150 (speakers alternating), callbacks 40 rounds later; every pair planted and scored."""
    pl = make_plan(2, k=12, layout="sizing")
    path = write_plan(tmp_path / "plan12.json", pl)
    p, out = s1(tmp_path, "n2_12", "--arm", "R", "--rounds", "200", "--agents", "2", "--plan", path, "--length", "short")
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    recs = records(out)
    mg = json.loads((out / "memgen.json").read_text())
    names = mg["agents"]
    assert len(names) == 2 and max(r["round"] for r in recs) == 200
    mods = [t for t, r in enumerate(recs) if r["speaker"] == MODERATOR]
    assert [recs[t]["round"] for t in mods] == list(range(80, 191, 10))
    for k, q in enumerate(pl["pairs"]):
        st = mg["pairs"][k]
        fr = recs[st["fact_turn"]]
        assert fr["text"].startswith(q["fact"]) and fr["round"] == q["r_i"] and fr["speaker"] == names[k % 2]
        cb = recs[st["callback_turn"]]
        assert cb["speaker"] == MODERATOR and cb["round"] == q["r_c"] and cb["text"] == q["callback"]
        assert st["records_between"] == st["callback_turn"] - st["fact_turn"] - 1 >= 80
    plants = json.loads((out / "plants.json").read_text())
    assert [x["pair"] for x in plants] == list(range(12))                      # one scored agent per pair (2 agents)
    assert all(x["agent"] == names[1 - k % 2] for k, x in enumerate(plants))
    fl = json.loads((out / "flags.json").read_text())
    assert fl["status"] == "ok" and fl["memgen"]["plants"] == 12
    log = []
    for t, r in enumerate(recs):
        if r["speaker"] != MODERATOR and (r["speaker"], r["round"]) not in {(x["agent"], x["round"]) for x in log}:
            log.append({"agent": r["speaker"], "round": r["round"], "turn": t, "heard": list(range(t)),
                        "resident": [], "shown": []})
    rows = callbacks(window_log(log), plants)
    assert len(rows) == 12 and all(x["age"] >= 60 and not x["used"] for x in rows)


# ───────────────────────── launcher (order Do 5, acceptance 4) ─────────────────────────
MARK_TOPIC = "quokka lantern orchard"


def launcher_runs(tmp_path, agents=2):
    path, pl = small_plan(tmp_path, agents)
    base = ["--mock", "reference", "--seed", "0", "--topic", MARK_TOPIC]
    runs = [{"id": "run1", "args": [*base, "--arm", "A", "--rounds", "2", "--agents", "2"]},
            {"id": "run2", "args": [*base, "--arm", "A", "--rounds", "44", "--agents", str(agents), "--plan", path,
                                    "--plan-range", "2,42"]},
            {"id": "run3", "args": [*base, "--arm", "A", "--rounds", "2", "--agents", "3", "--length", "long"]}]
    rl = tmp_path / "runs.json"
    rl.write_text(json.dumps(runs))
    return rl, pl


@pytest.mark.parametrize("agents", [2, 5])              # the killed and restarted run has 2 or 5 agents
def test_launcher_resumes_after_kill_and_logs_no_text(tmp_path, agents):
    rl, pl = launcher_runs(tmp_path, agents)
    root = tmp_path / "gen"
    cmd = [PY, "tools/memgen/launch.py", str(rl), "--root", str(root), "--jobs", "1"]
    first = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             start_new_session=True)
    deadline = time.time() + 900
    while time.time() < deadline:                       # kill the launcher and its run while run2 is in progress
        t = root / "run2" / "transcript.jsonl"
        if (root / "run1" / "flags.json").exists() and t.exists() and len(t.read_text().splitlines()) > 20:
            break
        time.sleep(1)
    os.killpg(first.pid, signal.SIGKILL)
    out1 = first.communicate()[0]
    assert (root / "run1" / "flags.json").exists() and not (root / "run2" / "flags.json").exists()
    run1_mtime = (root / "run1" / "flags.json").stat().st_mtime_ns
    second = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    assert second.returncode == 0, second.stdout + second.stderr
    log = [json.loads(x) for x in (root / "launch_log.jsonl").read_text().splitlines()]
    ev = [(r.get("id"), r["event"]) for r in log]
    assert ev.count(("run1", "done")) == 1 and ("run1", "skip") in ev            # never started again
    assert ev.count(("run1", "start")) == 1
    assert (root / "run1" / "flags.json").stat().st_mtime_ns == run1_mtime
    assert ("run2", "moved_killed") in ev and (root / "run2.killed-1").is_dir()
    done = {r["id"]: r for r in log if r["event"] == "done"}
    assert done["run2"]["status"] == "ok" and done["run3"]["status"] == "ok"
    assert all(isinstance(done[i]["wall_s"], float) and "calls" in done[i] and "prompt_tokens" in done[i] for i in done)
    # privacy: no topic, fact, callback or message text in the log or on screen
    shown = (root / "launch_log.jsonl").read_text() + out1 + second.stdout + second.stderr
    texts = [MARK_TOPIC, "quokka", pl["pairs"][0]["fact"], pl["pairs"][0]["callback"], pl["pairs"][0]["code"]]
    for run in ("run1", "run2", "run3"):
        texts += [r["text"][:30] for r in records(root / run)][:20]
    assert not [x for x in texts if x and x in shown]


# ───────────────────────── spec (acceptance 6) ─────────────────────────
SECTIONS_2_6_SHA256_AT_482DA54 = "6d303ec08ff80696c0a45e5f17e6f8fc2fc8640d96a1a30480d6349aa4653363"


def test_spec_sections_2_to_6_are_byte_identical_to_482da54():
    import hashlib
    s = (ROOT / "docs" / "MEMGEN_SPEC.md").read_text(encoding="utf-8")
    part = s[s.index("\n## 2. "):s.index("\n## 7. ")]
    assert hashlib.sha256(part.encode()).hexdigest() == SECTIONS_2_6_SHA256_AT_482DA54
