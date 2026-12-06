"""S0d Do 4 / Acceptance 3: arm C with the REAL local bge-small model (WMTM recall_semantic, per-agent EmbedIndex).

Runs only where the project venv is set up (sh scripts/setup_bge_venv.sh; HF_HOME=.venv/hf) and is skipped elsewhere,
unless OMEGA_REQUIRE_BGE=1 (set it on the run host, so a missing model FAILS instead of skipping)."""
import json
import os
import tempfile
import unittest
from pathlib import Path


def _bge_ready():
    try:
        from omega_collapse.memgoal.wmtm_memory import _import_wmtm, wmtm_path
        _import_wmtm(wmtm_path())
        from wmtm import embed_index
        return embed_index.available()
    except Exception:
        return False


READY = _bge_ready()


@unittest.skipUnless(READY or os.environ.get("OMEGA_REQUIRE_BGE") == "1", "bge-small not installed (project venv)")
class TestRealBgeArmC(unittest.TestCase):
    def test_arm_c_real_bge_10_rounds(self):
        from omega_collapse.memgoal.embed import BgeEmbedder
        from omega_collapse.memgoal.smoke import run
        self.assertTrue(READY, "OMEGA_REQUIRE_BGE=1 but bge-small is not loadable offline")
        from omega_collapse.memgoal.wmtm_memory import wmtm_path
        shared = Path(wmtm_path()) / "memory" / "_wmtm_embed_cache.npz"     # WMTM's shared default cache
        before = shared.stat().st_mtime if shared.exists() else None
        d = Path(tempfile.mkdtemp())
        r = run("C", 10, d / "C", bge=True)
        self.assertEqual(shared.stat().st_mtime if shared.exists() else None, before)   # never written
        self.assertEqual(len(r["transcript"]), 30)
        flags = json.loads((d / "C" / "flags.json").read_text())
        self.assertEqual(flags["embedder"], "bge-small-en-v1.5")
        self.assertTrue(flags["recall_semantic"])
        for a, sd in flags["state_dirs"].items():                       # per-agent cache, never the shared one
            self.assertTrue((Path(sd) / "_embed_cache.npz").exists(), a)
        v = BgeEmbedder().embed(["birds navigate by the magnetic field", "migratory birds use magnetoreception",
                                 "the stock market fell on tuesday"])
        self.assertEqual(v.shape, (3, 384))
        self.assertGreater(float(v[0] @ v[1]), float(v[0] @ v[2]) + 0.1)  # real semantics, not hash buckets
        recalled = [m for *_x, m, _t, _task, _mv in r["calls"] if m and "[recalled from=" in m]
        self.assertGreater(len(recalled), 0)                              # bge-ranked recall reached the context slot


class TestBgePin(unittest.TestCase):
    """Runs everywhere: the controller's BgeEmbedder must load the same model revision as WMTM's EmbedIndex."""
    def test_revision_matches_wmtm_pin(self):
        import re
        from omega_collapse.memgoal.embed import BgeEmbedder
        from omega_collapse.memgoal.wmtm_memory import wmtm_path
        src = (Path(wmtm_path()) / "wmtm" / "embed_index.py").read_text()
        pin = re.search(r'^PINNED_REVISION = "([0-9a-f]+)"', src, re.M).group(1)
        self.assertEqual(BgeEmbedder.REVISION, pin)


if __name__ == "__main__":
    unittest.main()
