"""M1: the harness runs 2 or 5 agents (omega_harness/patch.py _install_agent_count); 3 stays the vendored path."""
import random
import types

import pytest

from omega_harness import patch


def fake_runner(tmp_path, monkeypatch):
    class Env:
        def __init__(self):
            self.got = None

        def add_free_agents(self, cfgs):
            self.got = list(cfgs)
    monkeypatch.setattr(patch, "_ORIG", {"add_free_agents": Env.add_free_agents})   # never touch the real state
    return types.SimpleNamespace(Environment=Env, MAPPING_LOG=str(tmp_path / "map.txt"))


@pytest.mark.parametrize("n", [2, 5])
def test_fresh_list_gets_n_agents_reproducibly(tmp_path, monkeypatch, n):
    got = []
    for _ in range(2):
        r = fake_runner(tmp_path, monkeypatch)
        patch._install_agent_count(r, ("m",) * n)
        random.seed(7)
        three = [("".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=5)), "m") for _ in range(3)]
        e = r.Environment()
        e.add_free_agents(three)
        got.append(e.got)
        assert len(e.got) == n and len({a for a, _ in e.got}) == n and e.got[:min(n, 3)] == three[:min(n, 3)]
    assert got[0] == got[1]
    assert f"# agent count {n}" in (tmp_path / "map.txt").read_text()


def test_continuation_list_passes_unchanged(tmp_path, monkeypatch):
    r = fake_runner(tmp_path, monkeypatch)
    patch._install_agent_count(r, ("m",) * 5)
    e = r.Environment()
    cont = [("AAAAA", "m", False), ("BBBBB", "m", False)]
    e.add_free_agents(cont)
    assert e.got == cont
