# S0b: per-agent WMTM memory (arm C), agenda extractor, thin goal (D) controller

Order t-2026-12-04-omega-collapse-s0-memgoal; design: scoping-design-v2.md section 2 ("Arms", "D's per-turn loop",
"Ben's goal as goal atoms").

| piece | file | design ref |
|---|---|---|
| per-agent WMTM, arm C | `omega_collapse/memgoal/wmtm_memory.py` | s2 Arms row C; order Do 1 |
| agenda atoms, STI, DeadEnd | `omega_collapse/memgoal/agenda.py` | s2 D loop step 1 |
| extractor (gpt-4o-mini / mock) | `omega_collapse/memgoal/extractor.py` | s2 D loop step 1 |
| new / related / stim, Vendi + divergence detector | `omega_collapse/memgoal/scores.py` | s2 scores; step 2; s1 metric definitions |
| move menu, priors, task templates | `omega_collapse/memgoal/moves.py` | s2 step 3, goal atoms |
| thin D ranker, collapse mode, one redo | `omega_collapse/memgoal/controller.py` | s2 steps 3-5, goal atoms |
| mocked smoke (C, D) | `omega_collapse/memgoal/smoke.py` | order Acceptance 1 |

Run: `python3 -m unittest discover -s tests -t .` (25 tests, stdlib only, no network);
`python3 -m omega_collapse.memgoal.smoke --arm D --rounds 10 --out runs/smoke-D`.
WMTM: `deps/wmtm` at the commit in docs/PINS.md, or `WMTM_PATH`.

Choices the scoping note leaves open (made here, all configurable):
- need(New) = 1 - mean(new) clipped to [0, 1] (new is in [0, 2]); a need with no history is 0.5.
- need(Stimulate) = 1 - mean(stim / 2) over the agent's last 5 turns whose stim is final.
- Predicts priors: only DevelopNeglected/New = 0.6 is in the note; the others are in `moves.PRIORS`. Online update:
  running mean with prior weight 2, outcomes New = min(new, 1), Related = related, Stimulate = stim / 2.
- Ranking: Pareto front over need_g x strength(m, g), then the largest sum; ties by menu order, then ids.
- "Unify with an existing atom": same kind and same normalised text, or embedding cos >= 0.9.
- Distant clusters (ConnectClusters): the two live proposals with the lowest embedding cosine (no PeTTaChainer/PLN
  link yet; S2). The visited-regions map is not built in S0b.
- Collapse thresholds default to None (detector off) until the arm-A pilot medians exist.
- Agent memory: every utterance an agent hears is appended to ITS journal and observed by ITS WMTM; D queries memory
  with the move's task, C with the last utterance.
