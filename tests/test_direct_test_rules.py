"""Every row of the direct test's decision tables (docs/DIRECT_TEST_PLAN.md sections 2-5), on made-up numbers."""
import pytest

from tools.direct_test import rules as R

BASE = [0.200, 0.202, 0.198, 0.201, 0.199, 0.200]
WIDE = [0.05, 0.35, 0.10, 0.30, 0.15, 0.25]


def up(d, base=BASE):
    return [v + d for v in base]


@pytest.mark.parametrize("x,y,ok,want", [
    (up(0.05), BASE, True, R.PASS),
    (up(0.05), BASE, False, R.JUMPING),
    (up(0.05, WIDE), WIDE, True, R.NOT_SHOWN),
    (up(0.05, WIDE), WIDE, False, R.NOT_SHOWN),
    (up(0.02), BASE, True, R.SMALL),
    (up(0.02), BASE, False, R.SMALL),
    (up(0.02, WIDE), WIDE, True, R.NO_ANSWER),
    (up(0.02, WIDE), WIDE, False, R.NO_ANSWER),
    (up(-0.02), BASE, True, R.NO_SIGN),
    (up(-0.02), BASE, False, R.NO_SIGN),
    (BASE, BASE, True, R.NO_SIGN),
    (up(0.03), BASE, True, R.PASS),          # exactly the margin counts as reaching it
])
def test_section_3_rows(x, y, ok, want):
    assert R.conclusion(R.compare(x, y), ok) == want


def test_compare_matches_a_hand_calculation():
    c = R.compare([1.0, 2.0, 3.0], [0.0, 1.0, 2.0])       # sd 1 in both, se sqrt(2/3), t 1.2247, df 4
    assert c["difference"] == pytest.approx(1.0)
    assert c["p_above_0"] == pytest.approx(0.1440, abs=5e-4)
    assert R.compare(up(0.05), BASE)["above_margin"] and not R.compare(up(0.0301), BASE)["above_margin"]


@pytest.mark.parametrize("x,y", [([0.1], BASE), (BASE, [0.1, float("nan")])])
def test_compare_refuses_missing_scores(x, y):
    with pytest.raises(ValueError):
        R.compare(x, y)


@pytest.mark.parametrize("eq,full,want,note", [
    (0.05, 0.05, R.PASS, None),
    (0.05, 0.01, R.PASS, R.NOT_ALL_TEXT),
    (0.01, 0.05, R.SMALL, R.TEXT_AMOUNT),
    (0.01, 0.01, R.SMALL, None),
])
def test_views(eq, full, want, note):
    r = R.with_views(R.compare(up(eq), BASE), R.compare(up(full), BASE), True)
    assert r == {"conclusion": want, "note": note}


@pytest.mark.parametrize("j,c,ok", [(0.08, 0.45, True), (0.081, 0.50, False), (0.05, 0.449, False), (0.2, 0.1, False)])
def test_guards(j, c, ok):
    assert R.guards(j, c, 0.50)["ok"] is ok


def test_section_4_decline():
    assert R.declines([0.05, 0.06, 0.04, 0.05, 0.05, 0.06])["declines"]
    assert not R.declines([0.05, -0.06, 0.04, -0.05, 0.05, -0.02])["declines"]
    assert not R.declines([-0.05, -0.06, -0.04])["declines"]


def test_q1_headline():
    assert "did lose diversity" in R.q1_headline(R.PASS, True, 0.05)
    plain = R.q1_headline(R.PASS, False, 0.05)
    assert "R was more diverse" in plain and "collapse" not in plain and "lose" not in plain
    assert R.REPLY_LENGTH in R.q1_headline(R.PASS, True, 0.029)
    assert R.REPLY_LENGTH in R.q1_headline(R.PASS, False, -0.01)
    assert R.REPLY_LENGTH not in R.q1_headline(R.PASS, True, 0.03)
    for c in (R.JUMPING, R.NOT_SHOWN, R.SMALL, R.NO_ANSWER, R.NO_SIGN):       # the length check changes no pass or fail
        assert R.q1_headline(c, True, 0.0) == R.q1_headline(c, True, 0.9) == f"Q1: {c}."


def test_q2_headline():
    def h(d):
        f, r = R.compare(up(d), BASE), R.compare(BASE, up(d))
        return R.q2_headline(R.conclusion(f, True), (f, r))
    assert "PASS" in h(0.05)
    assert "Goals not shown to add anything" in h(-0.01) and "random" not in h(-0.01)
    assert "random clearly better" in h(-0.05)


def test_stopped():
    assert R.stopped() == {"Q1": "Q1: not a pass: too much jumping.", "Q2": "Q2: no answer."}
