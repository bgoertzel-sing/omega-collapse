import numpy as np
import pytest

from omega_collapse.paper_way.rules import NOT, SEEN, UNCLEAR, both_views, label_arm, label_run

FLAT = [0] + [0.3] * 19
MOVE = list(np.linspace(0, 0.6, 20))
FALL = list(np.linspace(10, 3, 20))
KEEP = [10.0] * 20


@pytest.mark.parametrize("d,v,want", [(FLAT, FALL, SEEN), (MOVE, FALL, NOT), (FLAT, KEEP, NOT), (MOVE, KEEP, NOT)])
def test_needs_distance_and_variety(d, v, want):
    assert label_run(d, v, 12.0)["label"] == want


def test_low_from_the_start_counts():
    assert label_run(FLAT, [3.0] * 20, 12.0)["label"] == SEEN


def test_views_and_arms():
    assert both_views(SEEN, NOT) == UNCLEAR
    assert label_arm([SEEN] * 2) == UNCLEAR
    assert label_arm([SEEN, SEEN, UNCLEAR]) == SEEN
    assert label_arm([SEEN, SEEN, NOT]) == UNCLEAR
    assert label_arm([NOT] * 3) == NOT


def test_refuses_bad_input():
    with pytest.raises(ValueError):
        label_run(FLAT, KEEP[:-1], 12.0)
    with pytest.raises(ValueError):
        label_run([float("nan")] * 20, KEEP, 12.0)
