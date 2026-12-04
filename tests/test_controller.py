"""Do 3/4: scores, detector, ranker and controller (scoping-design-v2 s2), mocked LLM and embeddings."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omega_collapse.memgoal import moves as M  # noqa: E402
from omega_collapse.memgoal.agenda import Agenda  # noqa: E402
from omega_collapse.memgoal.controller import ThinD  # noqa: E402
from omega_collapse.memgoal.embed import HashEmbedder  # noqa: E402
from omega_collapse.memgoal.extractor import AgendaExtractor, Extracted, MockLLM  # noqa: E402
from omega_collapse.memgoal.scores import Scorer, normalized_vendi  # noqa: E402


class TableEmbedder:
    """text -> fixed unit vector; cos(base, at(c)) = c exactly."""
    def __init__(self):
        self.t = {}

    def put(self, text, v):
        v = np.asarray(v, float)
        self.t[text] = v / np.linalg.norm(v)

    def embed(self, texts):
        return np.stack([self.t[x] for x in texts])


def at(c):          # unit vector at cosine c to e0
    return [c, np.sqrt(1 - c * c), 0, 0]


def U(turn, rnd, spk, text):
    return {"turn": turn, "round": rnd, "speaker": spk, "text": text}


class TestScores(unittest.TestCase):
    def test_new_formula(self):          # s2: new = 1 - max cos(t, WMTM items U earlier turns) + novel-atom fraction
        e = TableEmbedder()
        e.put("base", [1, 0, 0, 0]); e.put("t", at(0.6)); e.put("mem", at(0.9))
        s = Scorer(e)
        s.score(U(0, 1, "a", "base"), None)
        from omega_collapse.memgoal.agenda import Atom
        ex = Extracted(new=[Atom(kind="Proposal", id="P2", text="t")], unified=["P1"])          # 1 of 2 atoms unifies with nothing
        ts = s.score(U(1, 1, "b", "t"), ex)
        self.assertAlmostEqual(ts.new_sem, 0.4)
        self.assertAlmostEqual(ts.new, 0.4 + 0.5)
        s2 = Scorer(e); s2.score(U(0, 1, "a", "base"), None)
        ts2 = s2.score(U(1, 1, "b", "t"), None, memory_items=[("mem", 1.0)])   # WMTM item closer than any turn
        self.assertAlmostEqual(ts2.new_sem, 1 - float(e.t["mem"] @ e.t["t"]), places=6)

    def test_related_band(self):         # s2: related = Link, or max cos to last 3 rounds in [0.35, 0.80]
        for c, want in ((0.2, 0), (0.34, 0), (0.36, 1), (0.5, 1), (0.79, 1), (0.81, 0), (0.95, 0)):
            e = TableEmbedder(); e.put("base", [1, 0, 0, 0]); e.put("t", at(c))
            s = Scorer(e); s.score(U(0, 1, "a", "base"), None)
            self.assertEqual(s.score(U(1, 1, "b", "t"), None).related, want, c)

    def test_related_window_is_last_3_rounds_and_link_overrides(self):
        e = TableEmbedder(); e.put("base", [1, 0, 0, 0]); e.put("t", at(0.5)); e.put("far", [0, 0, 1, 0])
        s = Scorer(e); s.score(U(0, 1, "a", "base"), None)
        self.assertEqual(s.score(U(1, 4, "b", "t"), None).related, 0)       # round 1 is outside rounds 2-4
        s = Scorer(e); s.score(U(0, 1, "a", "base"), None)
        from omega_collapse.memgoal.agenda import Atom
        ex = Extracted(new=[Atom(kind="Link", id="L1", target="T0")])
        self.assertEqual(s.score(U(1, 1, "b", "far"), ex).related, 1)

    def test_stim_lagged_other_agents_capped(self):
        from omega_collapse.memgoal.agenda import Atom
        e = HashEmbedder(); s = Scorer(e)
        s.score(U(0, 1, "a", "alpha beta gamma"), None)
        link = lambda i: Extracted(new=[Atom(kind="Link", id=f"L{i}", target="T0")])  # noqa: E731
        s.score(U(1, 1, "a", "own link does not count zeta"), link(1))            # same speaker
        s.score(U(2, 2, "b", "delta epsilon kappa"), link(2))
        s.score(U(3, 3, "c", "theta iota lambda"), link(3))
        s.score(U(4, 3, "b", "mu nu xi omicron"), link(4))
        s.score(U(5, 4, "c", "pi rho sigma tau"), link(5))                           # round 4: too late
        self.assertEqual(s.update_stim(2), [])          # nothing is 2 rounds old yet
        self.assertFalse(s.scores[0].stim_final)
        s.update_stim(3)
        self.assertTrue(s.scores[0].stim_final)
        self.assertEqual(s.scores[0].stim, 2)          # 3 qualifying links from b/c in rounds 2-3, capped at 2

    def test_vendi_and_detector(self):
        self.assertAlmostEqual(normalized_vendi(np.eye(4)), 1.0)
        self.assertAlmostEqual(normalized_vendi(np.tile([[1.0, 0, 0]], (5, 1))), 0.2)
        e = HashEmbedder()
        s = Scorer(e, vendi_threshold=0.5)
        for i in range(6):
            s.score(U(i, i // 3 + 1, "abc"[i % 3], "the same sentence again"), None)
        flag, vd, _ = s.detector(2)
        self.assertTrue(flag and vd < 0.5)
        s2 = Scorer(e, vendi_threshold=0.5)
        for i, w in enumerate("alpha beta gamma delta epsilon zeta".split()):
            s2.score(U(i, i // 3 + 1, "abc"[i % 3], w), None)
        self.assertFalse(s2.detector(2)[0])


def feed(ctl, utts):
    for u in utts:
        ctl.after_utterance(u)


SCRIPT = [U(0, 1, "a", "I propose that birds use magnetite."),
          U(1, 1, "b", "I propose that birds use starlight. Question: how is it calibrated?"),
          U(2, 1, "c", "Objection to P1: pigeons without magnetite home. Building on T0."),
          U(3, 2, "a", "I propose that infrasound guides them."),
          U(4, 2, "b", "Prediction for P2: planetarium birds follow the rotated sky."),
          U(5, 2, "c", "I propose that odour plumes matter over the sea.")]


def ctl(**kw):
    e = HashEmbedder()
    return ThinD(["a", "b", "c"], e, AgendaExtractor(MockLLM(), Agenda(), embedder=e), **kw)


class TestController(unittest.TestCase):
    def test_deterministic_for_fixed_transcript(self):
        out = []
        for _ in range(2):
            c = ctl(); feed(c, SCRIPT)
            out.append([c.choose_move(a, 3).to_dict() for a in "abc"])
        self.assertEqual(out[0], out[1])
        self.assertTrue(all(m["kind"] in M.MENU for m in out[0]))

    def test_dead_end_veto(self):
        c = ctl(); feed(c, SCRIPT + [U(6, 3, "a", "P1 is a dead end.")])
        for a in "abc":
            for m in c.candidates(a, c.x.agenda):
                self.assertNotIn("P1", m.target_ids)

    def test_ranker_is_need_weighted(self):
        c = ctl(); feed(c, SCRIPT)
        cands = c.candidates("a", c.x.agenda)
        c.needs = lambda a: {"New": 1.0, "Related": 0.0, "Stimulate": 0.0}
        top = c.rank("a", cands)[0]
        self.assertEqual(top.kind, max(cands, key=lambda m: (c.strength[m.kind]["New"], -M.MENU.index(m.kind))).kind)
        c.needs = lambda a: {"New": 0.0, "Related": 1.0, "Stimulate": 0.0}
        self.assertEqual(c.rank("a", cands)[0].kind, "Objection")        # highest Related prior (0.9)

    def test_needs_formulas(self):
        c = ctl(); feed(c, SCRIPT)
        own = [s for s in c.scorer.scores if s.speaker == "a"]
        n = c.needs("a")
        self.assertAlmostEqual(n["New"], float(np.clip(1 - np.mean([s.new for s in own]), 0, 1)))
        self.assertAlmostEqual(n["Related"], float(np.mean([1 - s.related for s in own])))
        self.assertEqual(n["Stimulate"], 0.5)                            # no final stim yet

    def test_bandit_update(self):
        c = ctl(); feed(c, SCRIPT)
        m = c.choose_move("a", 3)
        before = dict(c.strength[m.kind])
        feed(c, [U(6, 3, "a", "Building on P3, I propose that x."), U(7, 4, "b", "y"), U(8, 5, "c", "z"),
                 U(9, 6, "a", "w")])
        self.assertNotEqual(before, c.strength[m.kind])

    def test_collapse_gives_distinct_lines_and_hides_round(self):
        c = ctl(); feed(c, SCRIPT)
        c.choose_move("a", 3); c.collapsed = True; c.claimed = set()
        ms = [c.choose_move(a, 3) for a in "abc"]
        tg = [tuple(m.target_ids) for m in ms if m]
        self.assertEqual(len(tg), len(set(tg)))
        self.assertTrue(all(m.hide_current_round and m.kind in ("DevelopNeglected", "Predict") for m in ms if m))

    def test_one_redo_on_near_duplicate(self):
        c = ctl(); feed(c, SCRIPT)
        c.choose_move("a", 3)
        nxt = c.check("a", "I propose that birds use magnetite.")      # = a's own earlier turn
        self.assertIsNotNone(nxt)
        self.assertEqual(nxt.to_dict(), c.last_ranked["a"][1].to_dict())
        self.assertIsNone(c.check("a", "I propose that birds use magnetite."))   # at most one redo
        self.assertIsNone(c.check("b", "completely unrelated words here"))

    def test_task_templates_never_ask_for_novelty(self):
        for k, t in M.TEMPLATES.items():
            for w in M.BANNED_WORDS:
                self.assertNotIn(w, t.lower(), (k, w))


if __name__ == "__main__":
    unittest.main()
