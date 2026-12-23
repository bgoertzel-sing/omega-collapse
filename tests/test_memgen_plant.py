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
