import json
import tempfile
import unittest
from pathlib import Path

from omega_collapse.eval.pipeline import gate_ok, render_paper_log
from omega_collapse.metrics import semantic
from omega_collapse.metrics.utterances import Utterance, parse_utterances


class Render(unittest.TestCase):
    def test_roundtrip_through_paper_parsers(self):
        utts = [Utterance(1, "Ana", "B", "I go north."), Utterance(1, "Bo", "B", "I follow Ana's path"),
                Utterance(2, "Cy", "B", "It's 'quoted' text")]
        log = render_paper_log(utts, [1, 2])
        back, rounds = parse_utterances(log)
        self.assertEqual(rounds, [1, 2])
        self.assertEqual([(u.round_id, u.speaker, u.text) for u in back],
                         [(u.round_id, u.speaker, u.text) for u in utts])
        within = dict(semantic.parse_rounds_within(log))
        self.assertEqual(within[1], "I go north. I follow Ana's path")
        cross = semantic.parse_round_texts_cross(log)
        self.assertEqual(cross[2], "It's 'quoted' text")

    def test_empty_round_kept(self):
        log = render_paper_log([Utterance(2, "A", "", "x")], [1, 2])
        self.assertIn("===== Round 1 order: [] =====", log)


class Gate(unittest.TestCase):
    def test_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            self.assertEqual(gate_ok(p), (False, "no gate.json"))
            (p / "gate.json").write_text(json.dumps({"seed": 0, "zero_embeddings": 0, "records_written": 5, "records_indexed": 5}))
            self.assertTrue(gate_ok(p)[0])
            (p / "gate.json").write_text(json.dumps({"seed": 0, "zero_embeddings": 2, "records_written": 5, "records_indexed": 5}))
            self.assertFalse(gate_ok(p)[0])
            (p / "gate.json").write_text(json.dumps({"seed": 0, "zero_embeddings": 0, "records_written": 5, "records_indexed": 4}))
            self.assertFalse(gate_ok(p)[0])


if __name__ == "__main__":
    unittest.main()
