import json
import random
import unittest

from omega_collapse.eval.judge import (Excerpt, blind_excerpt, build_prompt, calibration_set, judge_pair,
                                       parse_verdict, plan_pairs, repeatability, weighted_kappa)
from omega_collapse.metrics.utterances import Utterance


def utts():
    return [Utterance(101, "Alice", "", "I think Bob is right about tides."),
            Utterance(101, "Bob", "", "Thanks Alice."),
            Utterance(110, "Carol", "", "Predict: tides lag the moon by 50 minutes."),
            Utterance(111, "Alice", "", "outside window")]


def reply(x, y, mi="X"):
    return json.dumps({"X": x, "Y": y, "more_interesting": mi})


S = lambda c, i, ideas: {"coherence": c, "interesting": i, "ideas": ideas}


class Blinding(unittest.TestCase):
    def test_names_and_arm_hidden(self):
        e = blind_excerpt(utts(), "D_s0", "D", 11)
        self.assertNotIn("Alice", e.text)
        self.assertNotIn("Bob", e.text)
        self.assertNotIn("Carol", e.text)
        self.assertIn("[Round 1] Speaker 1: I think Speaker 2 is right", e.text)
        self.assertIn("[Round 10] Speaker 3:", e.text)
        self.assertNotIn("outside window", e.text)
        p = build_prompt(e, e)
        for leak in ("D_s0", "arm", "Omega", "WMTM"):
            self.assertNotIn(leak, p)


class Parsing(unittest.TestCase):
    def test_ok_and_dedup(self):
        v = parse_verdict("sure: " + reply(S(4, 3, ["Tides lag", "tides lag!"]), S(2, 2, []), "tie"))
        self.assertEqual(v["X"]["ideas"], ["Tides lag"])
        self.assertEqual(v["more_interesting"], "tie")

    def test_refuses_bad(self):
        for bad in ("no json", reply(S(6, 3, []), S(2, 2, [])), reply(S(4, 3, "x"), S(2, 2, [])),
                    reply(S(4, 3, []), S(2, 2, []), "maybe"), reply(S(True, 3, []), S(2, 2, []))):
            with self.assertRaises((ValueError, json.JSONDecodeError)):
                parse_verdict(bad)


class PairJudging(unittest.TestCase):
    def test_both_orders_cancel_position(self):
        a = Excerpt("D_s0", "D", 11, "AAA")
        b = Excerpt("B_s0", "B", 11, "BBB")

        def llm(prompt):  # prefers whichever is shown as X, scores D text higher
            x_is_a = prompt.index("AAA") < prompt.index("BBB")
            sa, sb = S(5, 5, ["i1", "i2"]), S(3, 3, ["i1"])
            return reply(sa, sb) if x_is_a else reply(sb, sa)
        r = judge_pair(llm, a, b, random.Random(0))
        self.assertEqual(r["pref_a"], 0.5)        # pure position bias -> tie
        self.assertEqual(r["a"]["quality"], 5.0)
        self.assertEqual(r["b"]["ideas"], 1.0)
        self.assertEqual(r["calls"], 2)

    def test_retry_then_refuse(self):
        a, b = Excerpt("r1", "D", 11, "A"), Excerpt("r2", "B", 11, "B")
        with self.assertRaises(RuntimeError):
            judge_pair(lambda p: "garbage", a, b, random.Random(0))

    def test_plan_pairs(self):
        ex = [Excerpt(f"{a}{s}", a, w, "t") for a in "BDP" for s in (0, 1) for w in (11, 12)]
        pairs = plan_pairs(ex, "B")
        self.assertEqual(len(pairs), 8)
        self.assertTrue(all(y.arm == "B" and x.window == y.window for x, y in pairs))


class Calibration(unittest.TestCase):
    def test_kappa(self):
        self.assertAlmostEqual(weighted_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]), 1.0)
        self.assertLess(weighted_kappa([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]), 0)
        # reference values: sklearn cohen_kappa_score(weights="quadratic", labels=1..5)
        self.assertAlmostEqual(weighted_kappa([1, 2, 3, 3, 4], [1, 3, 3, 2, 5]), 0.7887323943661972, places=9)
        self.assertAlmostEqual(weighted_kappa([1, 2, 2, 5, 3, 4, 1], [2, 2, 3, 5, 3, 3, 1]), 0.8711656441717791, places=9)

    def test_calibration_set_blind_and_balanced(self):
        ex = [Excerpt(f"{a}{i}", a, 11, f"text {a}{i}") for a in "ABDP" for i in range(20)]
        sheet, key = calibration_set(ex, 50)
        self.assertEqual(len(sheet), 50)
        self.assertEqual(set(sheet[0]), {"item_id", "text", "coherence", "interesting", "ideas"})
        counts = {a: sum(k["arm"] == a for k in key) for a in "ABDP"}
        self.assertTrue(all(12 <= c <= 13 for c in counts.values()), counts)


if __name__ == "__main__":
    unittest.main()


class BlindingCase(unittest.TestCase):
    def test_lower_and_upper_case_names_replaced(self):
        u = [Utterance(101, "Ana", "", "ana said so, and ANA agrees; banana stays."),
             Utterance(101, "Bo", "", "ok")]
        e = blind_excerpt(u, "A_s0", "A", 11)
        self.assertNotRegex(e.text.lower(), r"\bana\b")
        self.assertIn("Speaker 1 said so, and Speaker 1 agrees; banana stays.", e.text)


class Repeatability(unittest.TestCase):
    def pairs(self):
        a = Excerpt("D_s0", "D", 11, "a text")
        b = Excerpt("B_s0", "B", 11, "b text")
        return [(a, b), (b, a)]

    def test_perfectly_stable_judge(self):
        llm = lambda p: reply(S(4, 3, ["x"]), S(2, 5, []), "Y")
        r = repeatability(llm, self.pairs(), repeats=3)
        self.assertEqual(r["calls"], 6)
        self.assertEqual(r["score_items"], 2 * 2 * 2 * 2)  # pairs x extra repeats x sides x criteria
        self.assertEqual(r["exact_agreement"], 1.0)
        self.assertEqual(r["preference_agreement"], 1.0)
        self.assertEqual(r["mean_abs_delta_quality"], 0.0)

    def test_noisy_judge_known_answer(self):
        # call 1: (4,3)/(2,5) X ; call 2: (5,3)/(2,3) Y -> per pair 4 items, 2 equal, 1 off by 1, 1 off by 2
        seq = iter([reply(S(4, 3, []), S(2, 5, []), "X"), reply(S(5, 3, []), S(2, 3, []), "Y")] * 2)
        r = repeatability(lambda p: next(seq), self.pairs(), repeats=2)
        self.assertEqual(r["exact_agreement"], 0.5)
        self.assertEqual(r["within1_agreement"], 0.75)
        self.assertEqual(r["preference_agreement"], 0.0)
        self.assertAlmostEqual(r["mean_abs_delta_quality"], 0.75)  # |3.5-4|=0.5, |3.5-2.5|=1.0
        self.assertLess(r["weighted_kappa"], 1.0)

    def test_refuses_single_repeat(self):
        with self.assertRaises(ValueError):
            repeatability(lambda p: "", self.pairs(), repeats=1)


class FamilyCheck(unittest.TestCase):
    def test_openai_family_refused(self):
        from omega_collapse.eval.judge_runs import same_family_as_agents as f
        for m in ("gpt-4o-mini", "gpt-4o", "gpt-5.1", "o3", "o4-mini", "openai/gpt-oss-120b", "azure/gpt-4o"):
            self.assertTrue(f(m), m)
        for m in ("deepseek/deepseek-v4-flash-0731", "qwen/qwen3.8-27b", "google/gemma-4-31b-it",
                  "claude-opus-4", "minimax/minimax-m3", "olmo-2"):
            self.assertFalse(f(m), m)
