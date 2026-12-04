import math
import unittest

from omega_collapse.metrics.stats import arm_regression, holm_adjust, t_two_sided_p


class StatsKnownAnswers(unittest.TestCase):
    def test_t_pvalues(self):
        # textbook values: t(10)=2.228 -> p=0.05 ; t(1)=1 -> 0.5 ; t(30)=0 -> 1
        self.assertAlmostEqual(t_two_sided_p(2.228138852, 10), 0.05, places=6)
        self.assertAlmostEqual(t_two_sided_p(1.0, 1), 0.5, places=9)
        self.assertAlmostEqual(t_two_sided_p(0.0, 30), 1.0, places=9)

    def test_holm(self):
        self.assertEqual(holm_adjust([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
        out = holm_adjust([0.5, float("nan")])
        self.assertEqual(out[0], 0.5)
        self.assertTrue(math.isnan(out[1]))

    def test_recovers_arm_effect(self):
        rows = []
        for arm, eff in (("B", 0.0), ("D", 0.05)):
            for s, off in enumerate((-0.01, 0.01, 0.0)):
                for w in range(11, 21):
                    rows.append({"arm": arm, "run_id": f"{arm}{s}", "window": w,
                                 "y": 0.3 + eff + off + 0.001 * w})
        (r,) = arm_regression(rows, "B")
        self.assertEqual(r["arm"], "D")
        self.assertAlmostEqual(r["coef"], 0.05, places=9)
        self.assertEqual(r["n_clusters"], 6)
        self.assertEqual(r["df"], 5)

    def test_refuses_missing_ref(self):
        with self.assertRaises(ValueError):
            arm_regression([{"arm": "D", "run_id": "a", "window": 1, "y": 0.1}], "B")


if __name__ == "__main__":
    unittest.main()
