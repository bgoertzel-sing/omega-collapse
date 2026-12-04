"""Do 2: agenda extractor (scoping-design-v2 s2 step 1) with the mock LLM."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omega_collapse.memgoal.agenda import Agenda  # noqa: E402
from omega_collapse.memgoal.extractor import AgendaExtractor, MockLLM  # noqa: E402


def U(turn, rnd, spk, text):
    return {"turn": turn, "round": rnd, "speaker": spk, "text": text}


class TestExtractor(unittest.TestCase):
    def setUp(self):
        self.llm = MockLLM()
        self.x = AgendaExtractor(self.llm, Agenda())

    def test_all_six_kinds_with_provenance(self):
        r0 = self.x.extract(U(0, 1, "a", "I propose that kestrels navigate by magnetite. Question: how is it measured?"))
        self.assertEqual([a.kind for a in r0.new], ["Proposal", "OpenQuestion"])
        p = r0.new[0]
        self.assertEqual((p.id, p.speaker, p.turn_id, p.round), ("P1", "a", "T0", 1))
        r1 = self.x.extract(U(1, 1, "b", "Objection to P1: pigeons lacking magnetite still home. Building on T0."))
        self.assertEqual(sorted(a.kind for a in r1.new), ["Link", "Objection"])
        self.assertEqual(self.x.agenda.atoms["P1"].status, "objected")
        r2 = self.x.extract(U(2, 1, "c", "Prediction for P1: a magnetic pulse disrupts homing. P1 is a dead end anyway."))
        self.assertEqual(sorted(a.kind for a in r2.new), ["DeadEnd", "Prediction"])
        self.assertEqual(self.x.agenda.atoms["P1"].status, "dead")
        self.assertIn("P1", self.x.agenda.dead_targets())
        self.assertEqual(self.llm.calls, 3)          # one LLM call per utterance
        self.assertEqual(self.x.agenda.atoms["O1"].metta(), "(Objection O1 P1)")
        self.assertEqual(self.x.agenda.atoms["P1"].metta(), "(Proposal P1 a T0)")

    def test_repeat_unifies_and_is_not_new(self):
        self.x.extract(U(0, 1, "a", "I propose that kestrels navigate by magnetite."))
        r = self.x.extract(U(1, 1, "b", "I propose that Kestrels navigate by MAGNETITE!"))
        self.assertEqual((len(r.new), r.unified), (0, ["P1"]))

    def test_repeat_targeted_atoms_unify(self):    # S0d 1b: Link/Objection/Prediction/DeadEnd repeats are not novel
        self.x.extract(U(0, 1, "a", "I propose that kestrels navigate by magnetite."))
        r1 = self.x.extract(U(1, 1, "b", "Objection to P1: pigeons lacking magnetite still home. Building on T0. "
                                         "Prediction for P1: a magnetic pulse disrupts homing. P1 is a dead end."))
        self.assertEqual(sorted(a.kind for a in r1.new), ["DeadEnd", "Link", "Objection", "Prediction"])
        r2 = self.x.extract(U(2, 1, "c", "Objection to P1: Pigeons lacking magnetite STILL home! Building on T0. "
                                         "Prediction for P1: a magnetic pulse disrupts homing. P1 is a dead end."))
        self.assertEqual(r2.new, [])
        self.assertEqual(sorted(r2.unified), sorted(a.id for a in r1.new))
        self.assertEqual(r2.links, ["T0"])            # still counts as a link for related/stim
        r3 = self.x.extract(U(3, 2, "d", "Objection to P1: the timing of migrations does not fit."))
        self.assertEqual([a.kind for a in r3.new], ["Objection"])   # a different objection to the same target is new

    def test_unknown_targets_and_bad_json_are_dropped(self):
        r = self.x.extract(U(0, 1, "a", "Objection to P9: no such proposal. Building on T7."))
        self.assertEqual((r.new, r.unified), ([], []))

        class Bad:
            def complete(self, *_a, **_k):
                return "not json"
        x = AgendaExtractor(Bad(), Agenda())
        r = x.extract(U(0, 1, "a", "I propose X."))
        self.assertEqual(r.new, [])
        self.assertTrue(r.error)

    def test_prompt_lists_ids_and_only_this_utterance(self):
        self.x.extract(U(0, 1, "a", "I propose that kestrels navigate by magnetite."))
        p = self.x.prompt(U(1, 1, "b", "hello"), "T1")
        self.assertIn("P1 [open] kestrels navigate by magnetite", p)
        self.assertIn("<<<\nhello\n>>>", p)
        self.assertEqual(json.loads(self.llm.complete(p))["atoms"], [])

    def test_stale_question_is_revived(self):
        self.x.extract(U(0, 1, "a", "Question: does weather matter?"))
        for r in (2, 3, 4):
            self.x.agenda.tick(r)
        self.assertEqual(self.x.agenda.atoms["Q1"].status, "stale")
        self.x.extract(U(5, 5, "b", "Question: does weather matter?"))
        self.assertEqual(self.x.agenda.atoms["Q1"].status, "open")


if __name__ == "__main__":
    unittest.main()
