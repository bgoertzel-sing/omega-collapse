import json, os, tempfile, unittest
from tools.launcher import launcher as L


class TestCap(unittest.TestCase):
    def test_fits(self):
        self.assertTrue(L.may_start_usd(40.33, 0, 4.0, 55.33, 2.0))

    def test_inflight_budgets_count(self):
        self.assertTrue(L.may_start_usd(40.33, 8.0, 4.0, 55.33, 2.0))   # 54.33 fits
        self.assertFalse(L.may_start_usd(40.33, 9.5, 4.0, 55.33, 2.0))  # 55.83 > cap

    def test_exact_edge(self):
        self.assertTrue(L.may_start_usd(40.0, 5.0, 5.0, 55.0, 5.0))
        self.assertFalse(L.may_start_usd(40.0, 5.0, 5.01, 55.0, 5.0))

    def test_run_cap_never_above_total(self):
        self.assertLessEqual(L.run_cap(50.0, 10.0, 55.33, 0, 2.0), 53.33)
        self.assertEqual(L.run_cap(40.0, 4.0, 55.33, 0, 2.0), 44.0)

    def test_ledger_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.json"); json.dump({"total_usd": 12.5, "runs": []}, open(p, "w"))
            self.assertEqual(L.ledger_total(p), 12.5)
            self.assertEqual(L.ledger_total(os.path.join(d, "missing.json")), 0.0)


class TestMem(unittest.TestCase):
    def test_first_always(self):
        self.assertEqual(L.may_start_mem(0, 2, 9e9, 0, 0), (True, 2))

    def test_second_under_limit(self):
        self.assertEqual(L.may_start_mem(1, 2, 7.0e9, 0, 0), (True, 2))

    def test_second_over_limit(self):
        self.assertEqual(L.may_start_mem(1, 2, 7.6e9, 0, 0), (False, 2))

    def test_oom_drops_to_one(self):
        self.assertEqual(L.may_start_mem(1, 2, 1e9, 1, 0), (False, 1))

    def test_cgroup_parse(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "memory.stat"), "w").write("file 5\nanon 123\n")
            open(os.path.join(d, "memory.events"), "w").write("low 0\noom 1\noom_kill 2\n")
            self.assertEqual(L.anon_bytes(d), 123); self.assertEqual(L.oom_kills(d), 2)


class TestCmd(unittest.TestCase):
    def test_resume_flag_and_driver(self):
        j = {"name": "x", "arm": "B", "seed": 0, "rounds": 20, "topic": "t", "driver": "s1_run"}
        c = L.build_cmd(j, "/o", "py", None, None, 1.0, True)
        self.assertIn("--resume", c); self.assertIn("omega_harness.s1_run", c); self.assertNotIn("--key-file", c)



class TestDefaultDriver(unittest.TestCase):
    def test_every_arm_goes_through_s1_run(self):
        for arm in ("B", "P", "C", "R", "D2", "D"):
            j = {"name": "x", "arm": arm, "seed": 0, "rounds": 5}
            c = L.build_cmd(j, "/o", "py", None, None, 1.0, False)
            self.assertIn("omega_harness.s1_run", c)
            self.assertEqual(c[c.index("--arm") + 1], arm)
            self.assertNotIn("--key-file", c)

if __name__ == "__main__":
    unittest.main()


class CheckRunRoundsTest(unittest.TestCase):
    def test_expected_rounds_arg(self):
        import json, subprocess, sys, tempfile, os
        here = os.path.dirname(os.path.abspath(__file__))
        cr = os.path.join(here, "..", "results", "s1_seed2", "check_run.py")
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            json.dump({"status": "ok", "rounds_done": 20, "zero_embeddings": 0,
                       "records_written": 5, "records_indexed": 5}, open(os.path.join(d, "gate.json"), "w"))
            json.dump({"start_commit": "x"}, open(os.path.join(d, "flags.json"), "w"))
            run = lambda *a: subprocess.run([sys.executable, cr, d, "B", *a], capture_output=True).returncode
            self.assertEqual(run("20"), 0)
            self.assertEqual(run(), 1)  # default 200 still refuses a 20r run
