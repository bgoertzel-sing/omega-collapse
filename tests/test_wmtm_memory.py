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


if __name__ == "__main__":
    unittest.main()
