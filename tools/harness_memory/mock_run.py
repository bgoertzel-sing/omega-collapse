"""s1_run --mock with the memory-relevant parts of a real arm R run: real bge-small (sensors, agenda, WMTM recall, RAG
embedding), real WMTM, the v2_native drive core, and replies as long as the practice runs' (median 51 words, max 104:
results/memgen/practice/README_batch1.md, D5s_1). Offline, $0: only the chat replies are invented.

Usage: python -m tools.harness_memory.mock_run <s1_run arguments, with --mock v2_native>
FakeChat keeps every prompt it was sent (calls); a real client does not, so only the last one is kept here.
"""
from __future__ import annotations

import hashlib
import os
import random
import sys
from types import SimpleNamespace

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (REPO, os.path.join(REPO, "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

WORDS = ("data lab shared record folder backup access policy team review sample freezer label server script version "
         "student archive storage permission audit catalogue schema curator index note protocol instrument budget "
         "owner deadline checksum notebook metadata project repository quarterly draft rule exception").split()


class LastOnly(list):
    def append(self, x):
        self[:] = [x]


class LongReplies:
    """The mock's reply (cue phrase, planted fact) followed by filler words up to a length drawn per call."""

    def __init__(self, inner):
        self.inner, self.n = inner, 0

    def create(self, *a, **kw):
        r = self.inner.create(*a, **kw)
        m = r.choices[0].message
        if m.content.lstrip().startswith("{"):          # referee JSON
            return r
        self.n += 1
        rng = random.Random(int(hashlib.sha256(f"{self.n}|{m.content}".encode()).hexdigest()[:12], 16))
        want = max(20, min(78, round(rng.gauss(51, 10))))
        have = len(m.content.split())
        if have < want:
            m.content += " " + " ".join(rng.choice(WORDS) for _ in range(want - have)) + "."
        return r


def patch():
    import s1_mock
    from omega_harness import hive_endpoint as he
    from omega_harness.dthin import LazyR
    from simulation import llm_clients
    install0 = s1_mock.install

    def install(key=None, memory="recency"):
        url = install0(key, "wmtm")
        s1_mock.CHAT.inner.calls = s1_mock.CHAT.calls = LastOnly()
        comp = llm_clients.GPT_CLIENT.chat.completions
        llm_clients.GPT_CLIENT = SimpleNamespace(chat=SimpleNamespace(completions=LongReplies(comp)))
        llm_clients.client_embed = SimpleNamespace(embeddings=SimpleNamespace(create=lambda model, input:
            SimpleNamespace(data=[SimpleNamespace(embedding=he.bge_embed_fn(input))])))
        return url

    def lazy_r(out, model, *, seed, topic, drive_config):
        # embedder_factory / memory_factory None: BgeEmbedder and WMTMMemory with bge recall, as in a real run
        return LazyR(out, model, llm_factory=s1_mock.llm_factory, seed=seed, drive_config=drive_config, topic=topic)
    s1_mock.install, s1_mock.lazy_r = install, lazy_r


if __name__ == "__main__":
    from omega_harness import s1_run
    patch()
    if os.environ.get("HEAP_PROBE"):
        from tools.harness_memory import heap_probe
        heap_probe.start(os.environ["HEAP_PROBE"])
    sys.exit(s1_run.main(sys.argv[1:]))
