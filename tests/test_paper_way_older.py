"""The companion sets with the older mechanism must not move anything in the reviewed sets (page, section 11)."""
import json

import pytest
from test_paper_way_analysis import encode

from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient
from omega_collapse.paper_way import analysis
from omega_collapse.paper_way.synth import conversation
from tools.paper_way import run


def made_up_tree(root):
    """Made-up conversations at every place of the seven sets and the companion sets."""
    places = {p for _, d in run.SETS.values() for p in d.values()} | {p for c in run.COMPANIONS.values() for p in c[2].values()}
    for i, p in enumerate(sorted(places)):
        recs = conversation(("varied", "drifts", "narrows")[i % 3], 500 + i, 400 if "400" in p or "a0_seed2" in p else 200)
        (root / p).mkdir(parents=True)
        (root / p / "transcript.jsonl").write_text("".join(json.dumps({**r, "arm": "x"}) + "\n" for r in recs))
    (root / run.DT / "decision.json").write_text(json.dumps({q: {"equal": {"difference": 0.0}} for q in ("Q1", "Q2")}))


@pytest.fixture
def quick(monkeypatch):
    """Leaves k, T, the reference and all labels real; skips the slow measures that enter none of them."""
    monkeypatch.setattr(run, "SETS", {n: (r, {k: p.replace(".tar.xz", "") for k, p in d.items()})
                                      for n, (r, d) in run.SETS.items()})
    monkeypatch.setattr(analysis, "equal_token_vendi", lambda *a: {})
    monkeypatch.setattr(analysis.M, "nearest_earlier", lambda recs, E: {})
    monkeypatch.setattr(analysis.M, "uptake", lambda recs: {})
    monkeypatch.setattr(run, "main_score_all_text", lambda *a: {f"{x}_s{s}": s / 9 for x in ("B", "R", "D2") for s in range(3)})
    monkeypatch.setattr(run, "load_counter", lambda t: lambda ts: [len(x.split()) for x in ts])
    monkeypatch.setattr(run, "load_encoder", lambda t: encode)


def go(root, out, cache):
    args = ["--real-runs", "--root", str(root), "--tokenizer", "t", "--cache-dir", str(cache), "--out", str(out)]
    assert run.main(args, client=FakeEmbeddingsClient(run.SCORING_DIM)) == 0


def files(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in d.rglob("*") if p.is_file()}


def test_reviewed_sets_are_the_same_with_and_without_the_companions(tmp_path, quick, monkeypatch):
    made_up_tree(tmp_path / "root")
    go(tmp_path / "root", tmp_path / "with", tmp_path / "c1")
    with monkeypatch.context() as m:
        m.setattr(run, "older_mechanism", lambda *a: None)
        go(tmp_path / "root", tmp_path / "without", tmp_path / "c2")
    a, b = files(tmp_path / "with"), files(tmp_path / "without")
    extra = set(a) - set(b)
    assert len(run.SETS) == 7 and extra and all(x.startswith(run.OLDER + "/") for x in extra)
    for name in run.SETS:           # k, T, reference and labels named one by one, then every file whole
        x, y = (json.loads(f[f"{name}/result.json"]) for f in (a, b))
        for view in x["views"]:
            for key in ("messages_per_interval", "fewest_words_in_an_interval", "reference_vendi", "runs", "contrasts"):
                assert x["views"][view][key] == y["views"][view][key]
        assert x["question_A"] == y["question_A"] and x["question_B"] == y["question_B"]
    assert {k: v for k, v in a.items() if k in b} == b
    answers = json.loads(a["answers.json"])
    assert set(answers) == set(run.SETS)
    older = json.loads(a[run.OLDER + "/labels_older_mechanism.json"])
    for name, (arm, _, _) in run.COMPANIONS.items():
        assert older[name]["note"] == run.OLDER_NOTE and not older[name]["runs_left_out"]
        assert set(older[name]["contrasts"]) == {f"{arm}-{x}" for x in "ABP"}
        assert {n.split("_")[0] for n in older[name]["runs"]} == {arm}
        res = json.loads(a[f"{run.OLDER}/{name}/result.json"])
        assert "question_A" not in res and "question_B" not in res
        for f in ("runs", "curves", "contrasts", "regression"):
            rows = a[f"{run.OLDER}/{name}/{f}.csv"].decode().splitlines()
            assert rows[0].endswith("remark") and all("older mechanism" in r for r in rows[1:])


def test_a_run_that_cannot_be_used_is_listed_not_replaced(tmp_path):
    root = tmp_path
    good = conversation("varied", 1)
    places = {"D_s0": "a/D_s0", "D_s1": "a/D_s1", "D_s2": "a/D_s2"}
    first = [r for r in good if r["round"] <= 10]
    extra = [r for i, r in enumerate(first) if i and first[i - 1]["round"] == r["round"]]     # not a round's first message
    drop = {id(r) for r in extra[:len(first) - 29]}                                            # 29 left, no round empty
    thin = [r for r in good if id(r) not in drop]
    for p, recs in (("a/D_s0", good), ("a/D_s1", thin)):
        (root / p).mkdir(parents=True)
        (root / p / "transcript.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    runs, left_out = run.companion_runs(root, "deepseek_arms", places)
    assert set(runs) == {"D_s0"}
    assert "29 messages, under 30" in left_out["D_s1"] and "FileNotFoundError" in left_out["D_s2"] and "A_s0" in left_out


def test_companion_places():
    assert {p for c in run.COMPANIONS.values() for p in c[2].values()} == {
        "results/s1_ds/transcripts/D_s0", "results/s1_ds/transcripts/D_s1", "results/s1_ds/transcripts/D_s2",
        "results/s1_oa_arms/runs/Dthin_s0", "results/s1_oa_arms/runs/Dthin_s1", "results/s1_seed2/runs/Dthin_s2"}
    assert all((run.Path(__file__).parents[1] / p / "transcript.jsonl").is_file()
               for c in run.COMPANIONS.values() for p in c[2].values())
