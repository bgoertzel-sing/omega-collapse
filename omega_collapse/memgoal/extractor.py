"""Agenda extractor (scoping-design-v2 s2, D loop step 1; order Do 2).

After each utterance ONE cheap LLM call (gpt-4o-mini, temperature 0) parses it into agenda atoms with provenance.
This is the harness's own extractor, not the WMTM semparse feed (so WMTM's 20/h cap does not apply).
`MockLLM` answers the same prompt deterministically for tests and mocked smoke runs.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field

from .agenda import KINDS, Agenda, Atom

PROMPT = """You maintain the agenda of a research discussion. Parse the UTTERANCE into agenda atoms.
Kinds: Proposal (a new idea or claim put forward), OpenQuestion (a question left open), Objection (to one proposal,
give its id as target), Prediction (a testable consequence of one proposal, target = its id), Link (the utterance
builds on an earlier turn or proposal: target = that T or P id), DeadEnd (a proposal the speaker declares abandoned
or refuted: target = its id). Use only ids listed below. Return JSON only: {{"atoms": [{{"kind": ..., "text": ...,
"target": ...}}]}}; text is one short sentence in your own words; omit target when it does not apply.
OPEN PROPOSALS:
{proposals}
RECENT TURNS:
{turns}
UTTERANCE ({tid}, speaker {speaker}):
<<<
{text}
>>>
"""


@dataclass
class Extracted:
    new: list = field(default_factory=list)        # atoms added to the agenda
    unified: list = field(default_factory=list)    # ids of existing atoms the utterance repeated
    links: list = field(default_factory=list)      # targets of every Link stated, new or repeated (related/stim)
    error: str = ""

    @property
    def n(self):
        return len(self.new) + len(self.unified)


class AgendaExtractor:
    def __init__(self, llm, agenda: Agenda | None = None, embedder=None, max_props=12, max_turns=6):
        self.llm, self.agenda, self.embedder = llm, agenda or Agenda(), embedder
        self.max_props, self.max_turns = max_props, max_turns
        self.recent = []            # [(T-id, speaker, text)]
        self.calls = 0

    def prompt(self, utt, tid):
        props = sorted(self.agenda.of("Proposal"), key=lambda a: a.id)[-self.max_props:]
        ps = "\n".join(f"{a.id} [{a.status}] {a.text}" for a in props) or "(none)"
        ts = "\n".join(f"{t} {s}: {x[:200]}" for t, s, x in self.recent[-self.max_turns:]) or "(none)"
        return PROMPT.format(proposals=ps, turns=ts, tid=tid, speaker=utt["speaker"], text=utt["text"])

    def extract(self, utt) -> Extracted:
        tid = f"T{utt['turn']}"
        out = Extracted()
        self.calls += 1
        try:
            raw = self.llm.complete(self.prompt(utt, tid), temperature=0, max_tokens=400)
            m = re.search(r"\{.*\}", raw, re.S)
            if not m:
                raise ValueError("no JSON object in the LLM reply")
            items = json.loads(m.group(0))["atoms"]
        except Exception as e:      # a bad parse costs this utterance's atoms, never the run
            items, out.error = [], f"{type(e).__name__}: {e}"
        known_turns = {t for t, _, _ in self.recent}
        for it in items if isinstance(items, list) else []:
            k, text, tgt = it.get("kind"), str(it.get("text") or "").strip(), it.get("target")
            if k not in KINDS:
                continue
            if k in ("Objection", "Prediction", "DeadEnd") and tgt not in self.agenda.atoms:
                continue
            if k == "Link" and tgt not in self.agenda.atoms and tgt not in known_turns:
                continue
            if k in ("Proposal", "OpenQuestion", "Objection", "Prediction") and not text:
                continue
            if k == "Link" and tgt not in out.links:
                out.links.append(tgt)               # a repeated Link is not novel but still links this turn
            same = self.agenda.unifies(k, text, self.embedder, target=tgt)
            if same:
                a = self.agenda.atoms[same]
                a.sti += 0.5
                a.last_round = utt["round"]
                if a.status == "stale":
                    a.status = "open"
                out.unified.append(same)
                continue
            atom = Atom(kind=k, id=self.agenda.new_id(k), text=text, target=tgt, speaker=utt["speaker"],
                        turn_id=tid, round=utt["round"], last_round=utt["round"])
            out.new.append(self.agenda.add(atom))
        self.recent.append((tid, utt["speaker"], utt["text"]))
        return out


class MockLLM:
    """Deterministic stand-in: reads cue phrases from the UTTERANCE block of the extractor prompt.

    Cues (case-insensitive): "I propose X." -> Proposal; "Question: X?" -> OpenQuestion; "Objection to P3: X." ->
    Objection; "Prediction for P3: X." -> Prediction; "building on T4" / "building on P2" -> Link; "P2 is a dead end"
    -> DeadEnd. Anything else yields no atoms.
    """
    name = "mock-extractor"

    def __init__(self):
        self.calls = 0

    def complete(self, prompt, **_):
        self.calls += 1
        m = re.search(r"<<<\n(.*)\n>>>", prompt, re.S)
        text = m.group(1) if m else ""
        atoms = []
        for x in re.findall(r"I propose (?:that )?([^.?!]+)", text, re.I):
            atoms.append({"kind": "Proposal", "text": x.strip()})
        for x in re.findall(r"Question: ([^?]+\?)", text, re.I):
            atoms.append({"kind": "OpenQuestion", "text": x.strip()})
        for k, cue in (("Objection", "Objection to"), ("Prediction", "Prediction for")):
            for t, x in re.findall(cue + r" (P\d+): ([^.?!]+)", text, re.I):
                atoms.append({"kind": k, "target": t.upper(), "text": x.strip()})
        for t in re.findall(r"building on ([TPQ]\d+)", text, re.I):
            atoms.append({"kind": "Link", "target": t.upper()})
        for t in re.findall(r"(P\d+) is a dead end", text, re.I):
            atoms.append({"kind": "DeadEnd", "target": t.upper()})
        return json.dumps({"atoms": atoms})


class OpenAIChatLLM:
    """gpt-4o-mini via the chat-completions API (key from OPENAI_API_KEY; never stored in the repo)."""

    def __init__(self, model="gpt-4o-mini", base_url=None):
        self.model = model
        self.url = (base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")) + "/chat/completions"
        self.calls = 0
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0}

    def complete(self, prompt, temperature=0, max_tokens=400, **_):
        body = json.dumps({"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
                           "response_format": {"type": "json_object"},
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json",
                                                      "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        self.calls += 1
        for k in self.usage:
            self.usage[k] += d.get("usage", {}).get(k, 0)
        return d["choices"][0]["message"]["content"]
