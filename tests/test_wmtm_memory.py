"""Do 1 / Acceptance 1: per-agent WMTM stores are isolated (stdlib unittest; also runs under pytest)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omega_collapse.memgoal.embed import HashEmbedder  # noqa: E402
from omega_collapse.memgoal.wmtm_memory import WMTMMemory, wmtm_path  # noqa: E402

CANARY = "the codeword for the private kestrel note is zebra-quartz-41"


class CountingEmbedder(HashEmbedder):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def embed(self, texts):
        self.calls += 1
        return super().embed(texts)


def _utt(r, s, t):
    return {"round": r, "speaker": s, "text": t}


class TestIsolation(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.emb = CountingEmbedder()
        self.m = WMTMMemory(self.d, ["a", "b", "c"], embedder=self.emb)

    def tearDown(self):
        self.m.close()

    def test_private_observation_stays_private(self):
        # a hears a canary nobody else hears; b and c must never recall it
        self.m.observe("a", _utt(1, "x", CANARY))
        self.m.observe_all(_utt(2, "x", "round two filler"))   # S1 fix 2d: round 1 is past now, so a may recall it
        q = "what is the codeword for the kestrel note?"
        self.assertIn("zebra-quartz-41", self.m.context_for("a", q) or "")
        for other in ("b", "c"):
            self.assertNotIn("zebra-quartz-41", self.m.context_for(other, q) or "")
            jr = self.m.state_dirs[other] / "_journal" / "journal.metta"
            self.assertFalse(jr.exists() and "zebra" in jr.read_text())

    def test_state_dirs_disjoint_and_no_shared_files(self):
        for u in [_utt(1, "a", "kestrel migration tracks the magnetic anomaly"),
                  _utt(1, "b", "objection: the anomaly drifts while migration is stable")]:
            self.m.observe_all(u)
        for a in "abc":
            self.m.context_for(a, "kestrel migration anomaly")
        dirs = [self.m.state_dirs[a].resolve() for a in "abc"]
        self.assertEqual(len(set(dirs)), 3)
        for x in dirs:
            for y in dirs:
                if x != y:
                    self.assertFalse(str(x).startswith(str(y) + os.sep))
        # every file the run wrote lives under exactly one agent's dir
        for f in self.d.rglob("*"):
            if f.is_file():
                self.assertEqual(sum(str(f.resolve()).startswith(str(x) + os.sep) for x in dirs), 1, f)
        # WMTM's process-global embedding cache was not used
        self.assertFalse((wmtm_path() / "memory" / "_wmtm_embed_cache.npz").exists()
                         and os.path.getmtime(wmtm_path() / "memory" / "_wmtm_embed_cache.npz") > self._t0())
        # one WMTM object and one journal per agent
        self.assertEqual(len({id(self.m.mem[a]) for a in "abc"}), 3)
        self.assertEqual(len({str(self.m.mem[a].journal.path) for a in "abc"}), 3)

    def _t0(self):
        return self.d.stat().st_ctime

    def test_semantic_recall_is_on_and_per_agent(self):
        self.m.observe_all(_utt(1, "a", "kestrel migration tracks the magnetic anomaly"))
        self.m.observe_all(_utt(2, "c", "round two filler"))   # S1 fix 2d: round 1 is past now, so b may recall it
        before = self.emb.calls
        self.m.context_for("b", "kestrel migration anomaly")
        self.assertGreater(self.emb.calls, before)           # the injected ranker ran (recall_semantic on)
        rankers = {id(self.m.mem[a].ranker) for a in "abc"}
        self.assertEqual(len(rankers), 3)
        fl = self.m.run_flags()
        self.assertTrue(fl["recall_semantic"])
        self.assertEqual(fl["capacity"], 60)
        self.assertEqual(len(fl["wmtm_commit"]), 40)


class TestRefusesSilentKeywordOnly(unittest.TestCase):
    def test_no_bge_means_refusal_not_fallback(self):
        try:
            import sentence_transformers  # noqa: F401
            self.skipTest("sentence-transformers present on this host")
        except ImportError:
            pass
        with self.assertRaises(RuntimeError):
            WMTMMemory(tempfile.mkdtemp(), ["a"], embedder=None)
        m = WMTMMemory(tempfile.mkdtemp(), ["a"], embedder=None, allow_keyword_only=True)
        self.assertIsNone(m.mem["a"].ranker)
        m.close()


class TestCollapseHold(unittest.TestCase):
    """S0d Do 1a: in collapse mode no current-round turn of another agent reaches the agent through WMTM recall."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.m = WMTMMemory(self.d, ["a", "b", "c"], embedder=HashEmbedder())

    def tearDown(self):
        self.m.close()

    def test_hidden_round_not_recalled_until_agent_commits(self):
        self.m.observe_all(_utt(1, "a", "kestrel migration tracks the magnetic anomaly"))
        self.m.observe_all(_utt(2, "b", CANARY))              # b speaks first in round 2
        q = "what is the codeword for the kestrel note?"
        self.assertNotIn("zebra-quartz-41", self.m.context_for("a", q, hide_round=2) or "")
        self.assertNotIn("zebra", " ".join(t for t, _ in self.m.items("a")))
        self.m.observe_all(_utt(2, "a", "my prediction: the anomaly drifts east by round 5"))  # a commits
        self.assertIn("zebra-quartz-41", self.m.context_for("a", q) or "")

    def test_without_hide_recall_of_past_rounds_is_unchanged(self):
        # S1 fix 2d changed the first line of the old test: without hide_round, others' turns of the CURRENT round
        # (the latest round observed) are now hidden too (see the next test). Past rounds are recalled as before.
        self.m.observe_all(_utt(2, "b", CANARY))
        self.m.observe_all(_utt(3, "c", "round three opens on the magnetic anomaly"))
        self.assertIn("zebra-quartz-41", self.m.context_for("a", "what is the codeword for the kestrel note?") or "")
        self.assertIn("zebra-quartz-41", self.m.context_for("c", "codeword kestrel note", hide_round=3) or "")

    def test_current_round_hidden_for_agent_without_move(self):
        # S1 fix 2d (S0d review, round-2 gap): an agent with no candidate move calls context_for WITHOUT
        # hide_round; the provider must still keep others' current-round turns out until the agent commits.
        self.m.observe_all(_utt(1, "a", "kestrel migration tracks the magnetic anomaly"))
        self.m.observe_all(_utt(1, "b", "the anomaly is strongest near the coast"))
        self.m.observe_all(_utt(2, "b", CANARY))              # b speaks first in round 2
        q = "what is the codeword for the kestrel note?"
        self.assertNotIn("zebra-quartz-41", self.m.context_for("a", q) or "")
        self.assertNotIn("zebra", " ".join(t for t, _ in self.m.items("a")))
        self.assertIn("strongest near the coast", self.m.context_for("a", "where is the anomaly strongest?") or "")
        self.m.observe_all(_utt(2, "a", "my prediction: the anomaly drifts east by round 5"))  # a commits
        self.assertIn("zebra-quartz-41", self.m.context_for("a", q) or "")
        # c has not spoken in round 2 either -> still hidden for c; visible once round 3 has started
        self.assertNotIn("zebra-quartz-41", self.m.context_for("c", q) or "")
        self.m.observe_all(_utt(3, "b", "round three opens"))
        self.assertIn("zebra-quartz-41", self.m.context_for("c", q) or "")


if __name__ == "__main__":
    unittest.main()


class TestBoundedStimulusMandatory(unittest.TestCase):
    """Order 2026-12-14 Do 2: WMTM bounded_stimulus=true is written and in effect; memory runs without it are refused."""

    def test_flag_written_resolved_and_recorded(self):
        d = Path(tempfile.mkdtemp())
        m = WMTMMemory(d, ["a", "b"], embedder=HashEmbedder())
        try:
            fl = m.run_flags()
            self.assertIs(fl["bounded_stimulus"], True)
            self.assertIs(fl["composite_eviction"], False)
            self.assertEqual(fl["wmtm_effective"], {"a": {"bounded_stimulus": True, "composite_eviction": False, "wm_turnover": False},
                                                    "b": {"bounded_stimulus": True, "composite_eviction": False, "wm_turnover": False}})
            sys.path.insert(0, str(wmtm_path()))
            from wmtm import runtime_config
            for a in ("a", "b"):
                sd = Path(fl["state_dirs"][a])
                ff, _ = runtime_config.read_flags_file(sd)
                self.assertIs(ff["bounded_stimulus"], True)
                self.assertIs(ff["composite_eviction"], False)
                env = {k: v for k, v in os.environ.items() if not k.startswith("WMTM_")}
                eff = runtime_config.resolve(sd, environ=env)       # what WMTM itself will use
                self.assertTrue(eff["bounded_stimulus"])
                self.assertFalse(eff["composite_eviction"])
        finally:
            m.close()

    def test_wm_turnover_on_is_what_wmtm_resolves(self):
        m = WMTMMemory(Path(tempfile.mkdtemp()), ["a"], embedder=HashEmbedder(), wm_turnover=True)
        try:
            fl = m.run_flags()
            self.assertIs(fl["wm_turnover"], True)
            self.assertIs(fl["wmtm_effective"]["a"]["wm_turnover"], True)
        finally:
            m.close()

    def test_refuses_env_that_undoes_wm_turnover(self):
        from unittest import mock
        with mock.patch.dict(os.environ, {"WMTM_WM_TURNOVER": "0"}):
            with self.assertRaises(RuntimeError):
                WMTMMemory(Path(tempfile.mkdtemp()), ["a"], embedder=HashEmbedder(), wm_turnover=True)

    def test_refuses_without_bounded_stimulus(self):
        with self.assertRaises(RuntimeError):
            WMTMMemory(tempfile.mkdtemp(), ["a"], embedder=HashEmbedder(), bounded_stimulus=False)

    def test_refuses_env_override(self):
        for k, v in (("WMTM_BOUNDED_STIMULUS", "0"), ("WMTM_COMPOSITE_EVICTION", "1")):
            old = os.environ.get(k)
            os.environ[k] = v
            try:
                with self.assertRaises(RuntimeError):
                    WMTMMemory(tempfile.mkdtemp(), ["a"], embedder=HashEmbedder())
            finally:
                if old is None:
                    os.environ.pop(k)
                else:
                    os.environ[k] = old
