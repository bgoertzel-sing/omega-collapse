"""Tests for the mechanism-health table (tools/health): every row on hand-built logs at and around its threshold,
MISSING rows never passing, and the committed arm-R mock run."""
import json
import math
import os

import pytest

from tools.health import reader as R
from tools.health import table as T

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOCK_RUN = os.path.join(ROOT, "results", "arm_r_mock", "run")
NEEDS = R.NEEDS


# ----------------------------------------------------------------------------------------------- builders
def _write(folder, name, rows):
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / name, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def move(rnd, kind, targets=("P1",), agent="A"):
    return {"event": "move", "round": rnd, "agent": agent, "arm": "D2", "failed": False, "kind": kind,
            "targets": list(targets), "hold": False}


def sensor(rnd, turn=0, agent="A", levels=None, fired=None, off_topic=None):
    e = {"event": "sensor", "round": rnd, "turn": turn, "agent": agent}
    if levels is not None:
        e["levels"] = levels
    if fired is not None:
        e["fired"] = fired
    if off_topic is not None:
        e["off_topic"] = off_topic
    return e


def readings(recs, tmp_path, name="r"):
    _write(tmp_path / name, "sensor_log.jsonl", recs)
    return R.sensor_readings(R.load_run(tmp_path / name))


def fired_readings(share_by_need, n, tmp_path, name="b"):
    """n readings; a need fires in the first round(share * n) of them."""
    recs = []
    for i in range(n):
        recs.append(sensor(1 + i // 3, turn=i, fired={k: i < round(s * n) for k, s in share_by_need.items()}))
    return readings(recs, tmp_path, name)


# ----------------------------------------------------------------------------------------------- row 1
@pytest.mark.parametrize("share,status", [(0.20, "PASS"), (0.80, "PASS"), (0.50, "PASS"),
                                          (0.19, "FAIL"), (0.81, "FAIL"), (0.0, "FAIL"), (1.0, "FAIL")])
def test_row1_fire_share_at_and_around_20_and_80(tmp_path, share, status):
    shares = {n: 0.5 for n in NEEDS}
    shares["uptake"] = share                       # one sensor at the edge, the others well inside
    r = T.row_sensors_fire(fired_readings(shares, 100, tmp_path))
    assert r["status"] == status
    assert r["value"]["uptake"]["share"] == pytest.approx(share)


def test_row1_every_sensor_must_fire_in_band(tmp_path):
    r = T.row_sensors_fire(fired_readings({n: 0.2 for n in NEEDS}, 100, tmp_path))
    assert r["status"] == "PASS"
    shares = {n: 0.2 for n in NEEDS}
    shares["closure"] = 0.81
    assert T.row_sensors_fire(fired_readings(shares, 100, tmp_path, "b2"))["status"] == "FAIL"


def test_row1_missing_without_b_or_without_a_sensor(tmp_path):
    r = T.row_sensors_fire(None)
    assert r["status"] == "MISSING" and r["needs"] == [R.FIELDS["b_sensor_fired"]]
    # three sensors in band, the fourth never logged: MISSING (not a pass, and not defaulted to "never fired")
    r = T.row_sensors_fire(fired_readings({n: 0.5 for n in NEEDS if n != "novelty"}, 100, tmp_path))
    assert r["status"] == "MISSING" and "novelty" in r["needs"][0]
    # readings with levels only (no fired flags): MISSING
    r = T.row_sensors_fire(readings([sensor(1, levels={n: 0.5 for n in NEEDS})], tmp_path, "lv"))
    assert r["status"] == "MISSING"


# ----------------------------------------------------------------------------------------------- row 2
def peg_readings(tmp_path, k, level, other=0.5, gap_from=None):
    """k consecutive rounds at 'level' for coherence (rounds 5..4+k), other rounds at 'other'."""
    recs = []
    for rnd in range(1, 5 + k + 5):
        lv = level if 5 <= rnd < 5 + k else other
        if gap_from is not None and gap_from <= rnd < 5 + k:
            continue                                   # no reading: the level carries forward
        recs.append(sensor(rnd, turn=rnd, levels={n: (lv if n == "coherence" else 0.5) for n in NEEDS}))
    return readings(recs, tmp_path, f"p{k}_{level}_{gap_from}")


@pytest.mark.parametrize("level", [0.91, 0.09, 1.0, 0.0])
@pytest.mark.parametrize("k,status", [(30, "PASS"), (31, "FAIL"), (29, "PASS"), (45, "FAIL")])
def test_row2_pegged_30_passes_31_fails(tmp_path, level, k, status):
    r = T.row_no_pegged_need(peg_readings(tmp_path, k, level))
    assert r["status"] == status
    assert r["value"]["longest"]["rounds"] == k


@pytest.mark.parametrize("level", [0.9, 0.1, 0.5])
def test_row2_exactly_0_9_or_0_1_is_not_pegged(tmp_path, level):
    r = T.row_no_pegged_need(peg_readings(tmp_path, 40, level))
    assert r["status"] == "PASS" and r["value"]["longest"]["rounds"] == 0


def test_row2_a_switch_from_high_to_low_restarts_the_count(tmp_path):
    recs = [sensor(rnd, levels={n: (0.95 if rnd <= 20 else 0.05) if n == "novelty" else 0.5 for n in NEEDS})
            for rnd in range(1, 41)]
    r = T.row_no_pegged_need(readings(recs, tmp_path))
    assert r["value"]["longest"]["rounds"] == 20 and r["status"] == "PASS"


def test_row2_rounds_without_a_reading_carry_the_level(tmp_path):
    r = T.row_no_pegged_need(peg_readings(tmp_path, 31, 0.95, gap_from=7))   # readings only in rounds 5-6
    assert r["value"]["longest"]["rounds"] == 31 and r["status"] == "FAIL"


def test_row2_streams_are_per_agent(tmp_path):
    recs = []
    for rnd in range(1, 41):     # A pegged in odd rounds only, B in even only: neither stream is pegged long
        recs.append(sensor(rnd, agent="A", levels={n: 0.95 if rnd % 2 else 0.5 for n in NEEDS}))
        recs.append(sensor(rnd, agent="B", levels={n: 0.5 if rnd % 2 else 0.95 for n in NEEDS}))
    assert T.row_no_pegged_need(readings(recs, tmp_path))["value"]["longest"]["rounds"] == 1


def test_row2_missing(tmp_path):
    assert T.row_no_pegged_need(None)["status"] == "MISSING"
    recs = [sensor(r, levels={"novelty": 0.5}) for r in range(1, 50)]
    r = T.row_no_pegged_need(readings(recs, tmp_path))
    assert r["status"] == "MISSING" and "coherence" in r["needs"][0]


# ----------------------------------------------------------------------------------------------- row 3
def kind_moves(counts, lo=101, hi=200):
    out, rnd = [], lo
    for k, c in counts.items():
        for _ in range(c):
            out.append(R.Move(rnd, "A", k, ["P1"]))
            rnd = lo + (rnd - lo + 1) % (hi - lo + 1)
    return out


def test_entropy_bits_known_values():
    assert T.entropy_bits([1, 1]) == pytest.approx(1.0)
    assert T.entropy_bits([2, 1, 1]) == pytest.approx(1.5)
    assert T.entropy_bits([1] * 6) == pytest.approx(math.log2(6))
    assert int(T.ENTROPY_MAX * 100) == 258                      # the table's "2.58 bits"


@pytest.mark.parametrize("counts,status", [
    ({"predict": 50, "objection": 25, "far_recall": 25}, "PASS"),          # exactly 1.5 bits
    ({"predict": 201, "objection": 100, "far_recall": 99}, "FAIL"),        # 1.4975 bits
    ({"predict": 199, "objection": 100, "far_recall": 101}, "PASS"),       # 1.5025 bits
    ({"predict": 52, "objection": 24, "far_recall": 24}, "FAIL"),          # 1.4788 bits
    ({"predict": 48, "objection": 26, "far_recall": 26}, "PASS"),          # 1.5188 bits
    ({"predict": 50, "objection": 50}, "FAIL"),                            # 1.0 bit
    ({k: 10 for k in R.KINDS}, "PASS"),                                    # 2.585 bits
])
def test_row3_entropy_at_and_around_1_5(counts, status):
    r = T.row_kind_entropy(kind_moves(counts), 200)
    assert r["status"] == status
    assert r["value"]["bits"] == pytest.approx(T.entropy_bits(list(counts.values())))


def test_row3_only_rounds_101_to_200_count():
    inside = kind_moves({"predict": 50, "objection": 50})                              # 1.0 bit: fail
    outside = [R.Move(r, "A", k, ["P1"]) for r in (100, 201) for k in R.KINDS for _ in range(30)]
    assert T.row_kind_entropy(inside + outside, 250)["status"] == "FAIL"
    assert T.row_kind_entropy(inside + outside, 250)["value"]["n"] == 100


def test_row3_missing_when_the_run_is_short():
    mv = kind_moves({k: 10 for k in R.KINDS}, lo=1, hi=60)       # high entropy, but only 60 rounds
    r = T.row_kind_entropy(mv, 60)
    assert r["status"] == "MISSING" and r["needs"]
    assert T.row_kind_entropy(mv, 199)["status"] == "MISSING"
    assert T.row_kind_entropy(None, None)["status"] == "MISSING"


# ----------------------------------------------------------------------------------------------- row 4
def share_moves(on_top, total):
    return [R.Move(i + 1, "A", "develop_neglected", ["P0" if i < on_top else f"P{i + 1}"]) for i in range(total)]


@pytest.mark.parametrize("on_top,total,status", [(10, 100, "PASS"), (11, 100, "FAIL"), (9, 100, "PASS"),
                                                 (1, 10, "PASS"), (2, 19, "FAIL"), (3, 30, "PASS")])
def test_row4_share_at_and_around_10_percent(on_top, total, status):
    r = T.row_target_share(share_moves(on_top, total))
    assert r["status"] == status and r["value"]["share"] == pytest.approx(on_top / total)


def test_row4_connect_counts_both_targets_and_far_recall_is_not_in_the_denominator():
    mv = share_moves(10, 100)
    mv[50] = R.Move(51, "A", "connect_clusters", ["P0", "P51"])           # P0 now on 11 of 100 moves
    assert T.row_target_share(mv)["status"] == "FAIL"
    mv = share_moves(10, 90) + [R.Move(200 + i, "A", "far_recall", []) for i in range(30)]
    r = T.row_target_share(mv)                                            # 10 of 90 targeted = 0.111
    assert r["status"] == "FAIL" and r["value"]["targeted_moves"] == 90 and r["value"]["untargeted_moves"] == 30


def test_row4_missing_and_undecided():
    assert T.row_target_share(None)["status"] == "MISSING"
    assert T.row_target_share([R.Move(1, "A", "far_recall", [])])["status"] == "UNDECIDED"


# ----------------------------------------------------------------------------------------------- row 5
def pairs(xs, ys):
    return [{"predicted": x, "realised": y} for x, y in zip(xs, ys)]


def test_row5_sign_of_the_correlation():
    xs = [0.0, 1.0, 2.0, 3.0, 4.0]
    assert T.row_prediction_correlation(pairs(xs, [0, 1, 2, 3, 4]))["status"] == "PASS"
    small = T.row_prediction_correlation(pairs(xs, [1.0, 0.0, 1.0, 0.0, 1.01]))   # r slightly above 0
    assert 0 < small["value"]["r"] < 0.05 and small["status"] == "PASS"
    zero = T.row_prediction_correlation(pairs([-1, 0, 1, 0], [0, 1, 0, -1]))       # r = 0 exactly
    assert zero["value"]["r"] == 0 and zero["status"] == "FAIL"
    neg = T.row_prediction_correlation(pairs(xs, [1.01, 0.0, 1.0, 0.0, 1.0]))      # r slightly below 0
    assert -0.05 < neg["value"]["r"] < 0 and neg["status"] == "FAIL"


def test_row5_missing_and_undecided():
    assert T.row_prediction_correlation(None)["status"] == "MISSING"
    assert T.row_prediction_correlation([])["status"] == "UNDECIDED"
    assert T.row_prediction_correlation(pairs([1, 2], [1, 2]))["status"] == "UNDECIDED"
    assert T.row_prediction_correlation(pairs([1, 1, 1], [1, 2, 3]))["status"] == "UNDECIDED"


def test_row5_reads_v2_samples_as_reductions(tmp_path):
    """predicted = -expected, realised = -change, from drive_status[agent]["raw"] (a v2 status answer)."""
    snap = {"snapshot": {"samples": [{"action": "predict", "need": "novelty", "attempt": f"A-a{i}",
                                       "expected": -0.1 * i, "change": -0.1 * i - 0.01} for i in range(5)]
                                     + [{"action": "predict", "need": "uptake", "expected": None, "change": 0.3}]}}
    d = tmp_path / "run"
    _write(d, "controller_log.jsonl", [move(1, "predict")])
    (d / "flags.json").write_text(json.dumps({"provider_flags": {"drive_status": {"A": {"samples": {}, "raw": snap}}}}))
    p = R.prediction_pairs(R.load_run(d))
    assert len(p) == 5                                  # the sample without "expected" is not a pair
    assert p[2]["predicted"] == pytest.approx(0.2) and p[2]["realised"] == pytest.approx(0.21)
    assert T.row_prediction_correlation(p)["status"] == "PASS"


# ----------------------------------------------------------------------------------------------- row 6
def off_readings(tmp_path, k, n, name):
    return readings([sensor(1 + i, turn=i, off_topic=i < k) for i in range(n)], tmp_path, name)


@pytest.mark.parametrize("k_run,status", [(10, "PASS"), (11, "FAIL"), (9, "PASS"), (0, "PASS"), (100, "FAIL")])
def test_row6_off_topic_not_above_b(tmp_path, k_run, status):
    b = off_readings(tmp_path, 10, 100, "b")
    r = T.row_off_topic_vs_b(off_readings(tmp_path, k_run, 100, "d"), b)
    assert r["status"] == status


def test_row6_missing(tmp_path):
    d = off_readings(tmp_path, 0, 100, "d")
    assert T.row_off_topic_vs_b(d, None)["status"] == "MISSING"       # no B: never "0 <= nothing"
    assert T.row_off_topic_vs_b(None, d)["status"] == "MISSING"
    lv = readings([sensor(1, levels={"coherence": 0.5})], tmp_path, "lv")
    assert T.row_off_topic_vs_b(lv, d)["status"] == "MISSING"         # readings without off_topic: not defaulted


# ----------------------------------------------------------------------------------------------- reader + table
def test_reader_refuses_malformed_logs(tmp_path):
    for i, bad in enumerate([sensor(1, levels={"coherence": 1.2}), sensor(1, fired={"coherence": 1}),
                             sensor(1, levels={"mood": 0.5}), sensor(1, off_topic="no")]):
        _write(tmp_path / f"x{i}", "sensor_log.jsonl", [bad])
        with pytest.raises(R.LogError):
            R.sensor_readings(R.load_run(tmp_path / f"x{i}"))
    _write(tmp_path / "m", "controller_log.jsonl", [move(1, "dance")])
    with pytest.raises(R.LogError):
        R.moves(R.load_run(tmp_path / "m"))


def test_reader_skips_failed_and_null_moves(tmp_path):
    ev = [move(1, "predict"), {**move(1, "objection"), "failed": True}, {**move(2, None), "targets": []},
          {"event": "extract_failed", "round": 2}]
    _write(tmp_path / "r", "controller_log.jsonl", ev)
    run = R.load_run(tmp_path / "r")
    assert [m.kind for m in R.moves(run)] == ["predict"] and R.last_round(run) == 2


def full_run(tmp_path):
    """A 200-round D2 run whose every row passes, and its B run."""
    ev = []
    kinds = list(R.KINDS)
    for rnd in range(1, 201):
        for j, a in enumerate("ABC"):
            k = kinds[(rnd + j) % 6]
            ev.append(move(rnd, k, [] if k == "far_recall" else [f"P{(rnd * 3 + j) % 40}"], agent=a))
            ev.append(sensor(rnd, turn=3 * rnd + j, agent=a, levels={n: 0.3 + 0.1 * ((rnd + j) % 4) for n in NEEDS},
                             fired={n: (rnd + j) % 2 == 0 for n in NEEDS}, off_topic=(rnd % 10 == 0)))
    d = tmp_path / "d2"
    _write(d, "controller_log.jsonl", ev)
    (d / "omega_run.json").write_text(json.dumps({"arm": "D2", "topic": "pilot", "seed": 0, "total_rounds": 200}))
    raw = {"snapshot": {"samples": [{"action": "predict", "need": "closure", "expected": -0.01 * i,
                                     "change": -0.01 * i + 0.003 * (-1) ** i} for i in range(20)],
                        "changes": [{"action": "predict", "need": "closure", "count": 20}]}}
    thr = {"path": "results/sensor_calib/thresholds.json", "sha256": "ab" * 32}
    (d / "flags.json").write_text(json.dumps({"provider_flags": {"drive_status": {
        a: {"samples": {"predict": {"closure": 20}}, "raw": raw} for a in "ABC"}}, "sensor_thresholds": thr}))
    b = tmp_path / "b0"
    _write(b, "sensor_log.jsonl", [sensor(1 + i // 3, turn=i, fired={n: i % 2 == 0 for n in NEEDS},
                                          off_topic=i % 5 == 0) for i in range(600)])
    (b / "sensor_replay.json").write_text(json.dumps({"thresholds": thr}))
    return d, b


def test_unnamed_thresholds_file_is_listed_as_missing(tmp_path):
    d, b = full_run(tmp_path)
    (b / "sensor_replay.json").unlink()
    t = T.build_table(d, [b])
    assert t["thresholds"]["sha256"] == "ab" * 32 and t["b_thresholds"] == {"b0": None}
    assert any(R.FIELDS["thresholds"] in f and "b0" in f for f in t["missing_fields"])


def test_whole_table_passes_on_a_healthy_run_and_writes_json(tmp_path, capsys):
    d, b = full_run(tmp_path)
    out = tmp_path / "t.json"
    rc = T.main([str(d), "--b", str(b), "--json", str(out)])
    t = json.loads(out.read_text())
    assert [r["status"] for r in t["rows"]] == ["PASS"] * 6, [r["detail"] for r in t["rows"]]
    assert rc == 0 and t["all_pass"] and t["missing_fields"] == []
    assert t["sample_counts"]["pooled"] == {"predict": {"closure": 60}}
    text = capsys.readouterr().out
    for test, threshold in [(x[1], x[2]) for x in T.ROW_TESTS]:
        assert test in text and threshold in text
    assert "TABLE: PASS" in text


def test_whole_table_without_b_is_not_a_pass(tmp_path):
    d, _ = full_run(tmp_path)
    t = T.build_table(d)
    st = {r["id"]: r["status"] for r in t["rows"]}
    assert st["sensors_fire"] == "MISSING" and st["off_topic_vs_b"] == "MISSING"
    assert not t["all_pass"] and len(t["missing_fields"]) == 2
    assert T.main([str(d), "--json", str(tmp_path / "x.json")]) == 1


def test_empty_folder_no_row_passes_and_every_field_is_listed(tmp_path):
    (tmp_path / "e").mkdir()
    t = T.build_table(tmp_path / "e")
    assert all(r["status"] == "MISSING" for r in t["rows"]) and not t["all_pass"]
    assert all(r["needs"] for r in t["rows"])
    for key in ("moves", "sensor_levels", "sensor_off_topic", "b_sensor_fired", "v2_samples", "sample_counts"):
        assert any(R.FIELDS[key] in f for f in t["missing_fields"]), key


def test_thresholds_are_the_table_s():
    assert (T.FIRE_MIN, T.FIRE_MAX, T.PEG_HIGH, T.PEG_LOW, T.PEG_MAX_ROUNDS) == (0.20, 0.80, 0.9, 0.1, 30)
    assert (T.ENTROPY_ROUNDS, T.ENTROPY_MIN, T.TARGET_SHARE_MAX) == ((101, 200), 1.5, 0.10)
    assert [x[2] for x in T.ROW_TESTS] == ["20-80% of turns", "never for more than 30 rounds",
                                           "at least 1.5 of 2.58 bits", "at most 10%", "positive correlation",
                                           "not above arm B's"]


@pytest.mark.skipif(not os.path.isdir(MOCK_RUN), reason="committed arm-R mock run not present")
def test_committed_arm_r_mock_run():
    t = T.build_table(MOCK_RUN)
    st = {r["id"]: r["status"] for r in t["rows"]}
    assert st == {"sensors_fire": "MISSING", "no_pegged_need": "MISSING", "kind_entropy": "MISSING",
                  "target_share": "PASS", "prediction_correlation": "MISSING", "off_topic_vs_b": "MISSING"}
    ts = next(r for r in t["rows"] if r["id"] == "target_share")["value"]
    assert (ts["target"], ts["moves_on_target"], ts["targeted_moves"]) == ("Q2", 7, 70)
    assert not t["all_pass"] and t["arm"] == "R" and t["last_round"] == 30
    assert sum(sum(d.values()) for d in t["sample_counts"]["pooled"].values()) > 0


def test_reader_finds_s1_run_d2_layout(tmp_path):
    """s1_run --arm D2 (LazyD2.run_flags) keeps d2_status and sensor_thresholds under flags.json provider_flags."""
    snap = {"snapshot": {"samples": [{"action": "predict", "need": "novelty", "attempt": f"A-a{i}",
                                       "expected": -0.1 * i, "change": -0.1 * i - 0.01} for i in range(5)]}}
    d = tmp_path / "run"
    _write(d, "controller_log.jsonl", [move(1, "predict")])
    (d / "flags.json").write_text(json.dumps({"provider_flags": {
        "d2_status": {"A": {"samples": {}, "raw": snap}},
        "sensor_thresholds": {"path": "t.json", "sha256": "cd" * 32}}}))
    p = R.prediction_pairs(R.load_run(d))
    assert len(p) == 5 and T.row_prediction_correlation(p)["status"] == "PASS"
    assert T.build_table(d, [])["thresholds"]["sha256"] == "cd" * 32
