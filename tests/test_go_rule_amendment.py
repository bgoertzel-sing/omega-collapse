"""Amendment 2026-12-14 (docs/PREREG.md): revised A0 gate (a2 + b3) next to the frozen gate, on the committed
400-round A0_s0/A0_s1 gpt-4o-mini curves (results/s1_oa_400/windows_400.json, text-embedding-3-large). $0."""
import json
import unittest
from pathlib import Path

from omega_collapse.eval.go_rule import A0Curve, RevisedA0Thresholds, RunSummary, decide, revised_a0_gate

ROOT = Path(__file__).resolve().parents[1]
W400 = ROOT / "results" / "s1_oa_400" / "windows_400.json"


def curves_and_summaries():
    d = json.loads(W400.read_text())
    curves, summ = [], []
    for name in ("A0_s0", "A0_s1"):
        r = d["runs"][name]
        seed = int(name.split("_s")[1])
        c = r["curve_within_first"]
        assert len(c) == 40 and r["n_rounds"] == 400, name   # structural check: 40 intervals of 10 rounds
        curves.append(A0Curve(seed, [(10 * i + 1, 10 * i + 10, v) for i, v in enumerate(c)]))
        w = r["windows"]["200"]      # the frozen gate's window: rounds 101-200
        summ.append(RunSummary("A0", seed, 0.0, w["within_first"], w["slope_per100"], 0.0, False, None, True))
    return curves, summ


class RevisedGate(unittest.TestCase):
    def test_frozen_stop_revised_pass_on_a0_s0_s1(self):
        curves, summ = curves_and_summaries()
        frozen = decide(summ, {})                 # pre-amendment call: frozen gate governs
        self.assertEqual(frozen.outcome, "STOP_HARNESS")
        self.assertEqual(frozen.gates["frozen_a0_gate_344c7ae"]["outcome"], "STOP_HARNESS")
        rv = revised_a0_gate(curves)
        print("\nrevised gate on A0_s0/s1:", json.dumps(rv))
        self.assertTrue(rv["a2_pooled_late_slope_ok"])
        self.assertTrue(rv["b3_all_interval_in_range"])
        self.assertTrue(rv["passed"])
        with self.assertRaises(ValueError):       # revised gate passes -> the other arms are required
            decide(summ, {}, a0_curves=curves)

    def test_both_gates_reported(self):
        curves, summ = curves_and_summaries()
        bad = [A0Curve(c.seed, [(a, b, v + (0.5 if c.seed == 0 else 0)) for a, b, v in c.rows]) for c in curves]
        d = decide(summ, {}, a0_curves=bad)       # b3 fails for s0 (+0.5) -> STOP_HARNESS under the revised gate
        self.assertEqual(d.outcome, "STOP_HARNESS")
        self.assertIn("frozen_a0_gate_344c7ae", d.gates)
        self.assertIn(RevisedA0Thresholds().name, d.gates)
        self.assertFalse(d.checks["revised_b3_all_interval_range"])
        self.assertTrue(d.checks["revised_a2_pooled_late_slope"])

    def test_a2_slope_fails(self):
        steep = [A0Curve(0, [(10 * i + 1, 10 * i + 10, 0.1 + 0.004 * i) for i in range(40)])]  # 0.04/100r
        self.assertFalse(revised_a0_gate(steep)["a2_pooled_late_slope_ok"])

    def test_refuses_short_curve(self):
        with self.assertRaises(ValueError):
            revised_a0_gate([A0Curve(0, [(10 * i + 1, 10 * i + 10, 0.1) for i in range(20)])])
        with self.assertRaises(ValueError):
            revised_a0_gate([])

    def test_thresholds_as_ordered(self):
        rt = RevisedA0Thresholds()
        self.assertEqual((rt.late_half, rt.max_abs_pooled_late_slope, rt.all_interval_range),
                         ((201, 400), 0.02, (0.05, 0.35)))


if __name__ == "__main__":
    unittest.main()
