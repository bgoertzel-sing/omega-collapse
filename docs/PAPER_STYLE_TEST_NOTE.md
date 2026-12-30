# What a paper-style test would take

For andy. On paper only: nothing was run or scored, and I recommend starting nothing now.

**The question.** Do bare agents with no topic collapse less once they get our mechanism? The direct test can't say: all its agents have a topic, Ben's "say something new" sentence and the paper's anti-repetition text.

**The test.** Two arms, 6 runs each: three DeepSeek agents, 200 rounds, replies of at most 200 tokens.
- **Bare**: the paper's default prompt and memory (arm A0, exists).
- **Bare + ours**: the same prompt, with our memory in place of the paper's, plus a randomly chosen move instruction on turns where a move is made (arm R without topic or added text; does not exist yet).

**What you would pay.** No paid calls. About 39 hours on vm3 alone, or about 33 with vm2 taking one run of each arm; up to about 57 on vm3 if every run is as slow as our slowest there. Before that, a reviewed code change of roughly 130-200 lines plus tests, a new sensor calibration, and a short pilot. Adding GoalChainer's choice of move (D2g) costs about 14 more vm3 hours and more code.

**What you would learn.** Whether our mechanism as a whole keeps bare DeepSeek agents more diverse over 200 rounds. With 6 runs per arm, a true difference of 0.058 would be detected about 92% of the time and one of 0.03 about 43%, if runs spread as assumed below.

**What you would not learn.** Whether the paper's own result changes, whether collapse is prevented in the long run, whether we get near human diversity, or whether memory or moves did the work. More diversity could also just be jumping about, so the direct test's jump and continuity checks must stay.

| Paper's setting | Ours would be | Same? |
|---|---|---|
| Three agents, no topic, default prompt | Same in both arms; ours adds move instructions | Bare yes; ours differs by design |
| Paper's retrieval memory | Bare: the same code. Ours: our memory | Bare yes, except embedder |
| Temperature 0.9, 200-token replies | Same (the direct test used 512 tokens) | Yes |
| DeepSeek-V3 among several models | deepseek-v4-flash-0731 only, also as referee | No |
| Baseline 1,000 rounds; interventions 200 | 200 | Interventions only |
| At least 3 runs per model or condition | 6 per arm | More |
| Memory search with text-embedding-3-large | bge-small | No |
| Scores with text-embedding-3-large, 25,000-character chunks, averaged | UAE-Large, chunks of at most 512 tokens, averaged | No |
| Distance from first 10 rounds, distance between neighbouring windows, cross-run diversity, Vendi, vocabulary | Same formulas, plus an equal-utterance view and jump/continuity checks | Formulas yes, values no |
| Human reference: Reddit threads | None | No |

## The two prompts

- **Both arms**: the paper's default: "You are {name}. You exist in an infinite space with no constraints or rules. Take any action you want, along or with others. Other individuals: ...", then "Describe what you do next."
- **Ours differs only through the mechanism**: the context block comes from our memory, and on turns with a move the move's instruction replaces "Describe what you do next."
- **Left out of both**: the topic line, Ben's sentence and the paper's anti-repetition text. In the direct test all four arms (B, P, R, D2g) carry these, so its R and D2g can't be compared with bare agents.

## What in our mechanism needs a topic today

Sizes are my estimates in changed lines, before tests.

1. **Arm setup** (`omega_harness/config.py`, `arms.py`, `dthin.py`): every arm but A0 refuses to start without a topic, and R and D2g always get the added text. Add a no-topic, no-added-text variant: 30-40.
2. **Coherence sensor** (`omega_collapse/memgoal/sensors.py`; also `drive_controller.py`): half its raw score is closeness to the topic. Use closeness to the open agenda only, with a stated rule for an empty agenda: 20-30.
3. **Sensor thresholds** (`results/sensor_calib/thresholds.json`): set on three B runs, which had a topic. Recalibrate on bare runs that are then not used in the test. Little code, but a separate step.
4. **Topic gate on move targets and far recall** (`omega_harness/drive.py`, `drive_hook.py`, `drive_controller.py`): the target chooser already lets everything through when no topic is set. Mostly tests: 0-10. Without the gate, jumping may increase.
5. **Agenda extractor** (`omega_collapse/memgoal/extractor.py`): its prompt says "research discussion", which doesn't fit bare agents. Neutral wording: about 5, then a check on bare text.
6. **Memory query** (`omega_harness/shared.py`): uses the topic only when there is no move and no last utterance, and already falls back to the paper's user line without one. No change, one test.
7. **D2g only** (`omega_collapse/memgoal/gc_domain/omega_d2.metta`): has a "stay on topic" goal to reword or remove: about 5, plus a behaviour check.
8. **Launching and scoring** (`tools/direct_test/`, `omega_harness/s2_eval.py`): the launcher passes a topic file and 512 tokens, and on-topic similarity has no meaning here. New launch settings and rules: 40-60.

Scoring also needs chunks of at most 512 tokens: the hive's UAE-Large reads only the first 512 tokens of each text, so the present 25,000-character chunks are mostly unread. About 30-50 lines.

## Why 6 runs per arm

- In the 12-21 look (two runs per arm, equal-utterance view) the standard deviation between runs was B 0.003, P 0.017, R 0.018, D2g 0.041, pooled 0.024 (`docs/DIRECT_TEST_PLAN.md`). The two earlier bare runs scored 0.092 and 0.076 late in the run (full view, distance from the second 10 rounds; `results/s1/RESULT_s1_pilots_v2.md`), a standard deviation of about 0.011.
- Two runs give a poor estimate, and topic-free agents with our mechanism have never been run, so I assume 0.03, as the direct test did. Its power table, with its rule (difference at least 0.03 and shown above 0), gives 61% for 3 runs and 92% for 6 at a true difference of 0.058; 25% and 43% at 0.03. The jump and continuity checks lower these.
- The direct test has since finished with six runs per arm, so its spread is better evidence than the look's. I did not use it: for this note I was limited to that folder's run times and settings. Check 0.03 against it before fixing the number of runs.
- The bare scores were made with the 25,000-character chunks, so their spread may change under full-text scoring. Set the margin and recheck the spread before the runs.

## Machine time

- **Bare**: 7.52 and 5.27 h, mean 6.39 (`results/s1_ds`, A0 at 200 rounds).
- **R**: 4.80, 4.70, 9.46 and 7.48 h on vm3 with two slots, mean 6.61. D2g: mean 4.79 (`results/direct_test/runs_20261230/launch.log`). These had a topic and 512-token replies, so they are a stand-in.
- **vm3 alone**, two at a time: (6 x 6.39 + 6 x 6.61) / 2 = 39 h. At 9.46 h for every run: 57 h.
- **vm3 plus vm2**: vm3 does 10 runs, 65 / 2 = 33 h. vm2, one at a time, does one of each arm in about 12-21 h (its R runs took 6.96 and 13.43 h; bare runs assumed 5.3-7.5 h), so vm3 sets the finish.
- These exclude the pilot, calibration, scoring, restarts and queueing.

## What can't be matched, and what that stops us saying

- **Model**: we can't say the paper's DeepSeek-V3 result does or doesn't hold, or anything about other models.
- **Embedders**: our distances can't be set beside the paper's numbers; only our two arms can be compared.
- **1,000 rounds**: we can't say collapse is prevented rather than delayed. Of two bare runs taken to 400 rounds, one levelled off and one did not clearly do so (`results/s1/RESULT_s1_a0_plateau_v2.md`).
- **Human threads**: we can't say how close either arm is to human diversity.
- **Memory and moves change together**: we can't credit either one without more arms.
- **Number of utterances**: arms may speak different amounts in 200 rounds, hence the equal-utterance view.

## If you decide to go ahead later

Order: code and tests, calibration, rules fixed in writing, a short pilot of both arms, then the 12 runs. Each needs its own go-ahead.
