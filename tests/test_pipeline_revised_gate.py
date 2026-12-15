"""Amendment 2026-12-14: the standard evaluator (pipeline) applies and reports the revised A0 gate."""
import unittest

from omega_collapse.eval.go_rule import decide, revised_a0_gate
from omega_collapse.eval.pipeline import a0_curves


def _rows(level, slope_per100):
    return [(10 * i + 1, 10 * i + 10, 0.0 if i == 0 else level + slope_per100 * (10 * i + 5.5 - 300) / 100.0)
            for i in range(40)]


class TestPipelineRevisedGate(unittest.TestCase):
    def test_curves_from_scored(self):
        scored = [{"run_id": "A0_s0", "arm": "A0", "seed": 0, "_a0_rows": _rows(0.2, 0.0)},
                  {"run_id": "A_s0", "arm": "A", "seed": 0, "_a0_rows": _rows(0.2, 0.0)}]
        c = a0_curves(scored)
        self.assertEqual([x.seed for x in c], [0])
        self.assertEqual(len(c[0].rows), 40)
        self.assertTrue(revised_a0_gate(c)["passed"])

    def test_a0_without_curve_refused(self):
        with self.assertRaises(ValueError):
            a0_curves([{"run_id": "A0_s0", "arm": "A0", "seed": 0, "_a0_rows": []}])

    def test_pipeline_calls_decide_with_curves(self):
        import inspect
        from omega_collapse.eval import pipeline
        src = inspect.getsource(pipeline.main)
        self.assertIn("a0_curves=a0_curves(scored)", src)
        self.assertIn('"gates": d.gates', src)


if __name__ == "__main__":
    unittest.main()
