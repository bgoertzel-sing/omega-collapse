# Judge truncation: cause and fix (T0)

Task t-2026-12-22-omega-collapse-t0-continuity-judge, Do 4-5. $0: every judge call went to deepseek/deepseek-v4-flash-0731
on the hive endpoint. No OpenAI call. Logs hold token counts and finish reasons only; no reply text is stored.

## Cause

deepseek-v4-flash on the hive endpoint reasons before it answers, and the hidden reasoning tokens count against
max_tokens. Every truncated call where the reasoning count was logged spent the whole budget on reasoning and returned
no content:

- Re-judge with the request as before the fix (no reasoning_effort field; diag/omit_partial): 4 of 7 calls ended at
  the limit, as (reasoning, completion, content chars) = (8000, 8000, 0), (16000, 16000, 0), (8000, 8000, 0),
  (8000, 8000, 0).
- Calls that finished were also mostly reasoning: 5834 of 6118 completion tokens (diag/probes.jsonl, p0), and the
  JSON verdict itself is 67-800 tokens.
- The reasoning length is not stable at temperature 0. The same prompt gave 2306, 2978 and 3858 reasoning tokens
  with reasoning_effort "low" (probes p2_*).

The judge's reply format was not the cause of these truncations: the content was empty when they hit the limit. The
old logs had no reasoning field. The S1-OpenAI final run at 32000/64000 still truncated 8 of 63 calls (3 at 64000),
which fits the same runaway.

## What was tried (decision rule stated in a progress line before the results)

- reasoning_effort "low": the reasoning still ran away, 2 of 22 calls at 8000/8000 reasoning tokens
  (diag/low_partial). A reasoning token cap ({"reasoning": {"max_tokens": 2000}}) is not honoured by the endpoint:
  3858 reasoning tokens (probe p2_lowcap).
- reasoning_effort "none": 0 reasoning tokens on every call. This is the setting the agents already use on this
  endpoint (omega_harness/hive_endpoint.py). It is the fix.

The rule fixed before the results was: low if its finish=length share is at most 2% with no skipped pair, otherwise
none. Low failed (2/22), so the fix is none.

## Fix (omega_collapse/eval/judge_runs.py)

- openai_compatible_llm sends "reasoning_effort": JUDGE_REASONING_EFFORT = "none" in the request body. The CLI flag
  --reasoning-effort overrides it; "omit" sends the old body exactly (tests/test_judge_reasoning.py checks the old
  body byte for byte).
- The log now records the reasoning tokens, the content length and the effort used for each call.
- Unchanged: the prompt (judge.py PROMPT_TEMPLATE, criteria, rubric), parse_verdict and scoring, the model,
  temperature 0, max_tokens 8000 with one retry at 16000, and the refusal of a twice-truncated reply. judge.py has no
  diff (see below).

## Before and after (summary.json, from summarize.py)

| judge run | budget | calls | finish=length | share | pairs skipped |
|---|---|---|---|---|---|
| 12-21 dev look, full runs (prefreeze attempt 3) | 8000/16000 | 84 | 36 | 42.9% | 8 |
| 12-21 dev look, equalized (prefreeze step 2) | 8000/16000 | 80 | 29 | 36.3% | 6 |
| S1-OpenAI arms final judge | 32000/64000 | 63 | 8 | 12.7% | 3 |
| S1-OpenAI re-judge, old request (stopped after 7 calls) | 8000/16000 | 7 | 4 | 57% | - |
| **S1-OpenAI re-judge with the fix (none), all pairs** | 8000/16000 | **61** | **1** | **1.64%** | **0** |

After the fix, all 30 pairs × 2 orders = 60 prompts were judged, plus 1 retry. The one finish=length was a content
reply: 0 reasoning, 42,527 characters of content, on the B_s1/P_s1 window-11 pair. That pair's excerpt makes the judge
list hundreds of "ideas". It finished at the 16000 retry, so no pair was skipped. The same prompt finished below 8000
tokens in 3 of 3 separate probes (p3_*).

The re-judge ran as three arm subsets in parallel (results/judge_trunc/rejudge.py --subset A|Dthin|P). Each subset
holds that arm's runs and B_s0/B_s1. plan_pairs gives the same pairs as one run over all 8 runs: ARM_sK with B_sK for
each window. So the 60 prompts are those of one full run. HTTP 429s from the shared endpoint were retried outside the
judge; they raise before any reply exists and are not judge calls.

## Not part of the acceptance, but open

Without reasoning the judge's scores move (after_scores_per_run in summary.json against
results/s1_oa_arms/runs/*/judge.json). For example, D-thin quality is 2.70/2.65 now against 3.55/3.17 before, and
B is 1.57/1.98 against 1.95/3.15. The idea counts change much more: P_s1 now gets 182 "ideas" per excerpt, against
32.9 before. Without reasoning the judge lists items it would otherwise have merged. The rubric and question are the
same, but judge numbers from before and after the fix are not comparable. The S0c repeatability (exact 0.94) was
measured with reasoning on. Whether S2 uses "none" (this fix) or another budget is for andy/cos to confirm.

## Files

- after_none/{A,Dthin,P}/judge_log.jsonl and judge_all.json: the re-judge with the fix.
- diag/omit_partial, diag/low_partial/*, diag/low_429, diag/none_429: partial diagnostic runs (the *_429 runs were
  stopped by endpoint rate limits before the retrying driver existed).
- diag/probes.jsonl: single-prompt probes (token counts only).
- rejudge.py, summarize.py: the commands. summary.json: the table above.
