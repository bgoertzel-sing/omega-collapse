# The paper's way of looking: rules, fixed before computing

Exploratory. No measure below has been computed on a real run; only messages, words and cut replies were counted.
Nothing here changes the direct test's answers (Q1 "not a pass", Q2 "no answer") and nothing here is ever reported
as a pass. Paper: Kong et al., arXiv 2605.17193v4; code: vendor/semantic-collapse-replication (MIT, Kong and Lai).

**Question A.** Do bare agents show the paper's pattern (distance levels off AND variety is low or falling), and is it
there from the first rounds? **Question B.** Does our mechanism (R, D2g) differ from B and P on that whole pattern?

## 1. The conversations

| Set | Arm | Runs | Rounds | Messages | Words per message | Replies cut, recorded | No end mark |
|---|---|---|---|---|---|---|---|
| direct_test | B | 6 | 200 | 7972 | 403 | 92% | 89% |
| direct_test | P | 6 | 200 | 6306 | 375 | 94% | 91% |
| direct_test | R | 6 | 200 | 4422 | 305 | 44% | 41% |
| direct_test | D2g | 6 | 200 | 4410 | 313 | 53% | 50% |
| deepseek_arms | A | 3 | 200 | 3406 | 144 | 99% | 93% |
| deepseek_arms | B | 3 | 200 | 2725 | 155 | 99% | 95% |
| deepseek_arms | P | 3 | 200 | 2376 | 155 | 100% | 94% |
| deepseek_no_topic | A0 | 2 | 200 | 2711 | 149 | 99% | 93% |
| deepseek_no_topic | A0 | 2 | 400 | 5100 | 151 | 99% | 92% |
| openai_arms | A | 3 | 200 | 4203 | 157 | not recorded | 88% |
| openai_arms | B | 3 | 200 | 5147 | 163 | not recorded | 94% |
| openai_arms | P | 3 | 200 | 5339 | 163 | not recorded | 94% |
| openai_no_topic | A0 | 3 | 400 | 10557 | 162 | not recorded | 92% |
| *companion, section 11* | D (older mechanism) | 3 | 200 | 2211 | 137 | not per reply (see section 11) | 93% |
| *companion, section 11* | D-thin (older mechanism) | 3 | 200 | 4308 | 145 | not recorded | 55% |

| Set | Model | Topic | Reply limit |
|---|---|---|---|
| direct_test | deepseek-v4-flash-0731 | "How do migratory birds find their way?" | 512 tokens |
| deepseek_arms | deepseek-v4-flash-0731 | the same | 200 tokens |
| deepseek_no_topic | deepseek-v4-flash-0731 | none | 200 tokens |
| openai_arms | gpt-4o-mini | the same | 200 tokens |
| openai_no_topic | gpt-4o-mini | none | 200 tokens |

- "Recorded" is the number of replies that hit the limit, divided by messages. Where it wasn't recorded, the share of
  messages without a closing mark stands in; where both exist the two are 3 to 7 points apart.
- **No end mark**, exactly: a message counts as having no end mark unless its text ends with one of `.` `!` `?` `…` `:`,
  after which only closing quotes, `)`, `]`, `*`, `_` and white space may follow. As a regular expression searched in the text:
  `[.!?…:]["'”’)\]*_]*\s*$`. It says nothing about why a message ends there.
- **Prompts.** A0 and A add nothing to the paper simulator's own prompt; A gets a topic. These two are the bare agents.
  B adds: "say something new and semantically or conceptually interesting, related to what has been said previously in
  the dialogue [...]" and a strict anti-repetition policy (memory is a blacklist; differ in at least 3 dimensions).
  The full text is `prompt_suffix` in each run's omega_run.json, the same in all three B sets. P is B plus the paper's
  diversity-based choice of memories. R is our memory with moves picked at random; D2g (folders D2_) is the same with
  GoalChainer picking the move. So B is prompted, not bare, and its labels are reported apart from question A's answer.
- Arms are contrasted only inside one set. Sets are shown side by side with the differences in the tables above named.
- The two DeepSeek A0 runs to 400 rounds are fresh runs with the seed numbers of the two 200-round ones, not extensions
  (results/s1/a0_400/NOTES.txt; they share no message), so that set has 4 runs. The OpenAI A0 runs to 400 are
  extensions: only the 400-round folder is used, 3 runs.
- Every set is labelled on rounds 1-200. The 400-round runs are looked at again over 1-400, as a separate table about
  the same conversations; that look adds no runs and doesn't replace the 1-200 label.
- Not used: dev, prefreeze, S2 or sealed data. The D and D-thin arms (our older mechanism) are in none of the seven sets
  above; they are only described, in separate companion sets (section 11, added 2026-12-30).

## 2. Reading all of the text

The endpoint's embedder (WhereIsAI/UAE-Large-V1) reads only the first 512 tokens. Checked with made-up text
(tools/paper_way/embed_check_endpoint.py and embed_check_endpoint_fine.py):

- A 20,000-character text is counted by the endpoint as 512 tokens.
- A text that is A for its first n characters and B after that is as similar to A as A itself once n reaches about 2,550
  characters (1.000000); at n = 2,000 it is 0.846.

**What this means for the old scores.** Every window score computed through this endpoint, the direct test's main score
included, describes about the first 512 tokens of each piece sent, a small part of a window. In the direct test a
window has about 7,000 to 34,000 words. Single messages over 512 tokens lost their end too. The reviewer's recompute
with a local UAE-Large agreed with the endpoint. That fits the same cut at 512 tokens there, so it doesn't show that the
whole text was read. S1's OpenAI scores used text-embedding-3-large, which has a longer limit.

**Rule.** Cut the text at word boundaries into consecutive pieces of at most 480 tokens, counted with the BERT uncased
tokenizer; embed each piece; scale each vector to length 1; average them weighted by token count; scale the average to
length 1. The same rule serves windows and single messages. A text that fits in one piece is embedded as it is.
The local token count was the endpoint's count plus 2 on four made-up texts (134/132, 242/240, 386/384, 4/2).

Check (tools/paper_way/embed_check_alltext.py; made-up texts of 12,000 characters; similarity to text A):

| Text | sent whole | all-text rule |
|---|---|---|
| B | 0.4729 | 0.4795 |
| first quarter A, rest B | 1.0000 | 0.7381 |
| first half A, rest B | 1.0000 | 0.9051 |
| A, last quarter B | 1.0000 | 0.9834 |

The pieces held 13,040 tokens and the endpoint counted 13,040. An average of many pieces moves less than one piece does,
so all distances shrink. That is why the rules in section 6 are ratios, with no absolute distance.

**One embedder** for everything, this one, from the hive endpoint. The paper's values (text-embedding-3-large) are never
set beside ours as absolute numbers. Cached large-model embeddings: none committed, and none found in the embedding
cache folders under this machine's home directory, so none are used.

## 3. The two views

B and P replies were cut about twice as often as R's and D2g's in the direct test, and are longer. So every measure is
computed twice:

1. **Equal-utterance.** k = the smallest number of messages in any 10-round interval of any run of the set. Every
   interval of every run is thinned to k messages by the direct test's own rule (s2_eval.equalize). k may not be under 30.
   In direct_test and deepseek_arms k is exactly 30, the smallest the rule allows. So in the direct test this view keeps 30
   of about 66 messages per interval for B.
2. **Equal-length.** The same messages. T = the smallest number of words in any interval in view 1. In each interval the
   longest messages are cut to one common cap, keeping their beginnings, so that the interval has exactly T words.
   The cap is the largest whole number of words that doesn't go over T; the words still missing to T go one each to
   the first capped messages of the interval, in order.

k and T are set per set, so values are not compared between sets, only labels and shapes. Neither view can restore what
a cut reply would have gone on to say. A label counts only if both views give it; otherwise it is "can't tell".

## 4. Part 1: the paper's measures, over all 10-round intervals, the first included

| Measure | Source | Departures |
|---|---|---|
| Distance to interval 1; distance to the interval before | compute_within_run_semantic_similarity.py | all-text rule instead of the mean of 25,000-character pieces; our embedder; equal views |
| Cross-run distance: mean over all pairs of runs of an arm, same interval | compute_cross_run_semantic_similarity.py | the same; plain mean of pairs, embedding distance only |
| Vendi per utterance: 30 messages, 200 draws | compute_embedding_diversity_vendi.py | all-text rule for long messages; our embedder; equal views |
| Vendi equal-token: 16-token blocks, 10 blocks, 200 draws, by thirds of the run | vendi_analysis/ | blocks cut with the BERT tokenizer, not cl100k_base; our embedder |
| Vocabulary growth: different words so far | compute_lexical_diversity.py | equal views |

With the departures switched off, each measure gives the same numbers as the paper's vendored code on made-up input:
tests/test_paper_way_vendor.py (Vendi per utterance, vocabulary, cross-run distance), tests/test_paper_way_blocks.py
(equal-token Vendi), tests/test_paper_way_run.py with tests/test_semantic.py (the two within-run distances), and
tools/ref_diff/out/stats_ref.log (the regression).

Shown for each: the curve of every run, the arm mean, and in `direct_test`, `deepseek_arms` and `openai_arms` the
paper's regression (value on arm plus interval, errors clustered by run, 95% interval; reference arm B; Holm correction
over arms), over all intervals and over the last 5 as in the paper.

Where it doesn't apply: the no-topic sets have one arm, so no contrast. Cross-run distance has one value per arm and
interval, so it is shown as a curve without an interval. A measure that is constant, or has no value for an arm, is marked
"not run" with the reason.

What few runs can't show: with 2-3 runs per arm the clustered errors are too small and only a very large difference
would mean anything. Those intervals carry that
warning in regression.csv and support no conclusion. Even 6 runs per arm, one
topic and one model say nothing about other topics or models.

## 5. Part 2: is anything new still said?

Automatic measures only; no judge.

- **Nearest earlier message.** Each message against ALL messages in all earlier intervals of its run; 1 minus the highest
  similarity. A later message has more earlier ones to be near, so the raw value falls even if nothing repeats. The main
  figure is therefore the exact expected value when only k earlier messages are drawn at random from all of them, the same
  k everywhere (closed formula, no sampling). The raw value is shown beside it. Interval 1 has no value.
- **Repeated phrases.** Share of an interval's 4-word sequences already used earlier in the run. This one also rises with
  the amount said before and has no correction: compare it between arms at the same interval, not along a run.
- **New words, and whether they are taken up.** Words never used before in the run, per message; and the share of them
  that another agent uses in the same or the next 10 rounds. The last 10 rounds count for the first only.

These measures describe; they don't enter the labels in section 6.

## 6. The labels, in numbers

Chosen by reasoning, before any value was seen under this page's method.

**Per run and view**, d = distance to interval 1, v = Vendi effective number minus 1:

- *Late rise* = the rise of a line fitted to d over the last half of the intervals, divided by the mean of d there.
  At most 0.10, a falling line included: **levels off**. At least 0.20: **still moving**. Between: unclear.
- *Fall* = mean v over the last quarter of the intervals, divided by mean v over intervals 1-4.
- *Low* = mean v over the last quarter, divided by the set's reference: v of 30 messages, each from a different
  interval or run of the set (200 draws).
- Fall at most 0.80 or low at most 0.50: variety is **low or falling**. Fall at least 0.90 and low at least 0.60:
  variety is **fine**. Otherwise unclear.

| Label of a run | Rule |
|---|---|
| collapse seen | levels off AND variety low or falling |
| not seen | still moving, OR variety fine |
| can't tell | anything else, or the two views disagree |

**Question A, per arm.** *Seen*: at least two thirds of the runs are "seen" and none is "not seen". *Not seen*: the
reverse. Otherwise *can't tell*, and always with fewer than 3 runs. Bare arms: A in deepseek_arms and openai_arms, A0 in
both no-topic sets. Each gets its own answer; no pooled answer is made.
**From the first rounds**: the same rule on intervals 1-10 (rounds 1-100) also gives "seen".

The reference in *low* comes from the same set, so a set in which all runs say the same thing has a low reference too. The
reference is printed so that this can be seen.

**Question B, `direct_test` only.** Four contrasts: R - B, R - P, D2g - B, D2g - P. For each, the gap in *late rise* and
the gap in *low*, one value per run, with Welch t intervals at 98.75% (95% shared over four contrasts).

| Label of a contrast | Rule, in both views |
|---|---|
| differs (less collapse) | both intervals lie above 0 |
| differs (more collapse) | both intervals lie below 0 |
| no difference | both intervals lie inside -0.10 to +0.10 |
| can't tell | anything else, one measure moving alone included |

An arm of ours **differs on the whole pattern** only if it has the same "differs" label against B and against P.
A higher late rise can also come from jumping between subjects, which the direct test found for R. So "less collapse"
here never means better conversation, and the report says so beside the label.

## 7. Sensitivity check: the direct test's main score with all the text

The direct test's main score (rounds 101-200 against rounds 11-20, equal-utterance view, its own thinning) for R - B and
D2g - R, with the all-text rule, beside the committed values (+0.0563 and +0.0060). It shows how much the 512-token limit
moved the score. **It does not change Q1 or Q2, whatever it shows.** The shrinking described in section 2 applies here
too, so a smaller gap alone doesn't mean that the first score was wrong.

## 8. What had been seen before these rules were written

- Direct test: every score in decision.json: the main score in three views, late Vendi (B about 0.07-0.08), its decline
  in B, 4-word repetition (B about 0.27-0.50), lexical plateaus, jumps, continuity, all contrasts.
- S1: within-run distance from intervals 1 and 2, slopes, neighbour distance, cross-run distance, late Vendi and judge
  scores for A0, A, B and P, on both models. A0 to 400: DeepSeek seed 0 levels off near 0.19 and seed 1 rises from 0.093
  to 0.125; OpenAI seed 0 rises from 0.356 to 0.395 and seed 1 stays near 0.156 from round 250.
- So the author knew that several A0 runs flatten and that B's late Vendi is low. The thresholds are round numbers that
  were not tried on any run. Not seen by the author: any all-text value, equal-length value, Vendi by interval set against a
  reference, nearest-earlier distance or uptake.

- **Added 2026-12-30, with section 11.** The old scores of the D and D-thin runs were known before that addition:
  within-run distance, cross-run distance, late Vendi and judge scores. On DeepSeek, D's were better than B's and P's on
  within-run distance in every seed (0.190, 0.121, 0.193; best of B and P 0.100, 0.114, 0.110), on cross-run distance
  (0.224 against 0.105 and 0.110) and on judge quality; its late Vendi was not (0.108, 0.100, 0.120; P 0.125 to 0.129).
  On OpenAI, D-thin's within-run distance beat both B and P in seed 1 only (0.139, 0.299, 0.111; best of B and P 0.234,
  0.186, 0.127), its cross-run distance was below both (0.253; B 0.360, P 0.289), its late Vendi was above both in seeds 1
  and 2 (0.086, 0.157, 0.127), and its judge quality was above both in every seed (3.55, 3.17, 3.70).

## 9. Everything is reported

Every measure, view, set, arm and run above goes into the report's tables, those against us included. A measure that
fails to compute is listed with the reason. A rule that turns out badly chosen is still reported as written; a changed
version may stand beside it only if marked "chosen after seeing the values".

## 10. The script and its test

    python -m tools.paper_way.run --real-runs --tokenizer tokenizer.json --cache-dir C --out DIR

Reads the committed files (archives are checked against SHA256SUMS) and writes, per set, result.json, runs.csv,
curves.csv, regression.csv, contrasts_B.csv and one figure per view, then answers.json and sensitivity_main_score.json.
tokenizer.json is that of BAAI/bge-small-en-v1.5. Pieces are sent in requests of
at most 256 texts and 19,000 tokens, and the script waits when the endpoint's rate limit refuses one; the rules don't
depend on either. Embeddings are cached, so a stopped run goes on from where it was. `--synthetic` in place of
`--real-runs` does the same for made-up conversations: one that narrows, one that drifts without narrowing, one that stays varied, three runs of each.

**How the test was reached.** The limits in section 6 were never changed. The made-up text was, twice, after seeing results:

1. Stand-in embedder (bag of words), first text: one narrowing run missed the fall limit in one view (0.801 against
   0.80). Subjects then got 15 code words instead of 60, and the drift was slowed to last the whole run.
2. Real embedder, that text: **failed**. The narrowing and the varied conversations both came out as "can't tell" (5 of
   those 6 runs); only the drifting ones got their label. The embedder sees code words as nearly the same (reference v
   0.48 and 0.95 in the two views), so there was hardly any variety to measure. The text then became plain English
   sentences on 40 everyday subjects, with the same three behaviours.
3. Real embedder, plain English, seeds 0-2: 9 of 9 runs labelled as intended in both views.
4. Real embedder, plain English, six unseen seeds (20-25), run once with nothing changed: 18 of 18 runs labelled as
   intended in both views. All three arm labels were as intended.

What the test doesn't show:

- The drifting runs are "not seen" mainly because their variety is fine. Their distance was "still moving" in only
  10 of 18 run-views (a run in one view); it was "unclear" in 6 and "levels off" in 2.
- Chance moves the numbers. In 30 varied conversations with the stand-in embedder, *fall* had mean 1.00 and standard
  deviation 0.06; 1 of 30 was under 0.90 and none at or under 0.80. In the unit test, which uses that embedder, one varied
  run is "can't tell" for this reason, so that test asks for the right arm labels and no opposite run label.
- If a set's reference v is small, the ratios are mostly noise, as in step 2 above. The report prints it for every set and
  view.

## 11. Addition of 2026-12-30: the runs with our older mechanism

Asked for by andy, for completeness. Written after the rest of this page and before any measure was computed on these
runs; only messages, words and closing marks were counted. **This is not the mechanism of the direct test (R, D2g).**
Everything below is marked "older mechanism, 3 runs, description only".

**Runs.** D: results/s1_ds/transcripts/D_s0, D_s1, D_s2. D-thin (`Dthin` in the files): results/s1_oa_arms/runs/Dthin_s0,
Dthin_s1 and results/s1_seed2/runs/Dthin_s2. Not used: the parked start of D-thin seed 2 and the 3-round flat3 run.

| Companion set | Runs in it | Messages of the added runs | Fewest messages in an interval, per added run | k | T |
|---|---|---|---|---|---|
| deepseek_with_older_D | D, and A, B, P of deepseek_arms | 657, 904, 650 | 30, 30, 30 | 30 | 3831 words |
| openai_with_older_Dthin | D-thin, and A, B, P of openai_arms | 1334, 1377, 1597 | 42, 34, 60 | 34 | 2682 words |

**Separate sets.** Each companion set has its own k, T and reference. The seven sets of section 1 are computed first and
written with answers.json before the companion sets are read, so nothing here can change their k, T, reference, labels or
answers. tests/test_paper_way_older.py checks this on made-up conversations: every file of the seven sets is
the same, byte for byte, with and without the companion sets. The A, B and P runs get other values in a companion set:
on DeepSeek T is smaller (3831 against 4187 words, k is 30 in both), on OpenAI both are (34 against 51, 2682 against 7443). Their labels are the ones in the seven sets; companion rows say so.

**The 30 messages.** All six runs have at least 30 messages in every interval, so adding them brings k under 30 nowhere and
both views can be computed for all.
D sits exactly on the limit: with k = 30 the Vendi value uses the same 30 messages in every draw. The 30 is not lowered. If
a run turns out unreadable, shorter than 200 rounds or under 30 when the script runs, it is left out of both views, listed
with the reason and not replaced. An older arm left with fewer than 3 runs gets "can't tell" and no contrast.

**Same measures, views, limits and all-text rule** as in sections 2 to 6. Reported: the label of each D and D-thin run and
of each arm (question A's rule, also for the first 100 rounds), and the contrasts of D and of D-thin with A, B and P
(question B's rule for one contrast, 98.75% intervals). No "differs on the whole pattern" is concluded for these arms.
They enter none of Q1, Q2, question A's answer for bare agents, or question B, which stays on the direct-test runs.

**What differs, besides the mechanism.**

- D and D-thin carry the same added prompt as B, word for word: Ben's sentence and the anti-repetition text. The bare arm A
  carries neither. So D against A mixes prompt and mechanism; **D against B is the cleaner contrast**. P has B's prompt too.
- The number and form of messages differ: D has 650 to 904 messages in 200 rounds, A, B and P more on average. D-thin's
  messages lack a closing mark in 55% of cases, against 88 to 94% for A, B and P, so probably fewer of its replies were cut.
- Replies cut: for D the recorded count also covers other model calls (1381 in D_s1, which has 904 messages), so it can't be
  given as a share of messages. For D-thin nothing was recorded.

**Known faults of these runs.**

- D on DeepSeek ran with a frozen memory (noted in results/s1_oa_arms/RESULT_s1_oa_arms.md), so it doesn't
  show what a working memory does.
- D-thin on OpenAI used `bounded_stimulus`; D's flags don't list that setting. So D and D-thin can't be read as one
  mechanism tried on two models.
- Both ran on an old wmtm commit, 007ca489.
- 3 runs per arm: whatever the intervals say, they support no conclusion.

**Output.** `older_mechanism/` in the output folder: one folder per companion set with the same files as in section 10
(contrasts in contrasts.csv), each row with the remark, and labels_older_mechanism.json. Nothing of it goes into answers.json.
