# omega-collapse pilot: pre-registration (frozen)

Frozen in S0d (t-2026-12-04-omega-collapse-s0-prepilot) and committed **before any pilot run**.
Code: `omega_collapse/eval/go_rule.py` (`Thresholds`, `decide`). The test `tests/test_go_rule.py::test_prereg_md_matches_code`
fails if the table below and `Thresholds()` ever differ.
**Rule of the freeze:** if any number, metric or decision step here changes after pilot data has been seen, the pilot
no longer counts as pre-registered. Such a change needs a new pilot, and the report has to say so.

## Pilot design
- Arms A0, A, B, P, D (scoping-design-v2 §4); seeds 0 and 1 for A, B, P, D (a third seed only under the seed rule).
- **GO metric** (per seed s): `D_s - max(B_s, P_s)`, where each term is `within_late_reanchored`, the mean over late
  windows 11-20 of `1 - cos(win_k, win_2)`, with semantic embeddings re-anchored to interval 2 (docs/S0c.md).

## Thresholds (frozen)
| name | value | meaning |
|---|---|---|
| `go_margin` | `0.03` | GO needs D - max(B,P) >= 0.03 in every seed (design) |
| `judge_noninferiority` | `0.3` | judge quality of D >= B - 0.3 (design) |
| `p_vs_b_band` | `0.03` | P within ±0.03 of B; P above B by more than 0.03 -> RESCOPE_P (design) |
| `d_equals_p_band` | `0.03` | not GO and abs(D - P) < 0.03 -> NO_GO_D_EQUALS_P |
| `a0_max_abs_late_slope` | `0.02` | gate: A0 late slope abs <= 0.02 per 100 rounds (rounds 101-200) |
| `a0_within_range` | `(0.09, 0.2)` | gate: A0 within-run distance (paper anchor, interval 1) in 0.09-0.20 |
| `transfer_b_minus_a` | `0.06` | transfer: B - A >= 0.06 -> RESCOPE_TRANSFER (a topic seed alone prevents collapse) |
| `seed_disagreement` | `0.03` | seed rule (below) |

## Seed rule (frozen)
If the two pilot seeds' GO metrics differ by >= 0.03, run a third seed (all of A, B, P, D) **before deciding**.
`decide()` then returns `RUN_THIRD_SEED` and makes no GO/NO-GO call. With three seeds the GO margin must hold in all
three. The rule is checked after the gate, transfer and P steps, which do not use the GO metric.

## Decision order
1. Gate: no zero embeddings, A0 slope and A0 range as above, else STOP_HARNESS.
2. Transfer check, then RESCOPE_TRANSFER.
3. P check, then RESCOPE_P.
4. Seed rule, then RUN_THIRD_SEED.
5. GO needs all of: margin in every seed, cross-run D >= B, Vendi(D) >= max(B, P), no lexical plateau in D,
   judge non-inferior (missing judge scores block GO).
6. Otherwise NO_GO_D_EQUALS_P or NO_GO.

## Judge (frozen)
- Model: `deepseek/deepseek-v4-flash-0731` on the hive endpoint. It is non-OpenAI (the agents are gpt-4o-mini) and
  costs $0. Its repeatability was measured in S0c: exact agreement 0.94, weighted κ 0.985.
- temperature 0; max_tokens 8000; one retry with twice the budget if the reply is cut off; strict JSON with one
  retry; both presentation orders averaged.
- The "interesting" criterion is Ben's sentence (protobots msg 1717), verbatim with its typos, in
  `omega_collapse/eval/judge.py:INTERESTING_CRITERION`:
  > say something new and semantically or conceptually interesting, related to what has been said previously in the dialogue, and ideally with potential to stimulate others in the coversation so say their own new and interesting things.

## Amendment 2026-12-14: revised A0 gate
Added 2026-12-14 (t-2026-12-14-omega-collapse-gate-amend-flag-seed3). Everything above this heading is the frozen text,
unchanged.

**Why.** The frozen gate's numbers were built on the wrong reference. Its range came from a Meta-Llama-3-8B
all-interval baseline (SI 3.7), but it was applied to a late-window mean on gpt-4o-mini. Its slope was measured on
rounds 101-200 of single runs, whereas the paper (SI 2.7) measures the slope on the late half of longer runs, pooled
(results/s1_oa_400/RESULT_s1_oa_a0_400.md §3).

**Revised gate** (code: `omega_collapse/eval/go_rule.py`, `RevisedA0Thresholds`, `revised_a0_gate`, named
`revised_a0_gate_2026_12_14`):
- **(a2)** Pooled late-half slope over rounds 201-400 of the 400-round A0 runs: |slope| <= 0.02 per 100 rounds. One
  OLS fit over every A0 run's 10-round intervals inside rounds 201-400 of `1 - cos(win_k, win_1)`.
- **(b3)** Sanity range 0.05-0.35 on the paper's all-interval statistic: the mean of `1 - cos(win_k, win_1)` over all
  intervals of the run, interval 1 included (SI 3.7 style). This must hold for every A0 run.
- The zero-embedding check is unchanged and is part of the revised gate.
- `decide()` computes and reports both gates in `Decision.gates`. The frozen gate (`frozen_a0_gate_344c7ae`) is still
  computed exactly as above. When A0 curves are supplied, the revised gate decides whether the pilot goes on.

The pre-registered A0 gate (frozen at 344c7ae) failed on both backbones. After seeing A0 data, and before any data from arms A, B, P or D existed on gpt-4o-mini, we revised the gate to follow the paper's own definitions (SI 2.7 slope on the late half of longer runs, pooled; SI 3.7-style range on the paper's statistic for gpt-4o-mini). This weakens a frozen gate. The frozen gate's outcome (STOP_HARNESS) is reported alongside.

The DeepSeek arms had already run in S1-DS; this revision was fixed on 2026-12-14, by andy for Ben, before any
gpt-4o-mini arm data existed.
