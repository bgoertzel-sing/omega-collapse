"""Memory fix of the harness: one embedding model per process, and MALLOC_* settings (only those) reach the v2 child.

Stand-ins only: no real model and no GoalChainer runtime is loaded."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from omega_collapse.memgoal import embed
from omega_harness.gc_runner import GCRunner

CHILD = """import json, os, sys
print(json.dumps({"ready": True, "versions": {"env": dict(os.environ), "x": sys._xoptions}}), flush=True)
sys.stdin.readline()
"""


class FakeModel:
    made = []

    def __init__(self, name, **kw):
        self.args = (name, kw)
        FakeModel.made.append(self)


class TestSharedModel(unittest.TestCase):
    def setUp(self):
        FakeModel.made = []
        fake = types.ModuleType("sentence_transformers")
        fake.SentenceTransformer = FakeModel
        for p in (mock.patch.dict(sys.modules, {"sentence_transformers": fake}),
                  mock.patch.dict(embed._MODELS, clear=True)):
            p.start()
            self.addCleanup(p.stop)

    def test_one_model_per_name_and_revision(self):
        a = embed.shared_model("m", "r1")
        self.assertIs(embed.shared_model("m", "r1"), a)
        self.assertIsNot(embed.shared_model("m", "r2"), a)
        self.assertEqual(len(FakeModel.made), 2)
        self.assertEqual(a.args, ("m", {"device": "cpu", "revision": "r1", "local_files_only": True}))

    def test_wmtm_ranker_uses_the_shared_model(self):
        from omega_collapse.memgoal import wmtm_memory as W
        try:
            W._import_wmtm(W.wmtm_path())
            from wmtm import embed_index
        except Exception as e:  # noqa: BLE001
            self.skipTest("WMTM not available: %s" % e)
        with mock.patch.object(embed_index, "_model", None), mock.patch.object(embed_index, "_model_failed", False):
            for _ in range(2):
                self.assertIsNotNone(W._bge_ranker(tempfile.mkdtemp(), W.wmtm_path()))
            self.assertIs(embed_index._model,
                          embed.shared_model(embed_index.MODEL_NAME, embed_index.MODEL_REVISION))
        self.assertEqual(len(FakeModel.made), 1)


class TestChildEnvironment(unittest.TestCase):
    def child_env(self, extra):
        script = Path(tempfile.mkdtemp()) / "child.py"
        script.write_text(CHILD)
        clean = {k: v for k, v in os.environ.items() if not k.startswith("MALLOC_")}
        with mock.patch.dict(os.environ, {**clean, **extra}, clear=True):
            with GCRunner(sys.executable, script=str(script), start_timeout=30) as r:
                return r.versions["env"]

    def test_only_malloc_settings_are_passed_on(self):
        base = self.child_env({"SOME_TOKEN": "x"})
        self.assertFalse([k for k in base if k.startswith("MALLOC_")])
        self.assertNotIn("SOME_TOKEN", base)
        got = self.child_env({"SOME_TOKEN": "x", "MALLOC_ARENA_MAX": "1"})
        self.assertEqual(got, {**base, "MALLOC_ARENA_MAX": "1"})

    def test_child_sees_one_cpu(self):
        script = Path(tempfile.mkdtemp()) / "child.py"
        script.write_text(CHILD)
        with GCRunner(sys.executable, script=str(script), start_timeout=30) as r:
            self.assertEqual(r.versions["x"].get("cpu_count"), "1")


if __name__ == "__main__":
    unittest.main()
