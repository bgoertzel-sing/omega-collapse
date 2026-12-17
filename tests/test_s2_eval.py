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
    assert set(E["k_per_interval"].values()) == {30}         # D2 has 40 per interval, the others 30
    d2 = [x for x in E["runs"] if x["arm"] == "D2"][0]
    assert d2["n_utterances"] == 200 * 3                     # thinned to 30 per 10 rounds
    full_d2 = [x for x in r["full"]["runs"] if x["arm"] == "D2"][0]
    assert full_d2["n_utterances"] == 200 * 4
    assert set(E["conditions"]) == set(r["full"]["conditions"])
    txt = S.report(r)
    assert "equal-utterance sensitivity (k = 30 per interval in every run)" in txt
    for a in ("B", "P", "R"):
        line = [l for l in txt.splitlines() if l.startswith(f"  vs {a}: ")][0]
        assert line.count("diff") == 2                       # full | equal-utterance
    for c in ("within_late_reanchored", "vendi_late", "cross_run", "on_topic_late"):
        for a in ("D2", "B", "P", "R"):
            assert r["full"]["arms"][a][c] is not None and E["arms"][a][c] is not None


def _write_run(d, per_interval):
    """A transcript with per_interval[w] utterances in 10-round interval w (w = 1, 2, ...), spread over its rounds."""
    d.mkdir(parents=True)
    with open(d / "transcript.jsonl", "w", encoding="utf-8") as f:
        for w, n in enumerate(per_interval, start=1):
            for i in range(n):
                rnd = (w - 1) * 10 + 1 + i % 10
                f.write(json.dumps({"round": rnd, "agent": f"a{i % 3}", "text": f"w{w} u{i} text"}) + "\n")
    return d


def test_equal_counts_with_a_short_interval(tmp_path):
    """Review 2 finding 1: a 29-utterance interval in one run and 40 in another used to give 29 vs 30. Now every run
    has exactly the same count in every interval, whatever the counts are."""
    a = _write_run(tmp_path / "runs" / "B_s0", [40, 29, 40, 35])
    b = _write_run(tmp_path / "runs" / "D2_s0", [40, 40, 31, 50])
    k = S.equal_k([a, b])
    assert k == {1: 40, 2: 29, 3: 31, 4: 35}
    eq = [S.write_equalized(r, tmp_path / "eq", k) for r in (a, b)]
    S.check_equalized(eq, k)
    assert S.interval_counts(eq[0]) == S.interval_counts(eq[1]) == k


def test_equal_counts_when_an_interval_is_missing_in_one_run(tmp_path):
    a = _write_run(tmp_path / "runs" / "B_s0", [40, 40, 0, 40])
    b = _write_run(tmp_path / "runs" / "D2_s0", [40, 40, 33, 45])
    k = S.equal_k([a, b])
    assert k == {1: 40, 2: 40, 3: 0, 4: 40}
    eq = [S.write_equalized(r, tmp_path / "eq", k) for r in (a, b)]
    S.check_equalized(eq, k)
    assert S.interval_counts(eq[0]) == S.interval_counts(eq[1]) == {1: 40, 2: 40, 4: 40}


def test_equalize_refuses_a_target_above_the_count(tmp_path):
    a = _write_run(tmp_path / "runs" / "B_s0", [29, 40])
    with pytest.raises(ValueError, match="fewer than its target"):
        S.equalize(S._records(a), {1: 30, 2: 30})


def test_check_equalized_refuses_unequal_counts(tmp_path):
    a = _write_run(tmp_path / "runs" / "B_s0", [29, 30])
    with pytest.raises(ValueError, match="unequal intervals"):
        S.check_equalized([a], {1: 30, 2: 30})


def test_margin_file_refused_on_another_embedder(tmp_path):
    """Review 2 finding 2: an m computed on one embedder is refused by an evaluation on another."""
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"m": 0.0322, "embedder": "local:WhereIsAI/UAE-Large-V1"}))
    with pytest.raises(SystemExit, match="recompute m on the evaluation embedder"):
        S.margin_from_file(p, "text-embedding-3-large")
    m, src = S.margin_from_file(p, "local:WhereIsAI/UAE-Large-V1")
    assert m == pytest.approx(0.0322) and "UAE-Large-V1" in src


def test_equal_utterance_never_copies_judge_scores(results):
    """Review 1 finding 3: without a judge for the thinned transcripts the equal-utterance judge cells are empty and
    the judge conditions are not evaluated; the full runs' judge.json is never reused."""
    r = results["Full"]
    E = r["equal_utterance"]
    assert "not computed" in E["judge_source"]
    for a in ("D2", "B", "P", "R"):
        assert r["full"]["arms"][a]["judge_quality"] is not None
        assert E["arms"][a]["judge_quality"] is None and E["arms"][a]["ideas_late"] is None
    for c in ("judge_within_0.3_of_B", "ideas_above_max_BP"):
        assert not E["conditions"][c]["evaluated"]
    assert E["tier"] == "NOT_DECIDABLE"
    assert "equal-utterance judge quality and idea counts: not computed" in S.report(r)


def _excerpt_judge():
    """Fake judge whose scores depend on the excerpt text: ideas = one per line, coherence from the line count."""
    import re as _re
    calls = []

    def llm(prompt):
        calls.append(prompt)
        x = prompt.split("=== Excerpt X ===", 1)[1].split("=== Excerpt Y ===", 1)[0].strip().splitlines()
        y = prompt.split("=== Excerpt Y ===", 1)[1].strip().splitlines()

        def side(lines):
            return {"coherence": 1 + min(4, len(lines) // 10), "interesting": 3,
                    "ideas": [f"idea {i} " + _re.sub(r"\W+", " ", l)[-12:] for i, l in enumerate(lines)]}
        return json.dumps({"X": side(x), "Y": side(y), "more_interesting": "tie"})
    llm.calls = calls
    return llm


def test_equal_utterance_judge_recomputed_on_thinned_transcripts(tmp_path, emb):
    """Finding 3: with a judge, quality and idea counts are computed by the S1 judge code on the thinned runs, so
    they are sensitive to the thinning (D2: 40 -> 30 utterances per window) and differ from the full runs' values."""
    import shutil
    from omega_collapse.eval.judge_runs import judge_all
    root = SY.build(tmp_path / "j", "Full", topics=(0,), seeds=(0, 1))
    full_copy = tmp_path / "full_copy"
    shutil.copytree(root, full_copy)
    judge_all(full_copy, _excerpt_judge(), "B", 5, 0)                # the S1 judge on the FULL transcripts
    for d in full_copy.iterdir():
        shutil.copy2(d / "judge.json", root / d.name / "judge.json")
    llm = _excerpt_judge()
    eq_dir = tmp_path / "eq"
    r = S.evaluate(root, emb, m=0.05, judge_llm=llm, write_equalized_to=eq_dir)
    F, E = r["full"], r["equal_utterance"]
    assert llm.calls and "judge_runs.judge_all" in E["judge_source"]
    assert F["arms"]["D2"]["ideas_late"] == pytest.approx(40.0)     # full: 4 utterances x 10 rounds per window
    assert E["arms"]["D2"]["ideas_late"] == pytest.approx(30.0)     # thinned to k = 30
    assert E["arms"]["B"]["ideas_late"] == pytest.approx(30.0)
    assert E["arms"]["D2"]["judge_quality"] != F["arms"]["D2"]["judge_quality"]
    ref = judge_all(eq_dir, _excerpt_judge(), "B", 5, 0)            # same numbers as judging the thinned folder
    for run in E["runs"]:
        assert run["ideas_late"] == pytest.approx(ref[run["run_id"]]["ideas"])
        assert run["judge_quality"] == pytest.approx(ref[run["run_id"]]["quality"])
    assert all(E["conditions"][c]["evaluated"] for c in E["conditions"])
    assert not E["conditions"]["ideas_above_max_BP"]["pass"]       # 30 vs 30: the thinning removes D2's edge
    assert F["conditions"]["ideas_above_max_BP"]["pass"]
    r2 = S.evaluate(root, emb, m=0.05, judge_equal_dir=eq_dir)      # precomputed judge.json for the thinned runs
    assert r2["equal_utterance"]["arms"]["D2"]["ideas_late"] == pytest.approx(30.0)


def test_controller_log_counts_extractor_failures(tmp_path, emb):
    """Finding 2: extractor/sensor failures in controller_log.jsonl make failed controller turns for the 2% rule."""
    root = SY.build(tmp_path, "Full", topics=(0,))
    p = root / "R_t0_s0" / "controller_log.jsonl"
    ev = [json.loads(l) for l in p.read_text().splitlines()]
    out = []
    for i, e in enumerate(ev):
        if i % 40 == 0:                                         # 15 extractor failures, each before its own decision
            out.append({"event": "extract_failed", "round": e["round"], "error": "RuntimeError: x"})
        out.append(e)
    p.write_text("".join(json.dumps(x) + "\n" for x in out))
    assert S.controller_turns(root / "R_t0_s0")["failed"] == 15 and S.controller_turns(root / "R_t0_s0")["turns"] == 600
    r = S.evaluate(root, emb, m=0.05, equal_utterance=False)["full"]
    assert [x["run_id"] for x in r["invalid_runs"]] == ["R_t0_s0"] and "15/600" in r["invalid_runs"][0]["reasons"][0]


def test_equalize_round_robin():
    recs = [{"round": 1, "text": f"r1u{i}"} for i in range(5)] + [{"round": 2, "text": "r2u0"}] + \
           [{"round": 3, "text": f"r3u{i}"} for i in range(3)]
    got = [x["text"] for x in S.equalize(recs, {1: 4})]
    assert got == ["r1u0", "r1u1", "r2u0", "r3u0"]          # round robin: r1, r2, r3, then r1 again; original order
    assert S.equalize(recs, {1: 9}) == recs                  # exactly the interval's count: kept whole
    with pytest.raises(ValueError, match="fewer than its target"):
        S.equalize(recs, {1: 20})                            # never left short and unequal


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


def test_margin_is_tested_by_default_with_holm(monkeypatch):
    """Review 1 finding 4: the default rule tests H0: D2 - X <= 0.03 one-sided, Holm over the three comparisons."""
    assert not hasattr(S.S2Rule(), "margin_test")             # one rule, no switch
    # D2 - B = 0.05, se 0.005, df 8: t = (0.05 - 0.03) / 0.005 = 4; two-sided p(t=4, df=8) = 0.003949
    r = _comp(monkeypatch, {"B": (0.05, 0.005, 1e-6), "P": (0.031, 0.005, 1e-6), "R": (0.10, 0.005, 1e-9)})
    assert stats.t_two_sided_p(4.0, 8) == pytest.approx(0.003949, abs=2e-6)
    assert r["B"]["p_shifted_raw"] == pytest.approx(0.003949 / 2, abs=2e-6)
    hs = stats.holm_adjust([r[a]["p_shifted_raw"] for a in "BPR"])
    assert [r[a]["p_shifted_holm"] for a in "BPR"] == pytest.approx(hs)
    assert r["B"]["p_shifted_holm"] == pytest.approx(0.003949, abs=4e-6)     # second smallest: x 2
    # P: estimate 0.031 >= 0.03 and zero-null p tiny, but t = 0.2 -> margin p ~ 0.42: fails
    assert r["P"]["p_holm"] < 0.05 and r["P"]["p_shifted_raw"] == pytest.approx(0.4231, abs=1e-3)
    assert (r["B"]["pass"], r["P"]["pass"], r["R"]["pass"]) == (True, False, True)


def test_estimate_exactly_at_margin_fails(monkeypatch):
    r = _comp(monkeypatch, {"B": (0.03, 0.005, 0.001), "P": (0.03, 0.005, 0.001), "R": (0.03, 0.005, 0.001)})
    for a in "BPR":
        assert r[a]["p_holm"] < 0.05                         # the zero-null would pass ...
        assert r[a]["p_shifted_raw"] == pytest.approx(0.5)   # ... but the margin null is not rejected
        assert not r[a]["pass"]


def test_holm_on_the_margin_p_values(monkeypatch):
    """Raw one-sided margin p ~ 0.02 for each arm: each < 0.05 alone, Holm 0.06: no comparison passes."""
    t = 2.449                                                # one-sided p(t, df 8) ~ 0.02
    d = 0.03 + t * 0.005
    r = _comp(monkeypatch, {a: (d, 0.005, 1e-6) for a in "BPR"})
    for a in "BPR":
        assert r[a]["p_shifted_raw"] == pytest.approx(0.02, abs=2e-4) and r[a]["p_shifted_raw"] < 0.05
        assert r[a]["p_shifted_holm"] == pytest.approx(0.06, abs=6e-4) and not r[a]["pass"]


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
