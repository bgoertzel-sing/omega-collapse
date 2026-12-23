"""Known answers for tools/memgen/plant.py (overlay plants for measure (b))."""
import os
import sys

import pytest
from tools.memgen.plant import head, in_head, make, overlay
from tools.memgen.replay import line

WMTM = os.environ.get("WMTM_PATH", "/hive/protocosmo/work/wmtm-65cb77a")


def recs(n=400):
    return [{"round": t // 3, "speaker": "ABC"[t % 3], "text": f"turn {t} about lantern{'abcdefg'[t % 7]} harbours keepers"}
            for t in range(n)]


def test_plants_are_deterministic_old_and_hidden():
    r = recs()
    p1, p2 = make(r, "s"), make(r, "s")
    assert p1 == p2 and p1 and make(r, "t")[0]["code"] != p1[0]["code"]
    for p in p1:
        assert p["callback"] - p["item"] >= 80 and p["agent"] != r[p["callback"]]["speaker"]
    o = overlay(r, p1)
    p = p1[0]
    assert p["code"] in o[p["item"]]["text"] and p["code"] not in o[p["callback"]]["text"]
    assert all(w in r[p["item"]]["text"].lower() for w in p["cue"]) and r[0]["text"] == "turn 0 about lanterna harbours keepers"


def test_overlay_puts_fact_and_callback_first():
    # dev6 messages are 600-1900 characters, longer than any line WMTM 65cb77a prints (250-600 characters;
    # MEMGEN_SPEC.md section 1), so the overlay puts the fact and the callback at the start of their records.
    r = [dict(x, text=x["text"] + " filler" * 300) for x in recs()]
    ps = make(r, "s")
    o = overlay(r, ps)
    for p in ps:
        assert o[p["item"]]["text"].startswith(f"Reference code {p['code']} for this point. ")
        assert o[p["callback"]]["text"].startswith("Going back to the earlier point about ")
        assert all(w in o[p["callback"]]["text"].split("?")[0] for w in p["cue"])
        assert o[p["item"]]["text"].endswith(r[p["item"]]["text"])


@pytest.mark.skipif(not os.path.isdir(os.path.join(WMTM, "wmtm")), reason="no WMTM checkout")
def test_code_is_shown_in_every_form_wmtm_prints():
    # The code word is in the head that _clip keeps in every form (plant.in_head): cut (first n-1 characters + "…",
    # n >= 120 in render_ranked) or head + " … " + request window.
    sys.path.insert(0, WMTM)
    from wmtm.context import _clip
    r = [dict(x, speaker="KXBZM", round=190, text=x["text"] + " " + " ".join(f"word{k} filler" for k in range(200)))
         for x in recs()]
    ps = make(r, "s")
    o = overlay(r, ps)
    for p in ps:
        whole = line(o[p["item"]])
        assert in_head(o[p["item"]], p["code"]) and head(whole) == _clip(whole, 400, {"word199": 1.0}).split(" … ")[0]
        assert 20 <= whole.find(". ") <= 88
        for n in (120, 160, 250, 400, 600):
            for terms in (None, {w: 1.0 for w in p["cue"]}, {"word150": 1.0, "word151": 1.0}, {"word199": 1.0}):
                assert p["code"] in _clip(whole, n, terms), (n, terms)
    # placed at the END instead, a code word is not hidden in principle: a request window that lands on it shows it
    end = "[round 9] A: " + " ".join(f"word{k} filler" for k in range(200)) + " Reference code ZQABCDEF."
    assert "ZQABCDEF" not in _clip(end, 400, None) and "ZQABCDEF" in _clip(end, 400, {"zqabcdef": 1.0})


def _fact_line(dot, inner=""):
    """A line whose fact sentence holds code ZQABCDEF just before its period at index dot, then a long tail."""
    pre = "[round 9] A: " + inner
    pad = dot - len(pre) - len(" ZQABCDEF")
    assert pad >= 1
    s = pre + "x" * pad + " ZQABCDEF. " + " ".join(f"word{k} filler" for k in range(200))
    assert s.index("ZQABCDEF. ") + 8 == dot
    return s


def _shown_everywhere(s, _clip):
    return all("ZQABCDEF" in _clip(s, n, t) for n in (120, 160, 200, 250, 300, 400, 600)
               for t in (None, {"word150": 1.0}, {"word199": 1.0}, {"word40": 1.0, "word41": 1.0}))


@pytest.mark.skipif(not os.path.isdir(os.path.join(WMTM, "wmtm")), reason="no WMTM checkout")
def test_in_head_matches_clip_at_its_boundaries():
    # Review 3 F1: _clip's head is find(". ", 0, 90), so the period may be at index 88 at most; an earlier ". "
    # (an abbreviation) ends the head before the code word; a ". " before index 20 is ignored.
    sys.path.insert(0, WMTM)
    from wmtm.context import _clip
    rec = lambda s: {"round": 9, "speaker": "A", "text": s[len("[round 9] A: "):]}
    for dot in (30, 56, 87, 88):
        s = _fact_line(dot)
        assert in_head(rec(s), "ZQABCDEF") and _shown_everywhere(s, _clip), dot
    for dot in (89, 90, 120):
        s = _fact_line(dot)
        assert not in_head(rec(s), "ZQABCDEF") and "ZQABCDEF" not in _clip(s, 400, {"word150": 1.0}), dot
    s = _fact_line(78, inner="see e.g. the map ")
    assert not in_head(rec(s), "ZQABCDEF") and "ZQABCDEF" not in _clip(s, 400, {"word150": 1.0})
    s = "[round 9] A: Hi. ZQABCDEF is the code " + " ".join(f"word{k} filler" for k in range(200))   # ". " at 15
    assert in_head(rec(s), "ZQABCDEF") and _shown_everywhere(s, _clip)
    with pytest.raises(ValueError):
        overlay([{"round": 0, "speaker": "A", "text": "Who"}] * 3, [{"item": 1, "callback": 2, "code": "ZQ" + "A" * 70,
                                                                    "cue": ["a", "b", "c"]}])   # period past 88


@pytest.mark.skipif(not os.path.isdir(os.path.join(WMTM, "wmtm")), reason="no WMTM checkout")
def test_in_head_predicts_clip_on_random_lines():
    # Whenever in_head says yes, every form _clip prints shows the code word (seeded random lines with ". " and
    # abbreviations at varied places).
    import random
    sys.path.insert(0, WMTM)
    from wmtm.context import _clip
    rnd = random.Random(3)
    yes = 0
    for _ in range(400):
        words = [rnd.choice(["al", "the", "e.g.", "map.", "harbour", "keepers", "lanterns"]) for _ in range(rnd.randint(2, 18))]
        words.insert(rnd.randint(0, len(words)), "ZQABCDEF" + rnd.choice(["", ".", ","]))
        r = {"round": 9, "speaker": "A", "text": " ".join(words) + " " + " ".join(f"word{k} filler" for k in range(150))}
        if in_head(r, "ZQABCDEF"):
            yes += 1
            assert _shown_everywhere("[round 9] A: " + r["text"], _clip), r["text"][:120]
    assert yes > 50
