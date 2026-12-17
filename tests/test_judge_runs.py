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


    def test_skip_unusable_records_and_continues(self):
        good = json.dumps({"X": {"coherence": 4, "interesting": 3, "ideas": ["i"]},
                           "Y": {"coherence": 4, "interesting": 3, "ideas": ["i"]}, "more_interesting": "tie"})
        n = {"c": 0}
        def llm(prompt):
            n["c"] += 1
            if n["c"] == 1:
                raise RuntimeError("judge reply truncated twice (max_tokens 1, then 2)")
            return good
        with tempfile.TemporaryDirectory() as d:
            runs = build_pilot(Path(d) / "runs", {"A0": .2, "A": .2, "B": .2, "P": .2, "D": .5}, 0.0)
            for p in runs.glob("*/judge.json"):
                p.unlink()
            with self.assertRaises(RuntimeError):
                judge_all(runs, llm, n_windows=2)
            n["c"] = 0
            out = judge_all(runs, llm, n_windows=2, skip_unusable=True)
            sk = json.loads((runs / "judge_skipped.json").read_text())
            self.assertEqual(len(sk), 1)
            self.assertIn("truncated twice", sk[0]["error"])
            self.assertEqual(sum(v["n_judgments"] for k, v in out.items() if not k.startswith("B")), 6 * 2 - 1)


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


BEN = ("say something new and semantically or conceptually interesting, related to what has been said previously "
       "in the dialogue, and ideally with potential to stimulate others in the coversation so say their own new and "
       "interesting things.")


class PilotJudgeSettings(unittest.TestCase):          # S0d Do 2
    def test_ben_sentence_verbatim_in_criterion_and_prompt(self):
        from omega_collapse.eval import judge
        self.assertEqual(judge.INTERESTING_CRITERION, BEN)
        x = judge.Excerpt("r", "A", 1, "Speaker 1: hi")
        self.assertIn(BEN, judge.build_prompt(x, x))

    def test_pilot_judge_defaults(self):
        import inspect
        from omega_collapse.eval import judge_runs as jr
        self.assertEqual(jr.PILOT_JUDGE_MODEL, "deepseek/deepseek-v4-flash-0731")
        self.assertEqual(inspect.signature(jr.openai_compatible_llm).parameters["max_tokens"].default, 8000)
        self.assertFalse(jr.same_family_as_agents(jr.PILOT_JUDGE_MODEL))

    def _fake(self, finishes, seen):
        import io
        replies = iter(finishes)

        def urlopen(req, timeout=None):
            seen.append(json.loads(req.data)["max_tokens"])
            fin = next(replies)
            body = {"choices": [{"finish_reason": fin, "message": {"content": "{}" if fin == "stop" else "{\"X\""}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 2}}
            return io.BytesIO(json.dumps(body).encode())
        return urlopen

    def test_one_retry_on_truncation(self):
        import os
        from unittest import mock
        from omega_collapse.eval import judge_runs as jr
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"K": "x"}):
            log = Path(d) / "log.jsonl"
            seen = []
            with mock.patch.object(jr.urllib.request, "urlopen", self._fake(["length", "stop"], seen)):
                self.assertEqual(jr.openai_compatible_llm("http://h", "m", "K", log)("p"), "{}")
            self.assertEqual(len(seen), 2)
            self.assertEqual(json.loads(log.read_text().splitlines()[0])["finish"], "length")
            seen = []
            with mock.patch.object(jr.urllib.request, "urlopen", self._fake(["length", "length"], seen)):
                with self.assertRaises(RuntimeError):
                    jr.openai_compatible_llm("http://h", "m", "K", log)("p")
            self.assertEqual(len(seen), 2)                # exactly one retry, then refuse


if __name__ == "__main__":
    unittest.main()
