"""A4: arm D-thin's output on this branch is byte-identical to main (base c48162f).

The pinned sha256 values were taken by running the same call on a `git archive c48162f` checkout
(smoke.run("D", rounds=6, seed=3), mock LLM, HashEmbedder). flags.json is left out because it holds
the run directory path."""
import hashlib
import os

import pytest

WMTM = os.environ.get("WMTM_PATH") or "/home/openclaw/research-agent/projects/omegaclaw/d2/deps/wmtm"
pytestmark = pytest.mark.skipif(not os.path.isdir(WMTM), reason="pinned WMTM checkout not on this host")

MAIN_SHA256 = {
    "transcript.jsonl": "d9ae19169bd50bda09f612b10c8048a41ce520a8121995075ccae7a317c8dd68",
    "controller_log.jsonl": "1e4ccb58c23f676e90c7c416875b8ee10da3c38ffcc2f0473c4677b3de5f27c3",
    "redo_log.jsonl": "2e265d81f552aeea1941b22a7d091a922909af5539da1eb13a31ec58f3343e0f",
}


def test_dthin_output_byte_identical_to_main(tmp_path, monkeypatch):
    monkeypatch.setenv("WMTM_PATH", WMTM)
    from omega_collapse.memgoal.smoke import run
    out = tmp_path / "x"
    run("D", rounds=6, out=str(out), seed=3)
    got = {f: hashlib.sha256((out / f).read_bytes()).hexdigest() for f in MAIN_SHA256}
    assert got == MAIN_SHA256
