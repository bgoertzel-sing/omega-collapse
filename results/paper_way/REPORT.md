# The paper's way of looking, applied to our old conversations

**Exploratory.** This changes neither direct-test answer (Q1 "not a pass", Q2 "no answer") and is not a pass.

## Summary

We asked whether long conversations between AI agents show the paper's pattern: the talk stops moving away from where it
began (distance levels off) AND its variety is low or falling. **A. Bare agents:** seen in one of four sets, gpt-4o-mini
with a topic, but not from the first rounds. The other sets give "can't tell" twice and "not seen" once, which doesn't
mean the pattern is absent. **B. Our mechanism** (R and D2g): can't tell. Both differ from B (less collapse), but against
P only variety is clearly higher, and the rule asks for both measures. **Is anything new still said late?** Yes, but
less: every arm adds fewer new words per message late in the run than early.

Three things to keep in mind:

- By our own rules the direct test is not a pass: R was more diverse than B but failed the continuity limit.
- The direct test's main score is provisional: the embedder read only the first 512 tokens of each piece. R - B was
  +0.0563; with all the text it is +0.0360 (95% interval 0.0028 to 0.0692). D2g - R was +0.0060; with all the text it is
  -0.0032 (-0.0373 to 0.0309). A smaller gap alone doesn't mean the first score was wrong.
- We make no claim yet that our agents avoid collapse.

**The arms.** A0: bare agents, no topic. A: bare agents with a topic. B: A plus a prompt to say something new and not
repeat. P: B plus the paper's diversity-based choice of memories. R: our memory, moves picked at random. D2g: the same,
moves picked by GoalChainer (`D2` in the files).

**The measures.** *Late rise*: how much the distance from the start still grows in the second half, relative to its mean
there. *Fall*: variety (Vendi minus 1) in the last quarter divided by variety in the first 40 rounds. *Low*: late variety divided by
that of 30 messages drawn from different intervals or runs of the same set (reference values in TABLES.md). An arm is
"seen" if at least two thirds of its runs are and none is "not seen".

## A. Do bare agents show the pattern?

Mean over runs [lowest, highest run], rounds 1-200, equal-utterance view. The answers use both views
together; the equal-length values are in TABLES.md.

| Bare agents | Runs | Late rise (levels off: at most 0.10) | Fall (falling: at most 0.80) | Low (low: at most 0.50) | Answer | Rounds 1-100 |
|---|---|---|---|---|---|---|
| gpt-4o-mini, bird topic (A) | 3 | 0.038 [0.003, 0.060] | 0.774 [0.744, 0.801] | 0.291 [0.228, 0.327] | **seen** | not seen |
| gpt-4o-mini, no topic (A0) | 3 | 0.168 [0.106, 0.288] | 0.721 [0.655, 0.813] | 0.432 [0.374, 0.536] | can't tell | can't tell |
| deepseek-v4-flash, bird topic (A) | 3 | 0.149 [-0.003, 0.252] | 0.841 [0.702, 0.946] | 0.552 [0.496, 0.657] | can't tell | not seen |
| deepseek-v4-flash, no topic (A0) | 4 | 0.404 [0.218, 0.807] | 0.671 [0.446, 0.784] | 0.630 [0.423, 0.746] | not seen | can't tell |

The rows differ in model or topic, so they are not contrasts. All have a 200-token reply limit and about 144 to 162 words
per message.

- **DeepSeek without a topic shows half the pattern**: variety falls in all 4 runs, but all 4 keep moving away from the start.
- DeepSeek with a topic: one run of three shows the pattern, in one view only.
- gpt-4o-mini without a topic: run s0 sits at the 0.10 limit, so its label changes with the view.
- **To 400 rounds** (the same conversations, no added runs): gpt-4o-mini without a topic has 2 of 3 runs "seen" and one
  "not seen", so can't tell. DeepSeek has only 2 runs, which the rule always calls can't tell.
- Prompted arms are not part of answer A. On gpt-4o-mini, B and P are can't tell, with one run of three "seen" in each;
  on DeepSeek with 200-token replies both are not seen. In the direct test B and P are can't tell (one run of six "seen"
  in each); R and D2g are not seen. In most of those B runs variety is low rather than falling.

**The paper's scale.** Its own decline is small: normalized equal-token Vendi goes from 0.7163 to 0.6959 over 1,000
rounds. Its larger contrast is with human Reddit threads (+0.313). Its embedder differs from ours, so absolute values
can't be compared.

## B. Does our mechanism differ from B and P on the whole pattern?

Direct test only: 6 runs per arm, 200 rounds, deepseek-v4-flash, bird topic, 512-token limit. Gap [98.75% interval].

| Contrast | View | Late rise | Low | Label |
|---|---|---|---|---|
| R - B | equal utterance | +0.326 [0.102, 0.550] | +0.321 [0.211, 0.431] | differs (less collapse) |
| R - B | equal length | +0.317 [0.071, 0.563] | +0.232 [0.103, 0.360] | differs (less collapse) |
| D2g - B | equal utterance | +0.299 [0.071, 0.528] | +0.308 [0.175, 0.441] | differs (less collapse) |
| D2g - B | equal length | +0.355 [0.069, 0.640] | +0.222 [0.070, 0.374] | differs (less collapse) |
| R - P | equal utterance | +0.242 [-0.123, 0.607] | +0.216 [0.107, 0.325] | can't tell |
| R - P | equal length | +0.181 [-0.196, 0.557] | +0.160 [0.071, 0.248] | can't tell |
| D2g - P | equal utterance | +0.215 [-0.151, 0.581] | +0.203 [0.071, 0.336] | can't tell |
| D2g - P | equal length | +0.218 [-0.171, 0.608] | +0.150 [0.016, 0.284] | can't tell |

**"Less collapse" never means better conversation.** A higher late rise can also come from jumping between subjects, which
the direct test found for R. Replies differ too: R and D2g average 305 and 313 words, with 44% and 53% cut at the limit; B
and P average 403 and 375, with 92% and 94% cut.

**Against us:**

- On the paper's equal-token Vendi, the change from the first to the last third is about the same in all four arms:
  B -0.026, P -0.029, R -0.029, D2g -0.026. Our arms show no smaller decline there.
- Vendi per utterance, intervals 2-6 to the last 5: R falls from 3.51 to 3.22 and D2g from 3.57 to 3.17, while P goes from
  2.45 to 2.54. R and D2g stay higher, but they do lose variety.
- Separate R runs are about as alike as separate P runs: distance between runs of an arm in the last 5 intervals is 0.053
  for R and 0.059 for P in the equal-utterance view, 0.061 and 0.067 at equal length (B 0.047 and 0.059, D2g 0.100 and
  0.107). No interval is given: the pairs share runs.
- On the direct test's main score with all the text, P averages 0.095 and R 0.088 (no planned contrast, no interval).

## Is anything new still said late?

Yes, but less, and in most arms with more repeated wording. Means of intervals 2-6, then of the last 5 with a value,
rounds 1-200, equal-utterance view. Compare arms only within a set: the sets differ in model, topic and reply limit (512 tokens
in direct_test, 200 elsewhere), and in direct_test R and D2g write shorter replies than B and P.

| Set | Arm | Distance to nearest earlier message (fixed pool) | New words per message | Repeated 4-word phrases |
|---|---|---|---|---|
| direct_test | B | 0.103 to 0.099 | 10.1 to 2.5 | 11% to 40% |
| direct_test | P | 0.119 to 0.127 | 10.3 to 6.0 | 10% to 33% |
| direct_test | R | 0.154 to 0.163 | 22.3 to 7.9 | 2% to 2% |
| direct_test | D2g | 0.155 to 0.156 | 22.1 to 7.5 | 2% to 5% |
| openai_arms | A (bare) | 0.099 to 0.081 | 4.8 to 0.6 | 6% to 29% |
| deepseek_arms | A (bare) | 0.135 to 0.123 | 9.4 to 3.2 | 4% to 19% |
| deepseek_no_topic | A0 (bare) | 0.133 to 0.109 | 6.6 to 1.5 | 6% to 32% |

- Repeated phrases rise with the amount said, so compare them between arms, not along a run.
- **Against us:** fewer of the new words are taken up by another agent. In the last 5 intervals the gap to B is -0.048
  [-0.067, -0.028] for D2g, clear in both views, and -0.030 [-0.053, -0.007] for R, clear in this view only.

## Older mechanism (D, D-thin): 3 runs each, description only

Not the mechanism of the direct test; it changes none of Q1, Q2, A or B. D on DeepSeek: can't tell (runs: not seen, seen,
seen). D-thin on gpt-4o-mini: can't tell (seen, can't tell, can't tell). First 100 rounds: not seen for both. All six
contrasts with A, B and P are can't tell. D ran with a frozen memory
and D-thin with a setting D's flags don't list, so they aren't one mechanism on two models. The companion result.json files also
hold labels for A, B and P under other word counts; **only the labels in the seven sets count**.

## What this can't show

- With 2-4 runs per arm only a very large difference would mean anything; those regressions support no conclusion.
  Even 6 runs on one topic and one model say nothing about other topics or models.
- The author of the rules had already seen the direct test's scores and the older S1 scores (distance curves, late Vendi,
  judge scores, D and D-thin included), and knew that several A0 runs flatten and that B's late Vendi is low. The limits
  were not tried on any run. Full list: docs/PAPER_WAY_PLAN.md, sections 8 and 11.
- *Low* is relative to each set's own reference Vendi, so it can't be compared between sets.

## Files and how to repeat this

The measures follow the paper's own code; docs/PAPER_WAY_PLAN.md, section 4, names each source file and where we depart from it.

TABLES.md has every measure for every run, arm and view; the curves are in each set's folder (`curves_*.png`, `curves.csv`).
Tables from the committed files: `python results/paper_way/make_tables.py results/paper_way > TABLES.md`.

The run: `python -m tools.paper_way.run --real-runs --tokenizer tokenizer.json --cache-dir C --out DIR`, reviewed script
from f97e6b2 unchanged, run once, 2026-12-31 00:32:36 to 01:33:57 UTC (61 minutes), exit code 0, $0. A made-up check
through the same path ran first: 9 of 9 runs labelled as intended. No measure failed. make_tables.py is new and only formats.
