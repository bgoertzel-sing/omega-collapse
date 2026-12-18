# Do3: why the r_mock_200_seed7 digest changed

| run | code | thresholds | digest | first 20 rounds |
|---|---|---|---|---|
| committed before (fb77bdd tree; v2 regen 26f4239 kept it) | pre-round-3 | A-calib abs | 49550fa1 | c47102fd |
| dev3_runs/do3_old_f448 (12:18-13:03) | Do1 (8f8813f) | f448cf449e81 | 60e8988d | 59fa5132 |
| regenerated, committed 87c1276 | fb77bdd | 68bbfee20869 | 3b888ffc | 746d1f0f |

First difference, old vs new: controller_log.jsonl line 2 (round 1, turn 0 observe event: n_open 2 old vs 1 new; line 1, the round-1 move event, is the same).
- n_open 2 -> 1: Do1. Closure/Coherence now read the turn's own questions and objections (drive_hook.turn_open_texts) instead of the whole open agenda.
- level_after [.40,.55,.55,.40] -> [.456,.475,.55,.45]: the threshold change to 68bbfee (relative closure/uptake).
The do3_old_f448 run separates the two causes: it has n_open=1 as in the new run and the old closure level .40, and its digest matches neither of the other two runs.
The runtime is not a cause: the v2-runtime regen at 26f4239 kept the old digest.
In transcript.txt the first difference is at round 13. Everything after that follows from the different controller levels.
