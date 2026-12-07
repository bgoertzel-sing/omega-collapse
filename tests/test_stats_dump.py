import json
from omega_harness import hive_endpoint as he


def test_stats_dump_atomic(tmp_path, monkeypatch):
    p = tmp_path / "chat_stats.json"
    monkeypatch.setattr(he, "STATS_PATH", str(p))
    monkeypatch.setitem(he.STATS, "calls", 7)
    he._dump_stats()
    d = json.loads(p.read_text())
    assert d["calls"] == 7 and "t" in d
    assert not (tmp_path / "chat_stats.json.tmp").exists()


def test_stats_dump_off(tmp_path, monkeypatch):
    monkeypatch.setattr(he, "STATS_PATH", None)
    he._dump_stats()
    assert list(tmp_path.iterdir()) == []
