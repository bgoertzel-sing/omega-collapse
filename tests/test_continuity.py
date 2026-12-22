"""Continuity measure (T0): known-answer values, smooth drift -> no jumps, spliced runs -> jumps, and the CLI path
on constructed transcripts (lookup embedder: each utterance text maps to a constructed vector)."""
import json
from pathlib import Path

import numpy as np
import pytest

from omega_collapse.metrics import continuity as C
from omega_collapse.metrics.fake_embed import fake_embedding

D = 16


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def drift(n, plane, phase=0.0, speed=0.004, noise=0.02, seed=0):
    """n unit vectors rotating slowly in the plane spanned by basis vectors plane=(i, j), plus small noise."""
    rng = np.random.default_rng(seed)
    out = []
    for t in range(n):
        v = np.zeros(D)
        a = phase + speed * t
        v[plane[0]], v[plane[1]] = np.cos(a), np.sin(a)
        out.append(unit(v + noise * rng.standard_normal(D)))
    return np.vstack(out)


def rounds_for(n_rounds=200, per_round=3):
    return [r for r in range(1, n_rounds + 1) for _ in range(per_round)]


def test_known_answer_window_and_renormalised_mean():
    rng = np.random.default_rng(1)
    E = np.vstack([unit(rng.standard_normal(5)) for _ in range(12)])
    c = C.continuity_values(E)
    assert np.isnan(c[:9]).all()                          # fewer than 9 predecessors: undefined
    for t in range(9, 12):
        m = E[t - 9:t].sum(axis=0)                        # mean direction == sum direction
        assert c[t] == pytest.approx(float(E[t] @ m / np.linalg.norm(m)), abs=1e-12)
    # the window is exactly the 9 previous utterances: changing e_{t-10} leaves c_t unchanged
    E2 = E.copy(); E2[1] = unit(rng.standard_normal(5))
    assert C.continuity_values(E2)[11] == pytest.approx(c[11], abs=1e-15)
    E3 = E.copy(); E3[2] = unit(rng.standard_normal(5))
    assert C.continuity_values(E3)[11] != pytest.approx(c[11], abs=1e-9)


def test_late_rounds_only_and_turn_order():
    recs = [{"round": r, "turn": i, "text": f"u{i}"} for i, r in enumerate(rounds_for(200, 3))]
    t = C.turns_from_records(list(reversed(recs)))        # file order does not matter, turn order does
    assert t.turns == sorted(t.turns) and t.rounds == rounds_for(200, 3)
    m = C.late_mask(t.rounds)
    assert m.sum() == 300 and min(np.array(t.rounds)[m]) == 101 and max(np.array(t.rounds)[m]) == 200
    # whitespace normalised as for Vendi, empty texts dropped
    t2 = C.turns_from_records([{"round": 1, "turn": 0, "text": "  a \n b "}, {"round": 1, "turn": 1, "text": "  "}])
    assert t2.texts == ["a b"] and t2.turns == [0]
    with pytest.raises(ValueError):
        C.turns_from_records([{"round": 1, "turn": 0, "text": "a"}, {"round": 1, "turn": 0, "text": "b"}])
    with pytest.raises(ValueError):
        C.turns_from_records([{"round": 1, "text": "a"}])


def test_c_run_is_mean_over_late_rounds():
    R = rounds_for()
    E = drift(len(R), (0, 1), seed=3)
    E[:150] = drift(150, (2, 3), seed=4)                  # early rounds differ wildly; C_run must ignore their c_t
    res = C.score_runs([C.RunEmb("x", "A", "t", R, E)])
    c = C.continuity_values(E)
    assert res["runs"]["x"]["C_run"] == pytest.approx(float(np.mean(c[np.array(R) >= 101])), abs=1e-12)
    assert res["runs"]["x"]["J_run"] is None              # no other run of the arm: the null is undefined
    assert res["arms"]["A"]["J"] is None


def test_smooth_drift_gives_no_jumps():
    R = rounds_for()
    runs = [C.RunEmb("A_s0", "A", "t", R, drift(len(R), (0, 1), seed=1)),
            C.RunEmb("A_s1", "A", "t", R, drift(len(R), (2, 3), seed=2)),
            C.RunEmb("A_s2", "A", "t", R, drift(len(R), (0, 1), phase=1.5, seed=3))]
    res = C.score_runs(runs)
    for r in res["runs"].values():
        assert r["n_late"] == 300 and r["C_run"] > 0.95
        assert r["J_run"] == 0.0 and r["n_jumps"] == 0
    assert res["arms"]["A"]["J"] == 0.0


def test_spliced_runs_give_jumps():
    R = rounds_for()
    X = drift(len(R), (0, 1), seed=1)
    Y = drift(len(R), (4, 5), seed=2)
    cut = R.index(151)                                     # first utterance of round 151
    S = np.vstack([X[:cut], Y[cut:]])                      # run X up to round 150, run Y from round 151 on
    res = C.score_runs([C.RunEmb("X", "A", "t", R, X), C.RunEmb("Y", "A", "t", R, Y), C.RunEmb("S", "A", "t", R, S)])
    s = res["runs"]["S"]
    assert s["n_jumps"] >= 1 and s["J_run"] > 0
    # the jump is at the splice: recompute the jump flags and check the first utterance after the cut is one
    c = C.continuity_values(S)
    nvX, nvY = C.round_null_vectors(R, X), C.round_null_vectors(R, Y)
    n_cut = (float(S[cut] @ nvX[151]) + float(S[cut] @ nvY[151])) / 2
    assert c[cut] <= n_cut
    # the unspliced runs have no jumps against each other's smooth pasts except where S's splice feeds the null
    assert res["runs"]["X"]["n_jumps"] == 0
    # same arm only: putting S in another arm removes it from X's and Y's null and its own null becomes undefined
    res2 = C.score_runs([C.RunEmb("X", "A", "t", R, X), C.RunEmb("Y", "A", "t", R, Y), C.RunEmb("S", "B", "t", R, S)])
    assert res2["runs"]["S"]["J_run"] is None and res2["runs"]["X"]["null_runs"] == ["Y"]
    # same topic only
    res3 = C.score_runs([C.RunEmb("X", "A", "t", R, X), C.RunEmb("S", "A", "u", R, S)])
    assert res3["runs"]["S"]["J_run"] is None


def test_jump_null_uses_first_utterance_of_round_in_other_run():
    R = rounds_for()
    E = drift(len(R), (0, 1), seed=5)
    nv = C.round_null_vectors(R, E)
    i = R.index(120)
    assert np.allclose(nv[120], unit(E[i - 9:i].mean(axis=0)))
    assert nv[1] is None and nv[4] is not None              # round 4 starts at utterance 9: exactly 9 predecessors


def test_structural_refusals():
    R = rounds_for()
    E = drift(len(R), (0, 1))
    with pytest.raises(ValueError):                        # late round missing
        C.score_runs([C.RunEmb("x", "A", "t", [r for r in R if r != 150], E[:len(R) - 3])])
    with pytest.raises(ValueError):                        # embedding count mismatch
        C.score_runs([C.RunEmb("x", "A", "t", R, E[:-1])])


# ───────── CLI path (omega_collapse.eval.continuity_eval) on constructed transcripts ─────────
class LookupClient:
    """create(model, input) -> vectors: a constructed vector for texts 'utt <run> <i>', else the fake hashing embedder
    (window documents and topics, which only the validity scoring embeds)."""
    class _I:
        def __init__(self, e): self.embedding = e

    class _R:
        def __init__(self, d): self.data = d

    def __init__(self, table, dim):
        self.table, self.dim = table, dim

    def create(self, model=None, input=None, **kw):
        out = []
        for t in input:
            v = self.table.get(t)
            out.append(self._I(list(v) if v is not None else fake_embedding(t, self.dim)))
        return self._R(out)


def write_run(root: Path, name: str, arm: str, E, R, topic="Why is the sky blue?"):
    d = root / name
    d.mkdir(parents=True)
    recs = [{"run_id": name, "arm": arm, "round": r, "turn": i, "speaker": "XYZ"[i % 3],
             "text": f"utt {name} {i}", "move": None} for i, r in enumerate(R)]
    (d / "transcript.jsonl").write_text("".join(json.dumps(x) + "\n" for x in recs))
    (d / "gate.json").write_text(json.dumps({"seed": 0, "zero_embeddings": 0, "records_written": len(recs),
                                             "records_indexed": len(recs), "status": "ok", "rounds_done": 200,
                                             "rounds_target": 200}))
    (d / "flags.json").write_text(json.dumps({"arm": arm, "seed": 0, "topic": topic}))
    return {f"utt {name} {i}": E[i] for i in range(len(R))}


def test_cli_path_spliced_vs_smooth(tmp_path):
    from omega_collapse.metrics.embed import CachedEmbeddings
    from omega_collapse.eval import continuity_eval as S
    R = rounds_for()
    X = drift(len(R), (0, 1), seed=1)
    Y = drift(len(R), (4, 5), seed=2)
    cut = R.index(151)
    table = {}
    table.update(write_run(tmp_path / "res", "B_s0", "B", X, R))
    table.update(write_run(tmp_path / "res", "B_s1", "B", Y, R))
    table.update(write_run(tmp_path / "res", "B_s2", "B", np.vstack([X[:cut], Y[cut:]]), R))
    table.update(write_run(tmp_path / "res", "A_s0", "A", drift(len(R), (0, 1), seed=7), R))
    table.update(write_run(tmp_path / "res", "A_s1", "A", drift(len(R), (6, 7), seed=8), R))
    emb = CachedEmbeddings(LookupClient(table, D), tmp_path / "cache", dim=D, served_model="lookup")
    res = S.evaluate(tmp_path / "res", emb, mode="s2")
    for view in ("full", "equal_utterance"):
        b = res[view]
        assert not b["excluded"], b["excluded"]
        assert b["arms"]["A"]["J"] == 0.0
        assert b["runs"]["B_s2"]["n_jumps"] >= 1
        assert b["runs"]["B_s0"]["null_runs"] == ["B_s1", "B_s2"]
    # the values equal the core function on the same vectors (the CLI adds no transformation)
    core = C.score_runs([C.RunEmb("A_s0", "A", "Why is the sky blue?", R, drift(len(R), (0, 1), seed=7)),
                         C.RunEmb("A_s1", "A", "Why is the sky blue?", R, drift(len(R), (6, 7), seed=8))])
    assert res["full"]["runs"]["A_s0"]["C_run"] == pytest.approx(core["runs"]["A_s0"]["C_run"], abs=1e-6)
    assert set(res["inputs_sha256"]) >= {"A_s0/transcript.jsonl", "B_s2/gate.json"}
    txt = S.report(res)
    assert "B_s2" in txt and "equal_utterance" in txt
