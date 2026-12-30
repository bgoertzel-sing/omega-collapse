"""The page's measures against the paper's own files in vendor/, on made-up conversations (acceptance 4)."""
import importlib.util
import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

from omega_collapse.metrics.fake_embed import fake_embedding
from omega_collapse.metrics.semantic import cross_run
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient
from omega_collapse.eval.pipeline import render_paper_log
from omega_collapse.metrics.utterances import Utterance
from omega_collapse.paper_way import measures as M
from omega_collapse.paper_way.alltext import embed_all
from omega_collapse.paper_way.synth import conversation

V = Path(__file__).resolve().parents[1] / "vendor/semantic-collapse-replication/metrics"


def load(name):
    pytest.importorskip("pandas")
    pytest.importorskip("matplotlib").use("Agg")
    spec = importlib.util.spec_from_file_location("vendored_" + name, V / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def create(texts):
    return np.array([fake_embedding(t, 256) for t in texts])


def test_vendi_per_utterance():
    p = load("compute_embedding_diversity_vendi")
    recs = conversation("drifts", 4, rounds=60)
    E = create([r["text"] for r in recs])
    rng = np.random.default_rng(p.RAREFACTION_RANDOM_SEED)
    want = [p.compute_rarefied_metrics(E[ix], 30, 200, rng)[0]["mean_S_eff"] for ix in M.by_window(recs).values()]
    assert M.vendi(recs, E, "x") == pytest.approx(want, abs=1e-9)


def test_vocabulary_growth():
    p = load("compute_lexical_diversity")
    recs = conversation("narrows", 4)
    per_round = {}
    for r in recs:
        per_round.setdefault(r["round"], []).extend(p.tokenise(r["text"]))
    want = p.build_curve(p.rounds_to_windows(per_round, 10, 10))[1]
    assert M.words_measures(recs)["vocabulary"] == want


def test_cross_run_distance():
    """cross_run in semantic.py is byte-identical to the paper's script (test_semantic.py)."""
    runs = {f"{s}.txt": conversation("varied", s, rounds=60) for s in (1, 2, 3)}
    logs = {n: render_paper_log([Utterance(r["round"], r["speaker"], "B", r["text"]) for r in recs], range(1, 61))
            for n, recs in runs.items()}
    rows = [r for r in cross_run(logs, FakeEmbeddingsClient())["pairwise"] if r["metric"] == "embed_cosine"]
    want = [1 - np.mean([r["value"] for r in rows if r["window_id"] == w]) for w in range(1, 7)]
    W = {n: embed_all(lambda ts: [fake_embedding(t) for t in ts], M.window_texts(r), lambda ts: [1 if len(ts) == 1 else 0
         for _ in ts]) for n, r in runs.items()}
    assert len(list(itertools.combinations(W, 2))) == 3 and M.cross_run(W) == pytest.approx(want, abs=1e-5)
