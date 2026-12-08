## Summary
Asked: the omega-collapse S1 v2 pilots, i.e. the DeepSeek pilot (5 arms x 200 rounds, seeds 0-2) and the OpenAI pilot on the paper's setup.
The DeepSeek pilot is complete. It gives no GO. Under the frozen rule the outcome is **STOP_HARNESS**: the A0 baseline has not plateaued, with a late slope of 0.036 and 0.037 per 100 rounds against a limit of 0.02. The A0 range check passes, so skipping it, as the order says, changes nothing. As an observation only, I also skipped the slope check; that gives **NO_GO**. Arm D is the most diverse on within-run diversity (s0 and s2) and on cross-run diversity, and it gets the best judge scores. But its margin over max(B,P) on seed 1 is only +0.007, and its Vendi score is below P's on every seed.
The OpenAI pilot was **NOT RUN** because /hive/protomega/secrets/openai_key is not visible in the environment my runs use (cos sees it on vm2; mount/sandbox mismatch, output below). OpenAI spend is $0. Open for Ben/cos: (a) the A0 slope failure means either 200 rounds is too short for DeepSeek or the plateau threshold needs reconsidering; (b) the OA pilot needs the key made visible to my run environment (see below).

## GO/NO-GO per pilot per seed
- S1-DS, all seeds pooled (decide() is a pooled rule): FROZEN=STOP_HARNESS; A0_RANGE_SKIPPED=STOP_HARNESS; INFO(range+slope skipped)=NO_GO.
- D - max(B,P), within-run late: s0 +0.0895, s1 +0.0071, s2 +0.0831. The 3rd seed was added under the frozen rule.
- S1-OpenAI: NOT RUN (key not visible). This includes the A0 gate.

## Per-arm metrics (DS; s0/s1/s2)
| arm | within (late, reanchored) | cross-run | Vendi (late) | judge quality | utterances |
|---|---|---|---|---|---|
| D | .190/.121/.193 | .224 | .108/.100/.120 | 4.05/3.80/3.75 | 657/904/650 |
| P | .100/.089/.104 | .110 | .125/.125/.129 | 3.50/3.65/3.60 | 861/768/747 |
| B | .098/.114/.110 | .105 | .111/.109/.101 | 3.25/2.88/2.82 | 897/933/895 |
| A | .109/.096/.098 | .149 | .101/.084/.084 | 2.50/2.35/2.90 | 1301/1140/965 |
| A0 (s0/s1) | .092/.076 | .092 | .091/.080 | - | 1289/1422 |
Judge vs B: D and P are above B on every seed, and A is below B. Judge non-inferiority passes.
A0: late slope 0.0364 and 0.0372 per 100 rounds (fails the 0.02 limit); range (first-window within) 0.116 and 0.133, which is ok.

## Judge repeatability (DS, minimax-m3)
4 pairs x 3 repeats: weighted kappa 0.76, exact agreement 0.72, within-1 agreement 1.0, preference agreement 1.0. OA: not run.

## Deviations, observations
- Judge is minimax-m3, not the PREREG judge (stated deviation per the order).
- The decide variants are computed in decide_s1.py by swapping Thresholds only; go_rule.py is unchanged.
- The cached BGE embedder (cos answer 2) was used for all D runs; the canary was bit-equal.
- D has fewer utterances: 171/200 rounds of D_s0 had 3 turns, and the target selection repeats. This is reported as an observation only; the code stays frozen.
- decide_s1.py first read ALL_score.json together with the per-run files, which counted every run twice. I fixed it to read ALL_score.json only and re-ran it; the committed .out is the fixed run.

## Commits (local branch hive/t-2026-12-04-omega-collapse-s1-pilots-v2, not pushed)
s0: D c688a4d, B 78d0cb2, P eadf260, A 85be3ad, A0 d3147b3; A0_s1 77bc651; s1: D 09be6be, B bde5aed, P e4cb324, A 7601b63; s2: D 9c35a65, B f83b478, P a9532b1, A 28884bf; judge+combined score+decide 373c15c; this report c714b1a (results/s1/RESULT_s1_pilots_v2.md). OA harness: 0f18a5c, eec3ea3. PREREG diff vs d8adc85: 0 lines.

## Why OpenAI was NOT RUN (cos answer 3, step 1 output, 07:11 UTC, same shell/environment the pilots run in)
```
uid=11003(protomega) gid=10001(protohive) groups=10001(protohive)
/hive/protomega/secrets: drwx------ protomega protohive (NOT root 755)
files: gateway-provider.env gh/ hive-route.token iter-provider.env omegaclaw-slack.env omegaclaw-telegram-runner.env omegaclaw-telegram.env omegaclaw-telegram.env.pre-port-fix-20260916T2200Z slack-handoff-for-protocosmopoposbot.env
openai_key: absent -> NOT_READABLE
hostname ec8713155fbf, cgroup 0::/
```
cos sees the key on vm2 (owner hive-protomegatron, dir root 755). My view is a different one: a container (ec8713155fbf) whose /hive/protomega/secrets is owned by uid 11003 and doesn't contain openai_key. So this is a mount or sandbox mismatch, not a permissions problem on the file. The OA harness is already committed (0f18a5c, eec3ea3) and starts with key_watch.sh, which runs a 2-round canary and then A0_0 and A0_1, as soon as the key is visible at that path.
