"""Order Do 1 / Acceptance 1 for within-run, divergence and cross-run: our port must reproduce the CSV files the
paper's scripts wrote (run unchanged; tests/fixtures/ref_semantic/README.md) byte for byte, plus unit checks of the
parsing quirks and of the re-anchored late-window variant (not in the paper)."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omega_collapse.metrics import semantic as S  # noqa: E402
from omega_collapse.metrics.fake_embed import FakeEmbeddingsClient  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures" / "ref_semantic"


class TestMatchesPaperCode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = sorted((FX / "synth").glob("*.txt"))
        cls.texts = {f.name: f.read_text(encoding="utf-8", errors="ignore") for f in cls.files}

    def test_within_run_byte_identical(self):
        for f in self.files:
            w = S.within_run(self.texts[f.name], FakeEmbeddingsClient(), f.stem)
            tag = f"{f.stem}__%s_embedding_openai_w10_hop10.csv"
            self.assertEqual(S.to_csv_text(w["rows"]), (FX / "paper_out/within" / (tag % "win_centroid")).read_text())
            self.assertEqual(S.to_csv_text([w["summary"]]), (FX / "paper_out/within" / (tag % "summary")).read_text())

    def test_cross_run_byte_identical(self):
        x = S.cross_run(self.texts, FakeEmbeddingsClient())
        for rows, name in ((x["pairwise"], "pairwise_curves.csv"), (x["weighted_mean"], "weighted_mean_auxiliary.csv"),
                           (x["growth"], "perfile_vocab_growth.csv")):
            self.assertEqual(S.to_csv_text(rows), (FX / "paper_out/cross" / name).read_text(), name)


LOG = """
===== Round 1 order: ['A', 'B'] =====
[Round 1] (MAIN) A said: 'alpha beta'
    -> action_name=x
[Round 1] (MAIN) B said: 'gamma
delta'
===== Round 3 order: ['A', 'B'] =====
[Round 3] (MAIN) A said: ''
[Round 3] (MAIN) B said: "eps"
"""


class TestQuirks(unittest.TestCase):
    def test_two_parsers_differ_as_in_the_paper(self):
        self.assertEqual(S.parse_rounds_within(LOG), [(1, "alpha beta gamma delta"), (3, '"eps"')])
        self.assertEqual(S.parse_round_texts_cross(LOG), {1: "alpha beta\ngamma\ndelta", 3: "eps"})

    def test_windows(self):
        self.assertEqual(S.make_windows(25), [(0, 10), (10, 20), (20, 25)])            # keeps the short tail
        self.assertEqual(S.compute_windows_cross(25), [(1, 1, 10), (2, 11, 20), (3, 21, 25)])

    def test_divergence_reanchor_late_window(self):
        e = FakeEmbeddingsClient(dim=64)
        log = "".join(f"===== Round {r} order: ['A'] =====\n[Round {r}] (MAIN) A said: 'w{r // 10} w{r // 30} x'\n"
                      for r in range(1, 201))
        w = S.within_run(log, e)
        dv = S.divergence(w["rows"])
        self.assertTrue(math.isnan(dv[0]))
        self.assertAlmostEqual(dv[3], 1 - w["rows"][3]["sim_vs_prev"])
        ra = S.reanchored(w["vectors"], 2)
        self.assertAlmostEqual(ra[1], 0.0, places=6)                                  # interval 2 vs itself
        self.assertAlmostEqual(ra[0], 1 - w["rows"][1]["sim_vs_first"], places=6)     # symmetric with paper's col
        r1 = S.reanchored(w["vectors"], 1)
        np.testing.assert_allclose(r1, [1 - r["sim_vs_first"] for r in w["rows"]], atol=1e-6)
        late = S.late_window(w["rows"], ra)
        self.assertAlmostEqual(late, float(np.mean(ra[10:20])))                        # windows 11-20 = rounds 101-200
        self.assertEqual(len([r for r in w["rows"] if r["round_start"] >= 101]), 10)

    def test_csv_cells_like_pandas(self):
        self.assertEqual(S.to_csv_text([{"a": 1, "b": float("nan"), "c": 0.1, "d": "x,y", "e": True}]),
                         'a,b,c,d,e\n1,,0.1,"x,y",True\n')


if __name__ == "__main__":
    unittest.main()
