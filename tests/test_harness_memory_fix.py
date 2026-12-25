"""Memory fix of the harness: one embedding model per process, and MALLOC_* settings (only those) reach the v2 child.

Stand-ins only: no real model and no GoalChainer runtime is loaded."""
import datetime
import os
import re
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


def ticking_clock():
    """Stand-in for the datetime module: every now() is 1 s after the last one, from a fixed start today."""
    start = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    calls = []

    class Clock(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            calls.append(1)
            return start + datetime.timedelta(seconds=len(calls))
    return types.SimpleNamespace(datetime=Clock, timezone=datetime.timezone, timedelta=datetime.timedelta)


class TestParsedJournalIsDropped(unittest.TestCase):
    """The parsed journal is dropped after each context_for; the contexts stay the same as when it is kept.

    WMTM's note ids and times have 1 s resolution and decide ties in recall, so both runs get the same clock."""

    def contexts(self, keep):
        from omega_collapse.memgoal import wmtm_memory as W
        try:
            W._import_wmtm(W.wmtm_path())
            import wmtm.journal
            from wmtm.api import WMTM
        except Exception as e:  # noqa: BLE001
            self.skipTest("WMTM not available: %s" % e)
        mem = W.WMTMMemory(tempfile.mkdtemp(), ["A", "B"], embedder=embed.HashEmbedder(), capacity=5)
        if keep:                                   # WMTM's own context_for, which keeps the parsed journal
            del type(mem.mem["A"]).context_for
        parsed, out, orig = [], [], WMTM._ensure_journal_ready

        def spy(m):
            orig(m)
            parsed.append(len(m._journal_clusters))
        words = "copper river lantern orchard violin glacier".split()
        with mock.patch.object(WMTM, "_ensure_journal_ready", spy), \
                mock.patch.object(wmtm.journal, "datetime", ticking_clock()):
            for r in range(1, 13):
                for who in ("A", "B"):
                    utt = {"round": r, "turn": 0, "speaker": who,
                           "text": "The %s idea number %d needs a %s test." % (words[r % 6], r, words[(r + 2) % 6])}
                    mem.observe_all(utt)
                for who in ("A", "B"):
                    m = mem.mem[who]
                    q = "What about the %s idea?" % words[(r + 3) % 6]
                    out.append(mem.context_for(who, q))
                    self.assertEqual(m._recall_bridge is None, not keep)
                    self.assertEqual(m._journal_clusters is None, not keep)
        mem.close()
        self.assertEqual(len(parsed), 24)          # parsed again on every call, kept or not
        self.assertGreater(parsed[-1], 5)          # more notes than the store holds, so recall has work to do
        return [re.sub(r"ep-note-[0-9A-Za-z_:.-]+", "ID", x or "") for x in out]

    def test_same_contexts(self):
        kept, dropped = self.contexts(True), self.contexts(False)
        self.assertTrue(any(kept))
        self.assertEqual(kept, dropped)


class FakeRunner:
    made = []

    def __init__(self, versions):
        self.versions, self.pid, self.start_s = versions, len(FakeRunner.made) + 1, 0.0
        self.ops, self.closed = [], False
        FakeRunner.made.append(self)

    def call(self, request):
        assert not self.closed
        self.ops.append(request["operation"])
        return {"ok": True, "result": {}, "rss_mb": 1.0}, 0.0

    def close(self):
        self.closed = True


class TestChildReplacement(unittest.TestCase):
    def core(self, every, versions=lambda n: {"python": "x"}):
        from omega_harness import drive
        FakeRunner.made = []
        c = drive.V2NativeCore(store_dir=tempfile.mkdtemp())
        c.RECYCLE_REQUESTS = every
        c._runner = lambda stream: FakeRunner(versions(len(FakeRunner.made)))
        c.open("a")
        return c

    def rounds(self, c, n):
        for _ in range(n):
            for op in ("observe", "attempt", "review", "attempt"):
                c._call("a", {"operation": op})

    def test_replaced_only_before_observe(self):
        c = self.core(6)
        self.rounds(c, 6)
        self.assertEqual([len(r.ops) for r in FakeRunner.made], [8, 8, 8])
        self.assertTrue(all(r.ops[0] == "observe" for r in FakeRunner.made))
        self.assertEqual([r.closed for r in FakeRunner.made], [True, True, False])
        self.assertEqual(c.calls, 24)
        self.assertEqual(len(c.runner_log), 3)

    def test_zero_means_never(self):
        self.rounds(self.core(0), 6)
        self.assertEqual(len(FakeRunner.made), 1)

    def test_changed_versions_stop_the_run(self):
        c = self.core(4, lambda n: {"python": str(n)})
        with self.assertRaises(RuntimeError):
            self.rounds(c, 2)


if __name__ == "__main__":
    unittest.main()
