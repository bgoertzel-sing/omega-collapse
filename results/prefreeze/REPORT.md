# omega-collapse pre-freeze (t-2026-12-21-omega-collapse-prefreeze): INCOMPLETE

## Summary
The order asked for two things. First, the on-topic margin m from the S1-OpenAI A/B runs, committed before any C/R/D2 metric. Second, one look at the S2 eval metrics on DeepSeek, pilot topic, for B,P,R,D2g seeds 0 and 1. Part 1 is done: m = 2*sd(B) = 0.0385 (UAE-Large-V1), committed in c4016a8/5e5f537 before any metric.

Part 2 is NOT done, and there is no metric table and no S2 condition verdict. The DeepSeek judge often runs out of tokens on this input: 36 of 84 calls were truncated at least once, and 8 of 30 pairs failed even at 16000 tokens. The frozen s2_eval re-runs the judge on the equal-length copies of the runs. That step has no option to skip a failed pair, so it aborted on the 3rd call. I made 3 attempts in total and stopped without changing code or settings. Decision needed: how to get a usable judge (a different judge model or endpoint, a larger token limit, or a skip option in s2_eval, which would be a frozen-code change) or whether to drop the judge from this look. Whichever is chosen, the remaining metrics still have to be computed once, under the new rules.

## A1 on-topic margin m
- Inputs: results/s1_oa_arms/runs/{A,B}_s{0,1}; sha256 in m_inputs.sha256; code sha in m_code.sha256.
- Embedder: WhereIsAI/UAE-Large-V1 via the hive endpoint. text-embedding-3-large would be an OpenAI call, which the order forbids.
- Formula: m = 2*sd(B) = 0.0385 (m_order.json, M.md).
- Disclosure: the first commit, 0066588, used max(max(0,meanA-meanB),2sd_B) = 0.0528. c4016a8 and 5e5f537 corrected it to 2sd_B. All three commits come before any C/R/D2 metric.

## A2 runs and eval (DEV LOOK)
- New DS runs: B,P seeds 0,1, 200 rounds, pilot topic, deepseek-v4-flash-0731, canaries first. All four exited 0.
- R_s0/s1 and D2g_s0/s1 are copies of the dev6 runs (sha in dev6_sources.sha256). The D2g controller_log was copied from d2/ to the run root unchanged.
- The judge is deepseek-v4-flash on the hive endpoint, the same model family as the agents (disclosed).
- Attempts: see ATTEMPTS.md and attempt3/. In attempt 3, judge_runs --skip-unusable finished (rc 0, judge means in attempt3/judge_full.json). s2_eval then aborted in judge_equalized and wrote nothing.

## A3 frozen code / no OpenAI / pilot only
- manifest --check results/s2_ready/manifest.json at b0940f5 and again at 37117e7: ok 91e70716. The diff from 6384300 touches only results/prefreeze/ (checked with git diff --name-only).
- Every LLM and embedding call went to the hive endpoint. No OpenAI call was made.

## Self-check
- A1 met: m comes from S1 A/B only, with files, sha, formula and commit, and it was committed before any C/R/D2 metric. The first value (0.0528) was corrected (disclosed above).
- A2 NOT met: the runs are done, but there is no metric table or conditions.
- A3 met: manifest ok, no OpenAI, pilot topic only.
- A4 partly met: everything that exists is committed (base 6384300, head in result) and not pushed. There is no range of results to state.
- U1 met: m was fixed before any C/R/D2 number.
- U2 at risk, disclosed:
  - The judge on the full runs was attempted 3 times. Attempts 1 and 2 aborted with no output written.
  - s2_eval computed res["full"] in memory once (s2_eval.py:433) before it aborted. Those numbers were never written or seen.
  - I read the attempt-3 judge means at 13:27Z.
- Standing: no keys in files (grep checked), no reply text committed, no push.

## Open decision: README three-step path vs U2 (review 1 F5)
tools/s2_eval/README.md (lines 36-40) gives another way to run the equal-utterance judge, in three steps:
1. `s2_eval ... --write-equalized <eq dir>` (already done in attempt 3: pf_out/equalized, made before the abort);
2. `judge_runs --runs-dir <eq dir> ... --skip-unusable` (the existing flag, as used on the full runs);
3. `s2_eval ... --judge-equal-dir <eq dir>`.
This path changes no code, uses no OpenAI, and uses the pilot topic only, so A3 would still hold. But step 3 is a second complete s2_eval computation, after attempt 3 already computed res["full"] in memory (not written, not seen). The order says metrics computed more than once make the result useless (U2). It's unclear whether that counts.
Question for cos: may I run steps 2 and 3 once as the single written metric look, disclosing attempt 3's in-memory computation? Or is this look spent, with the eval to be done at S2 (and with --skip-unusable plus a skipped-pair floor, see ATTEMPTS.md)? I haven't run either step.
- Note on m: m=0.0385 is on UAE-Large-V1 via the hive endpoint, not on text-embedding-3-large. Any S2 eval that uses 3-large needs m recomputed on that embedder (README lines 28-30).
- judge.json reuse: attempt 3's judge.json files sit in the pf_eval run copies (full runs only). s2_eval with --judge-dir would read them. They aren't used for any table here.
