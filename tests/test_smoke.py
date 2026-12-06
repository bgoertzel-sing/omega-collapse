"""Acceptance 1 and 3: C and D-thin end to end on a 10-round mocked smoke; isolated stores; the goal reaches the
model only through the chosen move's task (user turn) and context items."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omega_collapse.memgoal import moves as M  # noqa: E402
from omega_collapse.memgoal.smoke import DEFAULT_USER, build_prompt, run  # noqa: E402

LEAK_MARKERS = r"\b(need|needs|stimulate|predicts|goal|total|scores?|collapsed?|pareto|sti|hide_current_round)\b"


class TestSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())
        cls.C = run("C", 10, cls.d / "C")
        cls.D = run("D", 10, cls.d / "D")
        cls.Dc = run("D", 10, cls.d / "Dc", vendi_threshold=1.01)     # collapse flagged every round

    def test_end_to_end_10_rounds(self):
        for r in (self.C, self.D, self.Dc):
            self.assertEqual(len(r["transcript"]), 30)
            self.assertEqual(sorted({u["round"] for u in r["transcript"]}), list(range(1, 11)))
            self.assertEqual(len(r["flags"]["wmtm_commit"]), 40)
        self.assertTrue(all(u["move"] is None for u in self.C["transcript"]))
        kinds = [u["move"]["kind"] for u in self.D["transcript"] if u["move"]]
        self.assertGreaterEqual(len(kinds), 27)
        self.assertGreaterEqual(len(set(kinds)), 3)
        self.assertTrue((self.d / "D" / "controller_log.jsonl").exists())
        self.assertEqual(len((self.d / "D" / "transcript.jsonl").read_text().splitlines()), 30)

    def test_agent_stores_isolated(self):
        for arm in ("C", "D"):
            dirs = json.loads((self.d / arm / "flags.json").read_text())["state_dirs"]
            self.assertEqual(len(set(dirs.values())), 3)
            journals = [Path(p) / "_journal" / "journal.metta" for p in dirs.values()]
            self.assertTrue(all(j.exists() for j in journals))
            self.assertEqual(len({str(j.resolve()) for j in journals}), 3)

    def test_only_move_task_and_context_reach_the_model(self):
        # Every prompt is THE template built from: system (same for C and D), memory context, the move's context
        # items, the transcript tail and the move's task. Nothing else of a Move (scores, needs, ids of goals)
        # appears; C prompts use the same template with the default user turn.
        for r in (self.D, self.Dc):
            self.assertEqual(len(r["calls"]), len(r["prompts"]))
            for (a, rnd, system, items, mctx, tail, task, mv), p in zip(r["calls"], r["prompts"]):
                ctx = "\n".join(x for x in [mctx or ""] + items if x)
                self.assertEqual(p, build_prompt(system, ctx, tail, task))
                if mv is None:
                    self.assertEqual((task, items), (DEFAULT_USER, []))
                else:
                    self.assertEqual({"task": task, "context_items": items}, mv.model_visible())
                    self.assertTrue(any(task.startswith(t.split("{")[0]) for t in M.TEMPLATES.values()))
                    for w in M.BANNED_WORDS:
                        self.assertNotIn(w, task.lower().split(":")[0])
                    # what the move adds (user turn + context items) carries no controller internals; the system
                    # prompt is checked separately (identical to C's)
                    added = p.rsplit("USER:\n", 1)[1] + "\n".join(items)
                    self.assertIsNone(re.search(LEAK_MARKERS, added.lower()), added)
        sys_c = {a: s for a, _, s, *_ in self.C["calls"]}
        sys_d = {a: s for a, _, s, *_ in self.D["calls"]}
        self.assertEqual(sys_c, sys_d)
        self.assertTrue(all(t == DEFAULT_USER and not it for _, _, _, it, _, _, t, _ in self.C["calls"]))

    def test_collapse_mode_withholds_current_round(self):
        for a, rnd, *_rest in self.Dc["calls"]:
            tail, mv = _rest[3], _rest[5]
            if mv is not None and mv.hide_current_round:
                self.assertTrue(all(u["round"] < rnd for u in tail))
        flagged = [m for *_x, m in self.Dc["calls"] if m is not None and m.hide_current_round]
        self.assertGreater(len(flagged), 0)


    def test_collapse_mode_memory_recall_has_no_current_round_turns(self):
        # S0d Do 1a: with collapse forced, nothing another agent said this round reaches the agent through WMTM
        # recall (mem context) before its own turn; checked on every hidden call, including redos
        tr, n = self.Dc["transcript"], 0
        for a, rnd, _s, items, mctx, _tail, task, mv in self.Dc["calls"]:
            if mv is None or not mv.hide_current_round:
                continue
            mine = next(u["turn"] for u in tr if u["round"] == rnd and u["speaker"] == a)
            seen = "\n".join([mctx or ""] + list(items) + [task])
            for u in tr:
                if u["round"] == rnd and u["speaker"] != a and u["turn"] < mine:
                    n += 1
                    self.assertNotIn(u["text"], seen, (a, rnd))
        self.assertGreater(n, 0)


    def test_redo_events_logged_per_run(self):
        # S0d Do 1c: each run writes redo_log.jsonl (every trigger, with the discarded draft and its max cos), the
        # counts are in flags.json, and a redone turn carries redo_of in the transcript
        for arm, r in (("D", self.D), ("Dc", self.Dc)):
            log = [json.loads(x) for x in (self.d / arm / "redo_log.jsonl").read_text().splitlines()]
            self.assertGreater(len(log), 0)
            flags = json.loads((self.d / arm / "flags.json").read_text())
            self.assertEqual(flags["redo"], {"triggered": len(log), "redone": sum(x["redone"] for x in log)})
            for x in log:
                self.assertGreater(x["max_cos"], x["floor"])
                self.assertTrue(x["draft"])
            marked = [u for u in r["transcript"] if u["redo_of"]]
            self.assertEqual(len(marked), flags["redo"]["redone"])
            for u in marked:
                self.assertNotEqual(u["redo_of"]["draft"], u["text"])
        self.assertTrue(all(u["redo_of"] is None for u in self.C["transcript"]))


if __name__ == "__main__":
    unittest.main()
