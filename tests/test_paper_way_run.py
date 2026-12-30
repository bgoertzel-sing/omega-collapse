import hashlib
import json
import subprocess
import tarfile
from pathlib import Path

import numpy as np
import pytest

from omega_collapse.eval import pipeline
from omega_collapse.metrics import semantic
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient, fake_embedding
from omega_collapse.metrics.utterances import read_transcript_jsonl
from omega_collapse.paper_way import measures as M
from omega_collapse.paper_way.alltext import batches, embed_all, pieces
from omega_collapse.paper_way.synth import conversation
from tools.paper_way import run

ROOT = Path(__file__).resolve().parents[1]


def create(texts):
    return np.array([fake_embedding(t) for t in texts])


def one_piece(texts):
    return [1 if len(texts) == 1 else 0 for _ in texts]


def write(d, recs):
    d.mkdir(parents=True)
    (d / "transcript.jsonl").write_text("".join(json.dumps({**r, "arm": "B"}) + "\n" for r in recs))
    return d


def test_distances_match_the_paper_port_when_nothing_is_cut(tmp_path):
    """semantic.py is byte-identical to the paper's scripts (test_semantic.py); ours must agree with it."""
    logs, W = {}, {}
    for s in (1, 2):
        recs = conversation("drifts", s)
        utts, rounds = read_transcript_jsonl(write(tmp_path / str(s), recs) / "transcript.jsonl")
        logs[f"{s}.txt"] = pipeline.render_paper_log(utts, rounds)
        W[f"{s}.txt"] = embed_all(create, M.window_texts(recs), one_piece)
        want = semantic.within_run(logs[f"{s}.txt"], FakeEmbeddingsClient())["rows"]
        got = M.distances(W[f"{s}.txt"])
        assert got["to_first"] == pytest.approx([1 - r["sim_vs_first"] for r in want], abs=1e-5)
        assert got["to_previous"][1:] == pytest.approx([1 - r["sim_vs_prev"] for r in want[1:]], abs=1e-5)


def test_main_score_equals_the_direct_test_score_when_nothing_is_cut(tmp_path):
    runs = {f"B_s{s}": conversation("varied", s) for s in (1, 2)}
    dirs = [write(tmp_path / n, r) for n, r in runs.items()]
    k = run.s2_eval.equal_k(dirs)
    want = {d.name: pipeline.score_run(run.s2_eval.write_equalized(d, tmp_path / "eq", k), FakeEmbeddingsClient())
            ["within_late_reanchored"] for d in dirs}
    got = run.main_score_all_text(runs, create, one_piece)
    assert got == pytest.approx(want, abs=1e-5)


def test_pieces_cover_everything_and_stay_under_the_limit():
    count = lambda ts: [len(t) for t in ts]
    text = "ab cde\n\nf " * 30 + "x" * 55 + " end "
    p = pieces(text, count, 20)
    assert "".join(t for t, _ in p) == text and max(n for _, n in p) <= 20


def test_listed_runs_are_committed_and_allowed():
    files = set(subprocess.run(["git", "ls-files", "results"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n"))
    if len(files) < 2:
        pytest.skip("not a git checkout")
    for _, places in run.SETS.values():
        for name, p in places.items():
            assert (p if p.endswith(".xz") else p + "/transcript.jsonl") in files
            assert name.split("_")[0] in ("A0", "A", "B", "P", "R", "D2")
    assert sum(len(x[1]) for n, x in run.SETS.items() if not n.endswith("to_400")) == 49


def test_archive_checksum_is_checked(tmp_path):
    src = write(tmp_path / "B_s1", conversation("varied", 1))
    (tmp_path / "r/archives").mkdir(parents=True)
    f = tmp_path / "r/archives/B_s1.tar.xz"
    with tarfile.open(f, "w:xz") as t:
        t.add(src, "B_s1")
    sums = tmp_path / "r/SHA256SUMS"
    sums.write_text(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  ./archives/B_s1.tar.xz\n")
    assert len(run.read_run(tmp_path, "r/archives/B_s1.tar.xz")) == len(conversation("varied", 1))
    sums.write_text(f"{'0' * 64}  ./archives/B_s1.tar.xz\n")
    with pytest.raises(ValueError):
        run.read_run(tmp_path, "r/archives/B_s1.tar.xz")


def test_a_mode_must_be_chosen_and_output_never_overwritten(tmp_path):
    base = ["--tokenizer", "t", "--cache-dir", "c", "--out", str(tmp_path)]
    for extra in ([], ["--synthetic"]):
        with pytest.raises(SystemExit):
            run.main(base + extra)


def test_rate_limit_is_waited_out():
    import httpx
    from openai import RateLimitError
    err = RateLimitError("slow down", response=httpx.Response(429, request=httpx.Request("POST", "http://x")), body=None)

    class Busy:
        left = 2

        def create(self, **kw):
            self.left -= 1
            if self.left >= 0:
                raise err
            return "ok"

    slept = []
    assert run.Patient(Busy(), sleep=slept.append).create(input=["a"]) == "ok" and slept == [5, 10]


def test_batches_cover_all_within_limits():
    sizes = [16] * 700 + [480] * 90 + [16] * 3
    b = batches(sizes)
    assert [i for x, y in b for i in range(x, y)] == list(range(len(sizes)))
    assert all(y - x <= 256 and sum(sizes[x:y]) <= 19000 for x, y in b) and batches([]) == []
