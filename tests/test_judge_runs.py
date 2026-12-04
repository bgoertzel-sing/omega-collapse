import json
import tempfile
import unittest
from pathlib import Path

from omega_collapse.eval.canary import build_pilot
from omega_collapse.eval.judge_runs import judge_all


class JudgeRuns(unittest.TestCase):
    def test_mock_judge_writes_files_and_prefers_novel_text(self):
        def llm(prompt):  # score by number of distinct words per excerpt: D (novel) > B
            x = prompt.split("=== Excerpt X ===")[1].split("=== Excerpt Y ===")[0]
            y = prompt.split("=== Excerpt Y ===")[1]
            sx, sy = (min(5, max(1, len(set(t.split())) // 60)) for t in (x, y))
            side = lambda s: {"coherence": 4, "interesting": s, "ideas": ["i"] * s}
            return json.dumps({"X": side(sx), "Y": side(sy), "more_interesting": "X" if sx > sy else "Y" if sy > sx else "tie"})
        with tempfile.TemporaryDirectory() as d:
            runs = build_pilot(Path(d) / "runs", {"A0": .2, "A": .2, "B": .2, "P": .2, "D": .5}, 0.0)
            for p in runs.glob("*/judge.json"):
                p.unlink()
            out = judge_all(runs, llm, n_windows=2)
            self.assertNotIn("A0_s0", out)
            self.assertEqual(set(out), {"A_s0", "A_s1", "B_s0", "B_s1", "P_s0", "P_s1", "D_s0", "D_s1"})
            self.assertGreater(out["D_s0"]["quality"], out["B_s0"]["quality"])
            self.assertTrue((runs / "D_s0" / "judge.json").exists())
            self.assertEqual(out["D_s0"]["n_judgments"], 2)  # 2 windows (each averaged over both orders)


if __name__ == "__main__":
    unittest.main()
