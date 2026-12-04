"""scripts/run_a0.sh: --key-file reaches every step (including the vendored metric, which reads only
the environment), args with spaces/quotes pass through intact, and no key -> refuses (exit 2)."""
import os
import shutil
import subprocess
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = """#!/bin/sh
case "$1" in -c) exit 0;; esac
echo "ARGS:[$*] KEY:${OPENAI_API_KEY:-none}" >> "$LOG"
for a in "$@"; do case "$p" in --out) mkdir -p "$a"; echo x > "$a/transcript.txt";; esac; p=$a; done
"""


def _setup(tmp_path):
    os.makedirs(tmp_path / "scripts")
    shutil.copy(os.path.join(REPO, "scripts", "run_a0.sh"), tmp_path / "scripts")
    # /tmp and /dev/shm are noexec on some hosts, so the fake interpreter lives in an exec-capable
    # throwaway dir inside the repo (git-ignored, removed after the test).
    d = tempfile.mkdtemp(prefix=".fakepy_", dir=REPO)
    _setup.dirs.append(d)
    py = os.path.join(d, "fakepy"); open(py, "w").write(FAKE); os.chmod(py, 0o755)
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    env.update(PY=str(py), LOG=str(tmp_path / "log"))
    return env


_setup.dirs = []


def teardown_module(module):
    for d in _setup.dirs:
        shutil.rmtree(d, ignore_errors=True)


def test_key_file_reaches_all_steps(tmp_path):
    env = _setup(tmp_path)
    (tmp_path / "k").write_text("sk-test-123\n")
    r = subprocess.run(["sh", "scripts/run_a0.sh", "--key-file", str(tmp_path / "k"),
                        "--agent-models", "a b,c", "--referee-model", "it's"],
                       cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    lines = (tmp_path / "log").read_text().splitlines()
    assert len(lines) == 6                       # 3 runs + 3 metric steps
    assert all(l.endswith("KEY:sk-test-123") for l in lines)
    assert all("--agent-models a b,c --referee-model it's" in l for l in lines[:3])
    assert all("compute_within_run_semantic_similarity.py" in l for l in lines[3:])
    assert "sk-test" not in r.stdout + r.stderr


def test_refuses_without_key(tmp_path):
    env = _setup(tmp_path)
    r = subprocess.run(["sh", "scripts/run_a0.sh"], cwd=tmp_path, env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 2 and not (tmp_path / "log").exists()
