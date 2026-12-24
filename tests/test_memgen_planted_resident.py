"""Planted records in tools/memgen/replay.py read_resident (cos answer 1 on the practice batch-1 task, 12-24;
MEMGEN_SPEC.md s1): a planted record is resident if its OWN mapped item holds its code word, else if an item mapped to
NO record (e.g. a MemoryCluster item) holds it, each such item counting for at most one planted record in transcript
order. An item mapped to another record never counts. So |resident| <= n_items always (measures.over_cap refuses
otherwise). The first version counted a planted record whenever its code word was anywhere in the held text, so an
item that quotes the code made one item count as two records (D2s_1, D3s_1: over_cap refused the log)."""
from tools.memgen.measures import over_cap
from tools.memgen.replay import line, read_resident, tables

A, B = "ZQABCDEF", "ZQGHIJKL"


def recs():
    return [{"round": 1, "speaker": "K", "text": f"The lattice code is {A}. It holds."},                 # 0 planted
            {"round": 2, "speaker": "O", "text": f"I keep coming back to {A} and what it meant."},     # 1 quotes 0
            {"round": 3, "speaker": "O", "text": f"The beacon code is {B}. Noted."},                  # 2 planted
            {"round": 4, "speaker": "K", "text": "an unrelated reply."}]                              # 3


def read(items, codes):
    full, _ = tables(recs())
    res, unm = read_resident(items, full, codes)
    log = [{"agent": "K", "turn": 4, "heard": [0, 1, 2, 3], "resident": sorted(res), "shown": [], "n_items": len(items)}]
    over_cap(log)                                   # raises if resident > n_items
    return res, unm


def test_item_quoting_another_records_code_does_not_make_the_plant_resident():
    rs = recs()
    assert read([line(rs[1])], {0: A}) == ({1}, 0)          # the first version gave {0, 1} from one item


def test_own_item_holds_the_code():
    rs = recs()
    assert read([line(rs[0]), line(rs[1])], {0: A}) == ({0, 1}, 0)


def test_own_item_cut_before_its_code():
    long = {"round": 1, "speaker": "K", "text": "word " * 130 + f"and the code is {A}."}
    rs = [long] + recs()[1:]
    full, _ = tables(rs)
    cut = long["text"][:600]                         # WMTM keeps 600 characters: maps to record 0, no code word
    assert A not in cut
    assert read_resident([cut], full, {0: A}) == (set(), 0)
    assert read_resident([cut, f"MemoryCluster wmtm-enrich: {A} lattice"], full, {0: A}) == ({0}, 1)   # rule 3


def test_cluster_item_with_one_code():
    assert read([f"MemoryCluster wmtm-enrich: lattice {A}"], {0: A, 2: B}) == ({0}, 1)


def test_cluster_item_with_two_codes_counts_for_one_plant_in_transcript_order():
    both = f"MemoryCluster wmtm-enrich: {A} and {B}"
    assert read([both], {0: A, 2: B}) == ({0}, 1)
    assert read([both, both], {0: A, 2: B}) == ({0, 2}, 2)
    assert read([both, line(recs()[2])], {0: A, 2: B}) == ({0, 2}, 1)       # 2 by its own item, 0 by the cluster


def test_pending_own_turn_quoting_a_code_does_not_count():
    rs = recs()
    own = {"round": 5, "speaker": "K", "text": f"So {A} and {B} still stand."}
    full, _ = tables(rs + [own])
    assert read_resident([own["text"]], full, {0: A, 2: B}) == ({4}, 0)   # held as bare assistant text, mapped to 4
