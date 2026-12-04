import math
import unittest

import numpy as np

from omega_collapse.metrics.lexical import (cumulative_types, lexical_plateau, new_types,
                                            ngram_repetition_rate, tokenise, tokens_by_window)
from omega_collapse.metrics.utterances import parse_utterances
from omega_collapse.metrics.vendi import rarefied_vendi, vendi_by_interval


class VendiKnownAnswers(unittest.TestCase):
    def test_orthogonal_is_one(self):
        s, qc = rarefied_vendi(np.eye(40, 64))
        self.assertAlmostEqual(s["mean_norm_vendi"], 1.0, places=6)
        self.assertTrue(qc["norm_vendi_range_ok"])

    def test_identical_is_one_over_m(self):
        s, _ = rarefied_vendi(np.ones((40, 8)))
        self.assertAlmostEqual(s["mean_norm_vendi"], 1 / 30, places=6)

    def test_two_clusters(self):
        x = np.vstack([np.tile([1, 0, 0], (15, 1)), np.tile([0, 1, 0], (15, 1))]).astype(float)
        s, _ = rarefied_vendi(x)  # n == m: deterministic, two equal eigenvalues
        self.assertAlmostEqual(s["mean_S_eff"], 2.0, places=6)

    def test_refuses_small_window(self):
        with self.assertRaises(ValueError):
            vendi_by_interval([("r1", [1] * 10, np.eye(10, 16))])

    def test_interval_rows_and_determinism(self):
        g = np.random.default_rng(1)
        e = g.normal(size=(70, 16))
        wins = [1] * 35 + [2] * 35
        a = vendi_by_interval([("r1", wins, e)])
        b = vendi_by_interval([("r1", wins, e)])
        self.assertEqual([r["window_id"] for r in a], [1, 2])
        self.assertEqual(a, b)


class LexicalKnownAnswers(unittest.TestCase):
    def test_tokenise(self):
        self.assertEqual(tokenise("The Caf\u00e9-owner IS a x"), ["cafe", "owner"])

    def test_curve_and_repetition(self):
        tb = {1: "alpha beta gamma delta".split(), 2: "alpha beta gamma delta eps".split(),
              3: "alpha beta gamma delta".split()}
        self.assertEqual(cumulative_types(tb), ([1, 2, 3], [4, 5, 5]))
        self.assertEqual(ngram_repetition_rate(tb), {1: 0.0, 2: 0.5, 3: 1.0})

    def test_windows_by_round(self):
        tb = tokens_by_window([(1, "one two"), (10, "three"), (11, "four")])
        self.assertEqual(tb, {1: ["one", "two", "three"], 2: ["four"]})

    def test_plateau(self):
        self.assertTrue(lexical_plateau([100, 150, 200, 201, 201, 201])["plateau"])
        self.assertFalse(lexical_plateau([100, 150, 200, 240, 280, 320])["plateau"])
        self.assertEqual(new_types([3, 5, 9]), [3, 2, 4])


class ParserKnownAnswers(unittest.TestCase):
    def test_parse(self):
        log = ("===== Round 1 order: ['A', 'B'] =====\n"
               "[Round 1] (MAIN) Alice said: 'I walk north.\n"
               "Then I sing.'\n"
               "  -> action_name: walk\n"
               "[Round 1] (REFEREE) referee said: '{\"x\": 1}'\n"
               "[Round 2] (REACT) Bob said: 'Hello'\n")
        utts, rounds = parse_utterances(log)
        self.assertEqual(rounds, [1, 2])
        self.assertEqual([(u.round_id, u.speaker, u.text) for u in utts],
                         [(1, "Alice", "I walk north. Then I sing."), (2, "Bob", "Hello")])


class JsonlReader(unittest.TestCase):
    def test_jsonl(self):
        import json, os, tempfile
        from omega_collapse.metrics.utterances import read_transcript_jsonl
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "transcript.jsonl")
            with open(p, "w") as fh:
                for r, sp, t in ((1, "Ana", "Hi  there"), (1, "Bo", ""), (2, "Cy", "x")):
                    fh.write(json.dumps({"run_id": "r", "arm": "B", "round": r, "turn": 0,
                                         "speaker": sp, "text": t, "move": None}) + "\n")
            utts, rounds = read_transcript_jsonl(p)
            self.assertEqual(rounds, [1, 2])
            self.assertEqual([u.text for u in utts], ["Hi there", "x"])


if __name__ == "__main__":
    unittest.main()
