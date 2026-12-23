"""Known answers for tools/memgen/plant.py (overlay plants for measure (b))."""
import os
import sys

import pytest
from tools.memgen.plant import make, overlay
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
    # The fact sentence ends inside the line's first 90 characters, i.e. in the head that _clip keeps in every form:
    # cut (first n-1 characters + "…", n >= 120 in render_ranked) or head + " … " + request window.
    sys.path.insert(0, WMTM)
    from wmtm.context import _clip
    r = [dict(x, speaker="KXBZM", round=190, text=x["text"] + " " + " ".join(f"word{k} filler" for k in range(200)))
         for x in recs()]
    ps = make(r, "s")
    o = overlay(r, ps)
    for p in ps:
        whole = line(o[p["item"]])
        assert whole.find(". ") + 1 <= 90
        for n in (120, 160, 250, 400, 600):
            for terms in (None, {w: 1.0 for w in p["cue"]}, {"word150": 1.0, "word151": 1.0}, {"word199": 1.0}):
                assert p["code"] in _clip(whole, n, terms), (n, terms)
    # placed at the END instead, a code word is not hidden in principle: a request window that lands on it shows it
    end = "[round 9] A: " + " ".join(f"word{k} filler" for k in range(200)) + " Reference code ZQABCDEF."
    assert "ZQABCDEF" not in _clip(end, 400, None) and "ZQABCDEF" in _clip(end, 400, {"zqabcdef": 1.0})
