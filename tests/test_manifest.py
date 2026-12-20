"""S2 freeze manifest: a changed covered file changes manifest_sha; a non-covered file does not; --check refuses."""
import json, os, shutil

from tools.manifest import manifest as M

ROOT = M.ROOT


def _copy_tree(tmp):
    for f in M.covered_files(ROOT):
        d = tmp / os.path.dirname(f); d.mkdir(parents=True, exist_ok=True)
        shutil.copy(os.path.join(ROOT, f), tmp / f)
    (tmp / "docs").mkdir(); (tmp / "docs" / "x.md").write_text("a")
    return tmp


def test_covers_frozen_parts():
    fs = M.covered_files(ROOT)
    for f in ("omega_collapse/memgoal/controller.py", "omega_collapse/memgoal/scores.py",
              "omega_collapse/memgoal/sensors.py", "omega_collapse/memgoal/drive_controller.py",
              "omega_harness/drive.py", "omega_harness/drive_hook.py", "omega_harness/gc_runner.py",
              "omega_harness/config.py", "omega_harness/arms.py", "omega_harness/s1_oa.py"):
        assert f in fs, f


def test_changed_file_changes_sha(tmp_path):
    root = _copy_tree(tmp_path)
    a = M.build(str(root), deps=False)["manifest_sha"]
    assert M.build(str(root), deps=False)["manifest_sha"] == a            # deterministic
    (root / "docs" / "x.md").write_text("b")                                 # not covered
    assert M.build(str(root), deps=False)["manifest_sha"] == a
    p = root / "omega_collapse" / "memgoal" / "scores.py"
    p.write_text(p.read_text() + "\n# changed\n")
    assert M.build(str(root), deps=False)["manifest_sha"] != a


def test_check_refuses_mismatch(tmp_path, capsys):
    bad = tmp_path / "m.json"; bad.write_text(json.dumps({"manifest_sha": "0" * 64}))
    assert M.main(["--check", str(bad)]) == 2
    assert "MANIFEST MISMATCH" in capsys.readouterr().out
    good = tmp_path / "g.json"; good.write_text(json.dumps(M.build()))
    assert M.main(["--check", str(good)]) == 0
