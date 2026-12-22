"""Hand-built cases with known answers for tools/memgen/measures.py."""
import pytest
from tools.memgen.measures import callbacks, recency, used_rate, window_log

PLANT = [{"agent": "A", "item": 3, "callback": 99}]


def log(shown1, shown2, resident=lambda h: h[-60:]):
    """Agent A reads before turns 90, 100 and 102; record 99 calls back record 3."""
    rows = []
    for t, extra in ((90, []), (100, shown1), (102, shown2)):
        h = list(range(t))
        rows.append({"agent": "A", "round": t // 2, "turn": t, "heard": h, "resident": resident(h) + extra,
                     "shown": h[-10:] + extra})
    return rows


def test_recall_and_keep_passes():
    r = callbacks(log([3], [3]), PLANT)[0]
    assert (r["recalled"], r["used"], r["age"]) == (True, True, 96)


def test_drop_before_next_turn_fails():
    r = callbacks(log([3], []), PLANT)[0]
    assert r["recalled"] and not r["used"]


def test_recalled_one_turn_late_fails():
    assert used_rate(callbacks(log([], [3]), PLANT)) == 0


def test_window_fails_b_and_is_full_on_a():
    w = window_log(log([3], [3]))
    assert used_rate(callbacks(w, PLANT)) == 0 and recency(w) == {"A": 1.0}


def test_resident_but_not_shown_is_not_used():
    assert used_rate(callbacks(log([], [], resident=lambda h: h), PLANT)) == 0


def test_recency_known_values():
    assert recency(log([], [], resident=lambda h: h[:40])) == {"A": 0.0}            # frozen memory
    assert recency(log([], [], resident=lambda h: h[-5:])) == {"A": 0.25}           # 5 of the newest 20
    assert recency([{"agent": "A", "turn": 5, "heard": list(range(5)), "resident": [], "shown": []}]) == {}


def test_bad_plants_are_refused():
    for p in ({"item": 60, "callback": 99}, {"item": 3, "callback": 101}, {"item": 200, "callback": 99}):
        with pytest.raises(ValueError):
            callbacks(log([3], [3]), [dict(p, agent="A")])
