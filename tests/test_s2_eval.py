"""S2 evaluation (order t-2026-12-16-omega-collapse-arm-r-eval, Do 2-6, Acceptance 2-5). Offline, fake embedder."""
import json
import math

import pytest

import s2_synth as SY
from omega_collapse.metrics import stats
from omega_collapse.metrics.embed import CachedEmbeddings
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient
from omega_harness import s2_eval as S

DIM = 64


@pytest.fixture(scope="module")
def emb(tmp_path_factory):
    return CachedEmbeddings(FakeEmbeddingsClient(dim=DIM), tmp_path_factory.mktemp("cache"), dim=DIM)


@pytest.fixture(scope="module")
def results(tmp_path_factory, emb):
    root = tmp_path_factory.mktemp("s2synth")
    out = {}
    for sc in ("Full", "Partial", "Null"):
        out[sc] = S.evaluate(SY.build(root, sc), emb, m=0.05)
    inv = SY.build(root / "inv", "Full", failed={("D2", 0, 1): 19, ("R", 1, 2): 18})   # 19/600 > 2%; 18/600 = 3%
    out["Invalid"] = S.evaluate(inv, emb, m=0.05, equal_utterance=False)
    edge = SY.build(root / "edge", "Full", failed={("D2", 0, 1): 12})                   # 12/600 = 2.0%: still valid
    out["Edge"] = S.evaluate(edge, emb, m=0.05, equal_utterance=False)
    return out


@pytest.mark.parametrize("sc", ["Full", "Partial", "Null"])
def test_synthetic_folders_reach_their_tier(results, sc):
    r = results[sc]
    assert r["full"]["tier"] == sc, (r["full"]["reason"], r["full"]["conditions"])
    assert r["full"]["invalid_runs"] == [] and r["full"]["unscorable_runs"] == []
    txt = S.report(r)
    assert f"TIER: {sc}" in txt
    for k in r["full"]["conditions"]:                       # per-condition pass/fail printed
        assert f"  {k}: " in txt


def test_full_details(results):
    F = results["Full"]["full"]
    assert all(F["comparisons"]["rows"][a]["pass"] for a in ("B", "P", "R"))
    assert all(c["pass"] for c in F["conditions"].values())
    assert F["arms"]["D2"]["n_runs"] == 6 and F["arms"]["D2"]["topics"] == sorted(SY.TOPICS)


def test_partial_and_null_reasons(results):
    P = results["Partial"]["full"]
    assert P["comparisons"]["rows"]["B"]["pass"] and P["comparisons"]["rows"]["P"]["pass"]
    assert not P["comparisons"]["rows"]["R"]["pass"]
    assert "not R" in P["reason"]
    N = results["Null"]["full"]
    assert not N["comparisons"]["rows"]["B"]["pass"] and "primary comparisons" in N["reason"]


def test_a_failed_condition_makes_null(tmp_path, emb):
    """D2 beats B, P and R on the primary metric, but its judge quality is 0.5 below B's: Null, not Full."""
    root = SY.build(tmp_path, "Full", topics=(0,))
    for d in root.glob("D2_*"):
        (d / "judge.json").write_text(json.dumps({"quality": 2.5, "ideas": 9.0}))
    r = S.evaluate(root, emb, m=0.05, equal_utterance=False)["full"]
    assert all(r["comparisons"]["rows"][a]["pass"] for a in ("B", "P", "R"))
    assert r["tier"] == "Null" and "judge_within_0.3_of_B" in r["reason"]


def test_invalid_run_flagged(results):
    I = results["Invalid"]["full"]
    assert I["tier"] == "PENDING_RERUN" and I["tier_valid_runs_only"] == "Full"
    bad = {x["run_id"]: x["reasons"] for x in I["invalid_runs"]}
    assert set(bad) == {"D2_t0_s1", "R_t1_s2"}
    assert "> 2%" in bad["D2_t0_s1"][0] and "19/600" in bad["D2_t0_s1"][0]
    assert I["arms"]["D2"]["n_runs"] == 5                    # left out of the evaluation
    assert "PENDING_RERUN" in S.report(results["Invalid"])
    E = results["Edge"]["full"]
    assert E["tier"] == "Full" and E["invalid_runs"] == []   # exactly 2% is not "more than 2%"


def test_controller_arm_without_count_is_invalid(tmp_path, emb):
    root = SY.build(tmp_path, "Full", topics=(0,))
    (root / "R_t0_s0" / "controller_log.jsonl").unlink()
    r = S.evaluate(root, emb, m=0.05, equal_utterance=False)["full"]
    assert [x["run_id"] for x in r["invalid_runs"]] == ["R_t0_s0"]
    assert "without a failed-turn count" in r["invalid_runs"][0]["reasons"][0]


def test_equal_utterance_reported_next_to_every_metric(results):
    r = results["Full"]
    E = r["equal_utterance"]
    assert E["k_per_interval"] == 30                         # D2 has 40 per interval, the others 30
    d2 = [x for x in E["runs"] if x["arm"] == "D2"][0]
    assert d2["n_utterances"] == 200 * 3                     # thinned to 30 per 10 rounds
    full_d2 = [x for x in r["full"]["runs"] if x["arm"] == "D2"][0]
    assert full_d2["n_utterances"] == 200 * 4
    assert E["tier"] == "Full" and set(E["conditions"]) == set(r["full"]["conditions"])
    txt = S.report(r)
    assert "equal-utterance sensitivity (k = 30 per interval)" in txt
    for a in ("B", "P", "R"):
        line = [l for l in txt.splitlines() if l.startswith(f"  vs {a}: ")][0]
        assert line.count("diff") == 2                       # full | equal-utterance
    for c in ("within_late_reanchored", "vendi_late", "cross_run", "on_topic_late"):
        for a in ("D2", "B", "P", "R"):
            assert r["full"]["arms"][a][c] is not None and E["arms"][a][c] is not None


def test_equalize_round_robin():
    recs = [{"round": 1, "text": f"r1u{i}"} for i in range(5)] + [{"round": 2, "text": "r2u0"}] + \
           [{"round": 3, "text": f"r3u{i}"} for i in range(3)]
    got = [x["text"] for x in S.equalize(recs, 4)]
    assert got == ["r1u0", "r1u1", "r2u0", "r3u0"]          # round robin: r1, r2, r3, then r1 again; original order
    assert S.equalize(recs, 20) == recs


def test_metrics_are_the_s1_scoring_code(results, tmp_path, emb):
    """Useless-if 1: the per-run metrics equal omega_collapse.eval.pipeline.score_run's on the same run."""
    from omega_collapse.eval import pipeline
    root = SY.build(tmp_path, "Full", topics=(0,), seeds=(0, 1))
    for d in sorted(root.iterdir()):
        s = pipeline.score_run(d, emb)
        e = S.score_one(d, emb, None, S.S2Rule())
        assert e["within_late_reanchored"] == s["within_late_reanchored"]
        assert e["vendi_late"] == s["vendi_late"]
        assert e["lexical_plateau"] == s["lexical"]["plateau"]
        ys = [y["y"] for y in e["_y"]]
        assert len(ys) == 10 and sum(ys) / 10 == pytest.approx(s["within_late_reanchored"], abs=1e-12)
    cross = S.cross_by_arm_per_topic([S.score_one(d, emb, None, S.S2Rule()) for d in sorted(root.iterdir())], emb)
    ref = pipeline.cross_by_arm([pipeline.score_run(d, emb) for d in sorted(root.iterdir())], emb)
    assert cross == pytest.approx(ref)                       # one topic: per-topic mean == the pipeline's value


# ── Holm and the 0.03 margin on known numbers (Acceptance 3) ──
def test_holm_known_numbers():
    assert stats.holm_adjust([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert stats.holm_adjust([0.02, 0.001, 0.5]) == pytest.approx([0.04, 0.003, 0.5])


def _fake_reg(rows):
    """arm_regression rows with reference D2: coef = X - D2."""
    out = [{"arm": a, "ref": "D2", "coef": -d, "se": se, "t": -d / se, "df": 8, "p_raw": p, "n_obs": 120,
            "n_clusters": 9} for a, (d, se, p) in rows.items()]
    for r, ph in zip(out, stats.holm_adjust([r["p_raw"] for r in out])):
        r["p_holm"] = ph
    return out


def _comp(monkeypatch, rows, **kw):
    monkeypatch.setattr(S.stats, "arm_regression", lambda ys, ref: _fake_reg(rows))
    scored = [{"arm": a, "_y": []} for a in ("D2", "B", "P", "R")]
    return S.comparisons(scored, S.S2Rule(**kw))["rows"]


def test_margin_and_holm_point_rule(monkeypatch):
    # raw p 0.010, 0.020, 0.030 -> Holm 0.030, 0.040, 0.040: all < 0.05; diffs straddle the 0.03 margin
    r = _comp(monkeypatch, {"B": (0.031, 0.005, 0.010), "P": (0.0299, 0.005, 0.020), "R": (0.05, 0.005, 0.030)})
    assert [round(r[a]["p_holm"], 6) for a in "BPR"] == [0.03, 0.04, 0.04]
    assert (r["B"]["pass"], r["P"]["pass"], r["R"]["pass"]) == (True, False, True)    # P: 0.0299 < 0.03
    # raw p 0.02 for every arm -> Holm 0.06: no pass although every raw p < 0.05 and every diff >= 0.03
    r = _comp(monkeypatch, {"B": (0.04, 0.005, 0.02), "P": (0.04, 0.005, 0.02), "R": (0.04, 0.005, 0.02)})
    assert all(r[a]["p_holm"] == pytest.approx(0.06) and not r[a]["pass"] for a in "BPR")
    # exactly at the margin passes ("by at least 0.03")
    r = _comp(monkeypatch, {"B": (0.03, 0.005, 0.001), "P": (0.03, 0.005, 0.001), "R": (0.03, 0.005, 0.001)})
    assert all(r[a]["pass"] for a in "BPR")


def test_margin_shifted_rule_known_numbers(monkeypatch):
    # D2 - B = 0.05, se 0.005, df 8: t = (0.05 - 0.03) / 0.005 = 4; two-sided p(t=4, df=8) = 0.003949
    r = _comp(monkeypatch, {"B": (0.05, 0.005, 1e-6), "P": (0.031, 0.005, 1e-6), "R": (0.10, 0.005, 1e-9)},
              margin_test="shifted")
    assert stats.t_two_sided_p(4.0, 8) == pytest.approx(0.003949, abs=2e-6)
    assert r["B"]["p_shifted_raw"] == pytest.approx(0.003949 / 2, abs=2e-6)
    # P: t = 0.2 -> one-sided p ~ 0.42: fails the shifted rule although it passes the point rule
    assert r["P"]["pass_point"] and not r["P"]["pass_shifted"] and not r["P"]["pass"]
    assert r["B"]["pass"] and r["R"]["pass"]
    hs = stats.holm_adjust([r[a]["p_shifted_raw"] for a in "BPR"])
    assert [r[a]["p_shifted_holm"] for a in "BPR"] == pytest.approx(hs)


def test_regression_balanced_design_diff_is_mean_difference():
    """The real arm_regression on a balanced design: D2 - X equals the difference of the arm means."""
    ys = []
    for a, base in (("D2", 0.30), ("B", 0.20), ("P", 0.21), ("R", 0.25)):
        for s in range(3):
            for w in range(11, 21):
                ys.append({"run_id": f"{a}{s}", "arm": a, "window": w, "y": base + 0.01 * s + 0.001 * (w % 3)})
    reg = {r["arm"]: r for r in stats.arm_regression(ys, ref="D2")}
    for a, base in (("B", 0.20), ("P", 0.21), ("R", 0.25)):
        assert -reg[a]["coef"] == pytest.approx(0.30 - base)
    assert len(reg) == 3 and all(r["df"] == 11 for r in reg.values())          # 12 clusters - 1


def test_not_decidable_without_m_or_arm(tmp_path, emb):
    root = SY.build(tmp_path, "Full", topics=(0,))
    r = S.evaluate(root, emb, m=None, equal_utterance=False)["full"]
    assert r["tier"] == "NOT_DECIDABLE" and "on_topic_guard" in r["reason"]
    for d in root.glob("R_*"):
        import shutil
        shutil.rmtree(d)
    r = S.evaluate(root, emb, m=0.05, equal_utterance=False)["full"]
    assert r["tier"] == "NOT_DECIDABLE" and "['R']" in r["reason"]


def test_cli_prints_tier(tmp_path, capsys):
    root = SY.build(tmp_path, "Partial", topics=(0,))
    rc = S.main(["--results", str(root), "--cache-dir", str(tmp_path / "c"), "--fake-embed", "--margin-m", "0.05",
                 "--out", str(tmp_path / "res.json")])
    out = capsys.readouterr().out
    assert rc == 0 and "TIER: Partial" in out
    assert json.loads((tmp_path / "res.json").read_text())["full"]["tier"] == "Partial"


def test_on_topic_margin_rule():
    import importlib.util
    from pathlib import Path
    p = Path(S.__file__).resolve().parents[1] / "tools" / "s2_eval" / "on_topic_margin.py"
    spec = importlib.util.spec_from_file_location("otm", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    r = mod.margin([0.60, 0.62, 0.61], [0.50, 0.52, 0.54])
    assert r["gap_AB"] == pytest.approx(0.09) and r["noise_B_2sd"] == pytest.approx(0.04) and r["m"] == pytest.approx(0.09)
    r = mod.margin([0.50, 0.50], [0.52, 0.48, 0.56])       # B above A: gap 0, noise decides
    assert r["gap_AB"] == 0.0 and r["m"] == pytest.approx(2 * 0.04)
