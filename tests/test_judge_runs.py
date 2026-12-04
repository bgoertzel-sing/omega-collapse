import json
import tempfile
import unittest
from pathlib import Path

from omega_collapse.eval.canary import build_pilot
from omega_collapse.eval.judge_runs import judge_all, main, repeat_check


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


class RepeatCheck(unittest.TestCase):
    def test_repeat_check_writes_file_and_counts_calls(self):
        n = {"calls": 0}

        def llm(prompt):  # alternates "interesting" 3/4 between calls -> imperfect agreement
            n["calls"] += 1
            i = 3 + n["calls"] % 2
            side = {"coherence": 4, "interesting": i, "ideas": []}
            return json.dumps({"X": side, "Y": side, "more_interesting": "tie"})
        with tempfile.TemporaryDirectory() as d:
            runs = build_pilot(Path(d) / "runs", {"A0": .2, "A": .2, "B": .2, "P": .2, "D": .5}, 3.5)
            r = repeat_check(runs, llm, n_pairs=3, repeats=2)
            self.assertEqual(n["calls"], 6)
            self.assertEqual(r["pairs"], 3)
            self.assertLess(r["exact_agreement"], 1.0)
            self.assertEqual(r["within1_agreement"], 1.0)
            saved = json.loads((runs / "judge_repeatability.json").read_text())
            self.assertEqual(saved["score_items"], r["score_items"])

    def test_cli_refuses_openai_family(self):
        with tempfile.TemporaryDirectory() as d:
            for m in ("gpt-4o", "openai/gpt-oss-120b"):
                with self.assertRaises(SystemExit) as cm:
                    main(["--runs-dir", d, "--model", m])
                self.assertIn("OpenAI family", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
