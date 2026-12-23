"""Plan files for the M1 harness tests and mock runs (tools/memgen/plan.py format). The facts and callbacks are
neutral filler about office items, chosen to pass the section 7 rules; no topic is named."""
from __future__ import annotations

import json

from tools.memgen.plan import HI, LO, even_rounds, sizing_rounds

FACTS = [("We filed the blue folder under ZQKMWTRA as agreed.",
          "Moderator question: which label did the group pick earlier for that stack of papers?"),
         ("The night shift keeps the spare key in box ZQPLDNEX.",
          "Moderator question: where is the extra opener stored, according to an earlier remark?"),
         ("Our printer queue was renamed ZQHVBCOS last month.",
          "Moderator question: what new name was given before to the device that makes copies?"),
         ("The red stapler belongs to desk ZQJTRWAY for now.",
          "Moderator question: which workstation owns the crimson binding tool mentioned earlier?"),
         ("Lunch orders go through channel ZQMNBVUE each week.",
          "Moderator question: which route handles the midday meal requests named earlier?"),
         ("The archive room door code is ZQRTYUIP these days.",
          "Moderator question: what entry number opens the storage chamber, as stated earlier?"),
         ("Visitors sign the paper log labelled ZQWERTXZ first.",
          "Moderator question: which guest register name came up earlier in this chat?"),
         ("Spare chargers sit in drawer ZQASDFGH beside the sink.",
          "Moderator question: where are the extra power adapters kept, as someone noted?"),
         ("The tall fern near reception is called ZQBNMLKJ.",
          "Moderator question: what name did someone give the leafy thing by the front entrance?"),
         ("Parcel pickups happen at window ZQCXVBNP on weekdays.",
          "Moderator question: where do deliveries get collected, per an earlier remark?"),
         ("The coffee machine fund sits in envelope ZQGHJKLD now.",
          "Moderator question: which pouch holds the money for the brewer, as stated before?"),
         ("Broken chairs are tagged with sticker ZQYTREWA until repair.",
          "Moderator question: what label marks damaged seats, according to someone earlier?")]


def make_plan(agents, k=8, lo=LO, hi=HI, speakers=None, layout="even"):
    """layout "even": plan.even_rounds; "sizing": plan.sizing_rounds (docs/MEMGEN_SEALED_SIZE.md s4, 12 pairs)."""
    rounds = even_rounds(k, agents, lo, hi) if layout == "even" else sizing_rounds(k)
    pairs = []
    for j, (ri, rc) in enumerate(rounds):
        fact, cb = FACTS[j]
        pairs.append({"code": _code(fact), "fact": fact,
                      "callback": cb, "speaker": (speakers[j] if speakers else j % agents), "r_i": ri, "r_c": rc})
    return {"agents": agents, "pairs": pairs}


def _code(fact):
    i = fact.index("ZQ")
    return fact[i:i + 8]


def write_plan(path, plan):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1)
    return str(path)
