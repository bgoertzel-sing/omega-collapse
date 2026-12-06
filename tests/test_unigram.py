import math
import unittest

import numpy as np

from omega_collapse.metrics import unigram


class Unigram(unittest.TestCase):
    def test_closed_forms(self):
        p = np.array([0.5, 0.5])
        self.assertAlmostEqual(unigram.expected_cumulative_vocabulary(p, 1), 1.0)
        self.assertAlmostEqual(unigram.expected_cumulative_vocabulary(p, 2), 1.5)  # 2 * (1 - 0.25)
        self.assertEqual(unigram.expected_cumulative_vocabulary(p, 0), 0.0)
        self.assertAlmostEqual(unigram.expected_new_types(p, 1, 1), 0.5)  # 2 * 0.5 * 0.5
        with self.assertRaises(ValueError):
            unigram.expected_new_types(p, -1, 1)

    def test_run_rows_and_segments(self):
        tb = {1: ["a", "b"], 2: ["a", "a"], 11: ["c", "a"]}
        rows, s = unigram.unigram_reference(tb, "r")
        self.assertEqual([r["observed_new_unique_unigrams"] for r in rows], [2, 0, 1])
        self.assertEqual(rows[-1]["observed_cumulative_unique_unigrams"], 3)
        self.assertEqual(s["vocabulary_size"], 3)
        self.assertAlmostEqual(s["late_11_20_observed_rate_per_100"], 50.0)
        # the expected cumulative over the whole stream: sum_v 1-(1-p_v)^6, p = (4,1,1)/6
        e = sum(1 - (1 - q) ** 6 for q in (4 / 6, 1 / 6, 1 / 6))
        self.assertAlmostEqual(rows[-1]["unigram_expected_cumulative_unique_unigrams"], e)

    def test_refuses_empty(self):
        with self.assertRaises(ValueError):
            unigram.unigram_reference({1: []}, "r")
