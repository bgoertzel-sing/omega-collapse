"""s2_wall: list-scheduling makespan and machine split (no API calls)."""
from tools.estimate import s2_wall as w


def test_makespan():
    assert w.makespan([3, 3, 2, 2], 2) == 5
    assert w.makespan([1, 1, 1], 1) == 3


def test_split_covers_all_arms_once():
    arms = [a for v in w.SPLIT.values() for a in v]
    assert sorted(arms) == sorted(w.HOURS) and w.SPLIT["tron"] == ["D2"]


def test_more_lanes_never_slower():
    p = w.plan(9)["plans"]
    assert p["low_vm3x3"]["vm3_h"] <= p["low_vm3x2"]["vm3_h"]
    assert p["high_vm3x3"]["total_h"] >= p["low_vm3x3"]["total_h"]


def test_balanced_never_worse_than_fixed_split():
    p = w.plan(9)["plans"]
    for case in ("low", "high"):
        for n in (2, 3):
            assert p[f"{case}_balanced_vm3x{n}"]["total_h"] <= p[f"{case}_vm3x{n}"]["total_h"]
