"""Health logging (order t-2026-12-17-omega-collapse-health-logging): D2/R sensor records, the v2 raw status
passthrough, the arm-B replay, the run metadata naming the thresholds file, and the review's three notes.
Offline: reference core, mock LLM, HashEmbedder, fake vectors. $0."""
import hashlib
import json
import os
import subprocess

import numpy as np
import pytest

from omega_collapse.memgoal.agenda import Agenda
from omega_collapse.memgoal.embed import HashEmbedder
from omega_collapse.memgoal.extractor import AgendaExtractor, MockLLM
from omega_harness import drive as D
from omega_harness import drive_hook as H
from tools.health import reader as R
from tools.health import replay_b as RB
from tools.health import table as T

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
THR = os.path.join(ROOT, "results", "sensor_calib", "thresholds.json")
NEEDS = D.NEEDS


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def levels_a(agent, utt, agenda):
    k = sum(map(ord, agent)) + utt["turn"]
    return {"novelty": (k * 7 % 10) / 10, "coherence": (k * 3 % 10) / 10, "uptake": (k % 4) / 4,
            "closure": (k * 5 % 9) / 9}


def levels_a_with_call(agent, utt, agenda):
    out = levels_a(agent, utt, agenda)
    out["off_topic"] = utt["turn"] % 4 == 0
    out["sat"] = [0.5, 0.0 if utt["turn"] % 4 == 0 else 0.7, 0.5, 0.5]
    return out


class Mem:
    def items(self, agent):
        return [("earlier point one", 0.9), ("earlier point two", 0.1), ("earlier point three", 0.5)]


def _utts(rounds=6):
    words = ("magnetite", "stars", "smell", "wind", "infrasound", "landmarks")
    out, t = [], 0
    for r in range(1, rounds + 1):
        for j, spk in enumerate("abc"):
            w = words[(t * 3 + j) % len(words)]
            text = f"Question: does {w} matter at night?" if t % 5 == 4 else f"I propose that birds use {w} in round {r}."
            out.append({"round": r, "turn": t, "speaker": spk, "text": text})
            t += 1
    return out


def _hook(sensors, arm="D2", thresholds=None):
    return H.DriveHook(["a", "b", "c"], AgendaExtractor(MockLLM(), Agenda(), embedder=HashEmbedder()), memory=Mem(),
                       arm=arm, seed=5, sensors=sensors, core=D.ReferenceCore(), thresholds=thresholds)


def _drive(h, rounds=6):
    moves = []
    for r in range(1, rounds + 1):
        for u in [u for u in _utts(rounds) if u["round"] == r]:
            h.after_utterance(u)
        for a in "abc":
            m = h.choose_move(a, r + 1)
            moves.append(None if m is None else m.to_dict())
    return moves


# ----------------------------------------------------------------------------------------------- Do 1: DriveHook
@pytest.mark.parametrize("arm", ["D2", "R"])
def test_drive_hook_logs_one_sensor_record_per_sensor_call(arm):
    h = _hook(levels_a_with_call, arm)
    _drive(h)
    sens = [e for e in h.log if e["event"] == "sensor"]
    assert len(sens) == 6 * 3 * 3                                   # utterances x observing agents
    thr = H.SensorThresholds()
    assert thr.sha256 == _sha(THR)
    u = {x["turn"]: x for x in _utts()}
    for e in sens:
        lv = levels_a(e["agent"], u[e["turn"]], None)
        assert e["levels"] == lv and e["round"] == u[e["turn"]]["round"]
        assert e["fired"] == {n: lv[n] >= thr.threshold[n] for n in NEEDS}
        assert e["off_topic"] is (e["turn"] % 4 == 0)
        assert e["thresholds_sha256"] == thr.sha256
    assert h.thresholds_ref()["sha256"] == thr.sha256
    assert h.thresholds_ref()["path"] == os.path.join("results", "sensor_calib", "thresholds.json")


@pytest.mark.parametrize("arm", ["D2", "R"])
def test_drive_hook_logging_changes_no_decision(arm):
    """The off_topic/sat extras are logged, never given to the drive: same moves and move records as levels only."""
    a, b = _hook(levels_a, arm), _hook(levels_a_with_call, arm)
    assert _drive(a) == _drive(b)
    strip = lambda h: [e for e in h.log if e["event"] == "move"]   # noqa: E731
    assert strip(a) == strip(b)
    assert all("off_topic" not in e for e in a.log if e["event"] == "sensor")   # not given: not logged, not defaulted


def test_drive_hook_sensor_records_read_by_the_health_reader(tmp_path):
    h = _hook(levels_a_with_call)
    _drive(h)
    d = tmp_path / "run"
    d.mkdir()
    (d / "controller_log.jsonl").write_text("".join(json.dumps(e) + "\n" for e in h.log))
    (d / "flags.json").write_text(json.dumps({"arm": "D2", "sensor_thresholds": h.thresholds_ref(),
                                              "drive_status": h.status()}))
    run = R.load_run(d)
    rd = R.sensor_readings(run)
    assert len(rd) == 54 and all(set(x.levels) == set(NEEDS) and set(x.fired) == set(NEEDS) for x in rd)
    assert R.thresholds_ref(run)["sha256"] == _sha(THR)
    assert sum(x.off_topic for x in rd) == sum(1 for u in _utts() if u["turn"] % 4 == 0) * 3


def test_sensor_failure_is_logged_not_recorded():
    def bad(agent, utt, agenda):
        return {**levels_a(agent, utt, agenda), "mood": 0.3}       # unknown need: the drive refuses it
    h = _hook(bad)
    _drive(h, rounds=2)
    assert not [e for e in h.log if e["event"] == "sensor"]
    assert len([e for e in h.log if e["event"] == "sensor_failed"]) == 2 * 3 * 3


def test_thresholds_file_is_read_as_committed_and_a_changed_file_is_named_by_its_own_sha(tmp_path):
    cfg = json.load(open(THR))
    cfg["threshold"]["novelty"] = 0.0
    p = tmp_path / "t.json"
    p.write_text(json.dumps(cfg))
    t = H.SensorThresholds(str(p))
    assert t.sha256 == _sha(p) != _sha(THR)
    assert t.fired({"novelty": 0.0})["novelty"] is True
    del cfg["threshold"]["closure"]
    p.write_text(json.dumps(cfg))
    with pytest.raises(ValueError):
        H.SensorThresholds(str(p))


def test_off_topic_call_rule():
    assert H.off_topic_call({"sat": np.array([1, 0.0, 1, 1])}) is True
    assert H.off_topic_call({"sat": np.array([0, 0.01, 0, 0])}) is False
    assert H.off_topic_call({"sat": [1, 1, 1, 1], "off_topic": True}) is True    # the sensors' own call wins
    assert H.off_topic_call({"levels": [0.5] * 4}) is None


# ----------------------------------------------------------------------------------------------- Do 1: DriveD2
def test_d2_controller_mock_run_logs_sensor_records_and_names_thresholds(tmp_path):
    from omega_collapse.memgoal import drive_controller as C
    out = tmp_path / "d2"
    r = C.mock_run(rounds=4, out=str(out), seed=7, core_config={"core": "reference"})
    log = r["hook"].log
    obs = [e for e in log if e["event"] == "observe"]
    sens = [e for e in log if e["event"] == "sensor"]
    assert len(sens) == len(obs) == 12
    for o, s in zip(obs, sens):
        assert (s["round"], s["turn"], s["agent"]) == (o["round"], o["turn"], o["speaker"])
        assert [s["levels"][n] for n in NEEDS] == o["level_before"]
        assert s["level_after"] == o["level_after"]
        assert isinstance(s["off_topic"], bool) and len(s["sat"]) == 4
    flags = json.loads((out / "flags.json").read_text())
    assert flags["sensor_thresholds"]["sha256"] == _sha(THR)
    run = R.load_run(out)
    assert R.arm(run) == "D2" and len(R.sensor_readings(run)) == 12
    assert R.thresholds_ref(run)["sha256"] == _sha(THR)
    assert R.sample_counts(run) is not None                         # flags.json d2_status


def test_d2_controller_logging_changes_no_decision(tmp_path, monkeypatch):
    """Same seed, sensor logging on and stubbed out: identical decisions and transcript."""
    from omega_collapse.memgoal import drive_controller as C
    a = C.mock_run(rounds=5, out=str(tmp_path / "a" / "run"), seed=7, core_config={"core": "reference"})
    monkeypatch.setattr(C.DH, "sensor_record", lambda *a, **k: {"event": "noop"})
    b = C.mock_run(rounds=5, out=str(tmp_path / "b" / "run"), seed=7, core_config={"core": "reference"})
    assert C.decision_digest(a["hook"].log) == C.decision_digest(b["hook"].log)
    ta, tb = ((tmp_path / x / "run" / "transcript.jsonl").read_bytes() for x in "ab")
    assert ta == tb


# ----------------------------------------------------------------------------------------------- Do 2: raw status
class RawCore(D.ReferenceCore):
    name = "fake_v2"

    def status(self, stream, as_of):
        st = super().status(stream, as_of)
        return {**st, "raw": {"snapshot": {"samples": [{"action": "predict", "need": "novelty", "expected": -0.1,
                                                         "change": -0.2, "attempt": f"{stream}-a1"}]}}}


def test_drive_status_keeps_the_core_s_raw_status():
    d = D.Drive("a", RawCore())
    st = d.status()
    assert st["raw"]["snapshot"]["samples"][0]["expected"] == -0.1
    assert "raw" not in D.Drive("b", D.ReferenceCore()).status()     # no raw from the core: none invented


def test_raw_status_reaches_row5_through_the_reader(tmp_path):
    h = H.DriveHook(["a", "b", "c"], AgendaExtractor(MockLLM(), Agenda(), embedder=HashEmbedder()), memory=Mem(),
                    seed=5, sensors=levels_a, core=RawCore())
    _drive(h, rounds=2)
    d = tmp_path / "run"
    d.mkdir()
    (d / "flags.json").write_text(json.dumps({"arm": "D2", "drive_status": h.status()}))
    pairs = R.prediction_pairs(R.load_run(d))
    assert len(pairs) == 3 and pairs[0]["predicted"] == 0.1 and pairs[0]["realised"] == 0.2


# ----------------------------------------------------------------------------------------------- Do 3: B replay
def _unit(seed, dim=16):
    v = np.random.default_rng(seed).normal(size=dim).astype(np.float32)
    return v / np.linalg.norm(v)


class FakeEmb:
    name, revision = "fake", None

    def embed(self, texts):
        return np.stack([_unit(int(hashlib.sha256(t.encode()).hexdigest()[:8], 16)) for t in texts])


def _b_folder(tmp_path, n_rounds=12):
    d = tmp_path / "B_x"
    d.mkdir()
    (d / "omega_run.json").write_text(json.dumps({"arm": "B", "topic": "How do birds navigate?", "total_rounds": n_rounds}))
    rows, t = [], 0
    for r in range(1, n_rounds + 1):
        for spk in ("X", "Y", "Z"):
            text = (f"Birds may use cue number {t % 7} over the sea. However that fails at night for flock {t}. "
                    f"Could cue {t % 5} explain homing in winter?")
            rows.append({"round": r, "turn": t, "speaker": spk, "text": text})
            t += 1
    (d / "transcript.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
    return d


def test_replay_b_writes_reader_format_and_matches_the_calibration_replay(tmp_path, monkeypatch):
    from tools.sensor_replay import replay as CAL
    d = _b_folder(tmp_path)
    meta = RB.replay_folder(str(d), str(tmp_path / "out"), THR, cache_dir=str(tmp_path / "cache"), embedder=FakeEmb())
    out = tmp_path / "out" / "B_x"
    run = R.load_run(out)
    rd = R.sensor_readings(run)
    assert len(rd) == meta["n_records"] == 36
    assert R.thresholds_ref(run)["sha256"] == _sha(THR) == meta["thresholds"]["sha256"]
    assert meta["transcript_sha256"] == _sha(d / "transcript.jsonl")
    # known answer: the calibration's own replay loop on the same vectors gives the same levels, turn by turn
    b = RB.load_b_run(str(d))
    vec = RB.VectorSource(None, str(tmp_path / "cache" / "B_x.npz"))
    monkeypatch.setattr(CAL.u, "load_run", lambda run: {"run": run, "topic": b["topic"], "turns": b["turns"]})
    monkeypatch.setattr(CAL, "load_vecs", lambda cache, run: vec.v)
    ref = CAL.replay_run("unused", "B_x", CAL.params_from(THR))
    assert [[x.levels[n] for n in NEEDS] for x in rd] == ref["level"]
    assert [x.agent for x in rd] == ref["speaker"] and [x.round for x in rd] == ref["round"]
    # the cache is complete: a second replay embeds nothing
    m2 = RB.replay_folder(str(d), str(tmp_path / "out2"), THR, cache_dir=str(tmp_path / "cache"), embedder=FakeEmb())
    assert m2["embedder"]["embedded_now"] == 0
    assert (tmp_path / "out2" / "B_x" / "sensor_log.jsonl").read_bytes() == (out / "sensor_log.jsonl").read_bytes()


def test_replay_b_structural_check_refuses_bad_records(tmp_path):
    d = _b_folder(tmp_path, 2)
    b = RB.load_b_run(str(d))
    thr = H.SensorThresholds(THR)
    vec = RB.VectorSource(FakeEmb())
    vec.ensure(RB.unit_texts(b))
    recs = RB.replay_records(b, vec, RB.params_from(THR), thr)
    RB.check_records(b, recs, thr, vec)
    bad = [dict(r) for r in recs]
    bad[1] = {**bad[1], "fired": {n: not v for n, v in bad[1]["fired"].items()}}
    with pytest.raises(ValueError, match="fired"):
        RB.check_records(b, bad, thr)
    with pytest.raises(ValueError, match="records for"):
        RB.check_records(b, recs[:-1], thr)


# ----------------------------------------------------------------------------------------------- Do 5: review notes
def _sensor(rnd, agent, needs):
    return {"event": "sensor", "round": rnd, "turn": rnd, "agent": agent, "levels": {n: 0.5 for n in needs}}


def test_note1_row2_checks_need_presence_per_agent(tmp_path):
    recs = [_sensor(r, "A", NEEDS) for r in range(1, 5)] + [_sensor(r, "B", NEEDS[:3]) for r in range(1, 5)]
    d = tmp_path / "r"
    d.mkdir()
    (d / "sensor_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in recs))
    row = T.row_no_pegged_need(R.sensor_readings(R.load_run(d)))
    assert row["status"] == "MISSING"                      # A logs closure, B never does: not a pass
    assert "B/closure" in row["detail"] and "B/closure" in row["needs"][0]
    recs = [_sensor(r, a, NEEDS) for r in range(1, 5) for a in "AB"]
    (d / "sensor_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in recs))
    assert T.row_no_pegged_need(R.sensor_readings(R.load_run(d)))["status"] == "PASS"


def test_note2_default_json_path_is_outside_the_run_folder(tmp_path):
    d = tmp_path / "runs" / "my_run"
    d.mkdir(parents=True)
    (d / "controller_log.jsonl").write_text(json.dumps({"event": "move", "round": 1, "agent": "A", "kind": "predict",
                                                         "targets": ["P1"], "failed": False}) + "\n")
    before = sorted(os.listdir(d))
    T.main([str(d)])
    assert sorted(os.listdir(d)) == before                # nothing written inside the run folder
    assert (tmp_path / "runs" / "my_run.health_table.json").exists()
    assert T.default_json_path(str(d) + os.sep) == str(tmp_path / "runs" / "my_run.health_table.json")


@pytest.mark.parametrize("count", ["3", -1, 2.5, True, None, [1, "x"]])
def test_note3_malformed_sample_counts_raise_log_error(tmp_path, count):
    d = tmp_path / "r"
    d.mkdir()
    st = {"A": {"samples": {"predict": {"novelty": count}}}}
    if isinstance(count, list):
        st = {"A": {"samples": {"predict": count}}}
    (d / "drive_status.json").write_text(json.dumps(st))
    with pytest.raises(R.LogError):
        R.sample_counts(R.load_run(d))


def test_note3_malformed_v2_snapshot_count_raises_and_good_counts_pass(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    (d / "status_final_A.json").write_text(json.dumps({"snapshot": {"changes": [{"action": "predict",
                                                                                "need": "novelty", "count": "x"}]}}))
    with pytest.raises(R.LogError):
        R.sample_counts(R.load_run(d))
    (d / "drive_status.json").write_text(json.dumps({"A": {"samples": {"predict": {"novelty": 3, "uptake": 2.0}}}}))
    assert R.sample_counts(R.load_run(d)) == {"A": {"predict": {"novelty": 3, "uptake": 2}}}


def test_sensor_record_naming_another_thresholds_file_is_refused(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    rec = {**_sensor(1, "A", NEEDS), "thresholds_sha256": "0" * 64}
    (d / "controller_log.jsonl").write_text(json.dumps(rec) + "\n")
    (d / "flags.json").write_text(json.dumps({"sensor_thresholds": {"path": "x", "sha256": _sha(THR)}}))
    with pytest.raises(R.LogError):
        R.load_run(d)


# ----------------------------------------------------------------------------------------------- frozen files
BASE = "63e75eb"
FROZEN = ("omega_collapse/memgoal/controller.py", "omega_collapse/memgoal/scores.py", "omega_harness/s2_eval.py",
          "omega_collapse/memgoal/sensors.py", "tools/sensor_replay", "results/sensor_calib")


def test_frozen_files_unchanged_from_base():
    try:
        subprocess.run(["git", "cat-file", "-e", BASE], cwd=ROOT, check=True, capture_output=True)
    except Exception:
        pytest.skip("base commit not in this checkout")
    r = subprocess.run(["git", "diff", "--stat", BASE, "--", *FROZEN], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout == ""
    r = subprocess.run(["git", "status", "--porcelain", "--", *FROZEN], cwd=ROOT, capture_output=True, text=True)
    assert r.stdout == ""
