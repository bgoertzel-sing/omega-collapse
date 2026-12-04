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
