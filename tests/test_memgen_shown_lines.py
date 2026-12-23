"""Shown records from the context text, line by line (answer 3 to t-2026-12-22-omega-collapse-memgen-spec): a line that
ends in an ellipsis is matched by its full visible prefix, a head … window line by both parts, and a line that fits more
than one record is ambiguous, never a match. Lines are made with WMTM's own _clip where the checkout is available."""
import os
import sys

import pytest
from tools.memgen.replay import ctx_lines, line, line_fits, map_shown_lines, norm, tables

WMTM = os.environ.get("WMTM_PATH", "/hive/protocosmo/work/wmtm-65cb77a")


def rec(r, s, text):
    return {"round": r, "speaker": s, "text": text}


def forms(recs):
    full, _ = tables(recs)
    return [full[("", i)] for i in range(len(recs))]


def ctx(*contents):
    return "[WMTM Active Working Memory (3 items, showing top 3, cycle 1)]\n" + "\n".join(
        f"  [recalled from=ep-note-x age=0m rel=0.90] {c}" for c in contents)


LONG = "Opening sentence here. " + " ".join(f"word{i}" for i in range(120)) + " the godwit harmonics end."


def test_ctx_lines_strip_the_tag_and_skip_headers():
    assert ctx_lines(ctx("[round 1] A: hi", "[round 2] B: yo")) == ["[round 1] A: hi", "[round 2] B: yo"]
    focus = "  [recent focus] high attention, not matched to this request (not evidence for it):"   # WMTM _FOCUS_LABEL
    assert ctx_lines(ctx("[round 1] A: hi") + "\n" + focus + "\n  [recalled from=x age=0m] [round 2] B: yo") == [
        "[round 1] A: hi", "[round 2] B: yo"]


def test_plain_clipped_line_is_matched_by_its_full_visible_prefix():
    recs = [rec(1, "A", LONG), rec(1, "B", "short")]
    shown_line = line(recs[0])[:199].rstrip() + "\u2026"
    assert map_shown_lines(ctx(shown_line, line(recs[1])), forms(recs), 2) == ({0, 1}, 0, 0)


def test_head_window_line_needs_both_parts():
    recs = [rec(3, "A", LONG)]
    whole = norm(line(recs[0]))
    head, window = whole[:40], whole[300:360]
    assert line_fits(head + " \u2026 " + window + "\u2026", whole)
    assert not line_fits(head + " \u2026 not in the record at all\u2026", whole)


def test_shared_prefix_is_ambiguous_not_a_match():
    recs = [rec(4, "A", LONG + " one"), rec(4, "A", LONG + " two")]
    shown_line = line(recs[0])[:199].rstrip() + "\u2026"
    assert map_shown_lines(ctx(shown_line), forms(recs), 2) == (set(), 1, 0)


def test_only_records_before_the_read_are_candidates():
    recs = [rec(4, "A", LONG + " one"), rec(4, "A", LONG + " two")]
    shown_line = line(recs[0])[:199].rstrip() + "\u2026"
    assert map_shown_lines(ctx(shown_line), forms(recs), 1) == ({0}, 0, 0)


def test_line_of_no_record_is_unmatched():
    recs = [rec(1, "A", "hello")]
    assert map_shown_lines(ctx("[round 9] Z: something else"), forms(recs), 1) == (set(), 0, 1)


@pytest.mark.skipif(not os.path.isdir(os.path.join(WMTM, "wmtm")), reason="no WMTM checkout")
def test_lines_made_by_wmtm_clip_match_their_record():
    sys.path.insert(0, WMTM)
    from wmtm.context import _clip
    recs = [rec(5, "A", LONG), rec(5, "B", "Another message. " + " ".join(f"other{i}" for i in range(80)))]
    whole = line(recs[0])
    for terms in (None, {"harmonics": 1.0, "godwit": 1.0}):
        shown_line = _clip(whole, 200, terms)
        assert map_shown_lines(ctx(shown_line), forms(recs), 2) == ({0}, 0, 0), shown_line
    assert " \u2026 " in _clip(whole, 200, {"harmonics": 1.0, "godwit": 1.0})   # the head … window form was exercised


def test_item_stored_shortened_and_shown_whole_matches_its_record():
    recs = [rec(81, "K", LONG + " (the \"reversed proposer\" it's)")]
    stored = line(recs[0])[:150]                       # no ellipsis: the item itself is the shortened text
    assert map_shown_lines(ctx(stored), forms(recs), 1) == ({0}, 0, 0)
    assert map_shown_lines(ctx(stored[:40]), forms(recs), 1) == (set(), 0, 1)   # too short to be taken as a prefix


def test_apostrophe_escaped_by_display_still_matches():
    recs = [rec(81, "K", 'Start. it\'s the "reversed proposer" ' + " ".join(f"w{i}" for i in range(60)))]
    shown = 'it\\\'s'.join(line(recs[0]).replace('"', '\\"').split("it's"))[:199] + "\u2026"
    assert "\\'" in shown
    assert map_shown_lines(ctx(shown), forms(recs), 1) == ({0}, 0, 0)
