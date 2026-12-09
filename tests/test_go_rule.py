import unittest

from omega_collapse.eval.go_rule import RunSummary, decide


def pilot(a=0.10, b=0.12, p=0.12, d=0.17, d_seed1=None, a0_first=0.14, a0_slope=0.001,
          vendi=None, plateau=False, judge=None, zero_ok=True):
    vendi = vendi or {"A": 0.3, "B": 0.3, "P": 0.3, "D": 0.35}
    judge = judge or {"B": 3.5, "D": 3.4}
    runs = [RunSummary("A0", 0, 0.12, a0_first, a0_slope, 0.3, False, None, zero_ok)]
    for arm, v in (("A", a), ("B", b), ("P", p), ("D", d)):
        for s in (0, 1):
            vv = d_seed1 if (arm == "D" and s == 1 and d_seed1 is not None) else v
            runs.append(RunSummary(arm, s, vv, vv + 0.02, 0.0, vendi[arm], plateau and arm == "D",
                                   judge.get(arm, 3.0), True))
    return runs


CROSS = {"A": 0.2, "B": 0.25, "P": 0.24, "D": 0.3}


class GoRule(unittest.TestCase):
    def test_go(self):
        dec = decide(pilot(), CROSS)
        self.assertEqual(dec.outcome, "GO", dec.reasons)

    def test_margin_must_hold_in_both_seeds(self):
        # seeds differ by 0.025 (< 0.03, no third seed); seed 1 misses the margin -> NO_GO.
        # (S0d: was d_seed1=0.14, which differs by 0.03 and now triggers the pre-registered third seed.)
        self.assertEqual(decide(pilot(d_seed1=0.145), CROSS).outcome, "NO_GO")

    def test_seed_rule_third_seed(self):   # S0d / PREREG.md: seeds differ by >= 0.03 on the GO metric -> 3rd seed
        dec = decide(pilot(d_seed1=0.14), CROSS)            # margins +0.05 / +0.02
        self.assertEqual(dec.outcome, "RUN_THIRD_SEED", dec.reasons)
        self.assertFalse(dec.checks["seeds_agree"])
        self.assertEqual(decide(pilot(d_seed1=0.20), CROSS).outcome, "RUN_THIRD_SEED")   # also when both pass
        third = [RunSummary(r.arm, 2, r.within_late_reanchored, r.within_late_first, r.late_slope_per100,
                            r.vendi_late, r.lexical_plateau, r.judge_quality, r.zero_embedding_ok)
                 for r in pilot() if r.arm != "A0" and r.seed == 0]
        self.assertEqual(decide(pilot(d_seed1=0.20) + third, CROSS).outcome, "GO")   # with 3 seeds it decides
        self.assertTrue(decide(pilot(d_seed1=0.165), CROSS).checks["seeds_agree"])    # 0.005 apart: no 3rd seed

    def test_prereg_md_matches_code(self):   # docs/PREREG.md is the frozen copy of Thresholds
        import re
        from pathlib import Path
        from omega_collapse.eval.go_rule import Thresholds
        md = (Path(__file__).resolve().parents[1] / "docs" / "PREREG.md").read_text()
        frozen = dict(re.findall(r"^\| `(\w+)` \| `([^`]+)` \|", md, re.M))
        th = Thresholds()
        want = {k: repr(getattr(th, k)) for k in th.__dataclass_fields__}
        self.assertEqual(frozen, want)

    def test_d_equals_p(self):
        self.assertEqual(decide(pilot(d=0.13), CROSS).outcome, "NO_GO_D_EQUALS_P")

    def test_gate_zero_embeddings(self):
        self.assertEqual(decide(pilot(zero_ok=False), CROSS).outcome, "STOP_HARNESS")

    def test_gate_a0_not_collapsing(self):
        self.assertEqual(decide(pilot(a0_slope=0.05), CROSS).outcome, "STOP_HARNESS")
        self.assertEqual(decide(pilot(a0_first=0.40), CROSS).outcome, "STOP_HARNESS")

    def test_transfer(self):
        self.assertEqual(decide(pilot(a=0.05, b=0.12), CROSS).outcome, "RESCOPE_TRANSFER")

    def test_p_far_above_b(self):
        self.assertEqual(decide(pilot(p=0.16, d=0.25), CROSS).outcome, "RESCOPE_P")

    def test_guards(self):
        self.assertEqual(decide(pilot(plateau=True), CROSS).outcome, "NO_GO")
        self.assertEqual(decide(pilot(judge={"B": 3.5, "D": 3.0}), CROSS).outcome, "NO_GO")
        self.assertEqual(decide(pilot(), dict(CROSS, D=0.2)).outcome, "NO_GO")
        self.assertEqual(decide(pilot(vendi={"A": .3, "B": .4, "P": .3, "D": .35}), CROSS).outcome, "NO_GO")

    def test_missing_judge_blocks_go(self):
        runs = pilot()
        for r in runs:
            r.judge_quality = None
        self.assertEqual(decide(runs, CROSS).outcome, "NO_GO")

    def test_gate_first_a0_only(self):   # gate-only run: A0 alone can stop the pipeline
        a0 = [r for r in pilot(a0_slope=0.05) if r.arm == "A0"]
        d = decide(a0, {})
        self.assertEqual(d.outcome, "STOP_HARNESS")
        self.assertFalse(d.checks["a0_plateau"])
        with self.assertRaises(ValueError):   # gate passes -> the other arms are still required
            decide([r for r in pilot() if r.arm == "A0"], {})
        with self.assertRaises(ValueError):
            decide([r for r in pilot() if r.arm != "A0"], CROSS)

    def test_missing_arm_refused(self):
        with self.assertRaises(ValueError):
            decide([r for r in pilot() if r.arm != "P"], CROSS)


if __name__ == "__main__":
    unittest.main()
