"""Record-to-item mapping in tools/memgen/replay.py is one-to-one (review 1, F1): records that share a 40-character
opening must not make one held item count as two records, and the cap counts items."""
import pytest
from tools.memgen.measures import over_cap, recency
from tools.memgen.replay import CLIP, esc, line, map_items, map_shown, tables


def recs():
    same = "the static condenses into a tighter lattice, the flicker resolving"
    return [{"round": 5, "speaker": "K", "text": same + " into one shape."},          # 0
            {"round": 5, "speaker": "O", "text": "an unrelated reply."},               # 1
            {"round": 5, "speaker": "K", "text": same + " into another shape."}]      # 2: same 40-char opening as 0


def test_one_item_maps_to_one_record_despite_shared_opening():
    rs = recs()
    full, _ = tables(rs)
    assert map_items([line(rs[0])], full) == ({0}, 0)
    assert map_items([line(rs[2])], full) == ({2}, 0)
    assert map_items([line(rs[0]), line(rs[2])], full) == ({0, 2}, 0)


def test_non_record_items_are_counted_unmapped():
    rs = recs()
    full, _ = tables(rs)
    assert map_items(["a derived belief", line(rs[1])], full) == ({1}, 1)


def test_identical_lines_are_shared_out_not_doubled():
    rs = [{"round": 1, "speaker": "A", "text": "same"}, {"round": 1, "speaker": "A", "text": "same"}]
    full, clipped = tables(rs)
    assert map_items([line(rs[0])], full) == ({0}, 0)                 # one item, one record
    assert map_items([line(rs[0])] * 2, full) == ({0, 1}, 0)
    assert map_shown(line(rs[0]), clipped, {1}) == {1}                # shown once: the held one
    assert map_shown(line(rs[0]) + "\n" + line(rs[0]), clipped, set()) == {0, 1}


def test_shown_uses_the_clipped_form_and_whitespace_is_normalised():
    rs = recs()
    _, clipped = tables(rs)
    ctx = "  [belief age=1] " + line(rs[2])[:CLIP].replace(" ", "\n ", 1)
    assert map_shown(ctx, clipped, set()) == {2}


def test_wmtm_escaped_contents_map_to_their_record():
    rs = [{"round": 2, "speaker": "O", "text": 'the "errors" are ' + "not errors " * 30}, {"round": 2, "speaker": "K", "text": "x"}]
    full, clipped = tables(rs)
    assert map_items([esc(line(rs[0]))], full) == ({0}, 0)
    assert map_shown("[b] " + esc(line(rs[0]))[:CLIP], clipped, set()) == {0}


def test_own_turn_held_as_bare_text_maps_once():
    rs = recs()
    full, clipped = tables(rs)
    assert map_items([rs[2]["text"]], full) == ({2}, 0)
    assert map_items([rs[2]["text"], line(rs[2])], full) == ({2}, 1)       # two items, one record: never two records


def test_item_stored_shortened_maps_to_its_record():
    rs = [{"round": 3, "speaker": "K", "text": "word " * 200}, {"round": 3, "speaker": "O", "text": "word " * 199 + "end"}]
    full, _ = tables(rs)
    assert map_items([rs[0]["text"][:600]], full) == ({0}, 0)
    assert map_items([rs[0]["text"][:600], rs[1]["text"][:600]], full) == ({0, 1}, 0)
    assert map_items(["word " * 10], full) == (set(), 1)                 # too short to tell apart: not guessed


def test_exactly_60_items_is_not_over_cap_and_more_resident_than_items_is_refused():
    h = list(range(100))
    ok = [{"agent": "A", "turn": 100, "heard": h, "resident": h[-60:], "shown": h[-10:], "n_items": 60}]
    assert over_cap(ok) == [] and recency(ok) == {"A": 1.0}
    bad = [dict(ok[0], resident=h[-61:])]                              # the old 40-character mapping could do this
    with pytest.raises(ValueError):
        over_cap(bad)
    assert len(over_cap([dict(ok[0], n_items=61)])) == 1
