"""Known answers for tools/memgen/plant.py (overlay plants for measure (b))."""
from tools.memgen.plant import make, overlay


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


def test_code_survives_line_clipping_on_long_messages():
    # dev6 messages are 600-1900 characters; WMTM's provider shows at most 200 characters of a line's content.
    # A fact placed at the end of the record could never be shown (0 of 55 facts on the dev6 runs), so the overlay
    # puts it first: a memory that shows the item's line, clipped, must show the code word.
    r = [dict(x, text=x["text"] + " filler" * 300) for x in recs()]
    ps = make(r, "s")
    o = overlay(r, ps)
    for p in ps:
        assert p["code"] in o[p["item"]]["text"][:200]
        assert all(w in o[p["callback"]]["text"][:200] for w in p["cue"])
        assert o[p["item"]]["text"].endswith(r[p["item"]]["text"])
