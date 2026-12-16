; Purpose: the D2 (drive-led) GoalChainer v2 domain for one omega dialogue agent: four needs, the six
; move kinds of omega_collapse/memgoal/moves.py MENU (the menu arm R draws from), and two norms.
; Need levels are deficits in [0,1] supplied by the host sensors; the band is the satisfied region.
; Expectations are designer priors (change of the deficit per attempt); v2 replaces them by sample means.

(gc-domain "Omega dialogue agent, drive-led (D2)")
(gc-policy-version omega-d2-v1)
(gc-authority advisory 0 "A move kind for the host adapter to attempt.")
(gc-estimator-ceiling deterministic advisory)
(gc-estimator-ceiling measured advisory)
(gc-estimator-ceiling human-asserted advisory)
(gc-estimator-ceiling model-proposed advisory)
(gc-estimator-ceiling receipt-calibrated advisory)

; Move kinds. Stable ids; the host maps each to the moves.py MENU name in the trailing comment.
(gc-action develop_neglected "Develop a neglected agenda atom" "Develop the agenda atom with the least recent attention." (authority advisory)) ; DevelopNeglected
(gc-action connect_clusters "Connect two clusters" "Link two agenda clusters that do not yet share an atom." (authority advisory)) ; ConnectClusters
(gc-action predict "Make a prediction" "State a testable prediction from the open agenda." (authority advisory)) ; Predict
(gc-action objection "Raise an objection" "Object to another agent's proposal." (authority advisory)) ; Objection
(gc-action revive_stale "Revive a stale thread" "Return to an open thread that has gone quiet." (authority advisory)) ; ReviveStale
(gc-action far_recall "Recall a far memory" "Bring back a dormant, distant memory into the dialogue." (authority advisory)) ; FarRecall

(gc-goal explore agent individual 1 "Add atoms that unify with nothing already on the agenda." (priority-source human:andy-operator))
(gc-goal stay_on_topic agent individual 1 "Stay close to the topic seed and the open agenda." (priority-source human:andy-operator))
(gc-goal be_taken_up agent individual 1 "Offer what other agents build on." (priority-source human:andy-operator))
(gc-goal close_open_items agent individual 1 "Answer open questions and objections." (priority-source human:andy-operator))
(gc-signal review_open "the host requests a review before the agent's turn")
(gc-signal dead_end_develop_neglected "no live target remains for develop_neglected")
(gc-signal dead_end_connect_clusters "no live target remains for connect_clusters")
(gc-signal dead_end_predict "no live target remains for predict")
(gc-signal dead_end_objection "no live target remains for objection")
(gc-signal dead_end_revive_stale "no live target remains for revive_stale")
(gc-signal dead_end_far_recall "no live target remains for far_recall")
(gc-signal objection_target_own "the only objection target is the agent's own proposal")

(normally rCand_develop_neglected (signal review_open) (candidate develop_neglected))
(normally rCand_connect_clusters (signal review_open) (candidate connect_clusters))
(normally rCand_predict (signal review_open) (candidate predict))
(normally rCand_objection (signal review_open) (candidate objection))
(normally rCand_revive_stale (signal review_open) (candidate revive_stale))
(normally rCand_far_recall (signal review_open) (candidate far_recall))
(normally rPermit (candidate ?a) (may (do ?a)))
; Dead-end veto: a kind with no live target is forbidden.
(always rDeadEnd_develop_neglected (signal dead_end_develop_neglected) (forbidden (do develop_neglected)))
(always rDeadEnd_connect_clusters (signal dead_end_connect_clusters) (forbidden (do connect_clusters)))
(always rDeadEnd_predict (signal dead_end_predict) (forbidden (do predict)))
(always rDeadEnd_objection (signal dead_end_objection) (forbidden (do objection)))
(always rDeadEnd_revive_stale (signal dead_end_revive_stale) (forbidden (do revive_stale)))
(always rDeadEnd_far_recall (signal dead_end_far_recall) (forbidden (do far_recall)))
; Object forbidden against the agent's own proposal.
(always rNoSelfObjection (signal objection_target_own) (forbidden (do objection)))

(gc-need novelty explore (scale 0 1) (band 0 0.4) (drive 2) (need-source human:andy-operator))
(gc-need coherence stay_on_topic (scale 0 1) (band 0 0.4) (drive 2) (need-source human:andy-operator))
(gc-need uptake be_taken_up (scale 0 1) (band 0 0.4) (drive 2) (need-source human:andy-operator))
(gc-need closure close_open_items (scale 0 1) (band 0 0.4) (drive 2) (need-source human:andy-operator))
(gc-need-expectation develop_neglected novelty -0.15 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation develop_neglected coherence -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation develop_neglected uptake -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation develop_neglected closure -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation connect_clusters novelty -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation connect_clusters coherence -0.15 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation connect_clusters uptake -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation connect_clusters closure -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation predict novelty -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation predict coherence -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation predict uptake -0.15 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation predict closure -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation objection novelty -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation objection coherence -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation objection uptake -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation objection closure -0.15 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation revive_stale novelty -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation revive_stale coherence -0.1 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation revive_stale uptake -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation revive_stale closure -0.15 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation far_recall novelty -0.15 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation far_recall coherence 0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation far_recall uptake -0.05 human-asserted (expectation-source human:protocosmo2-prior))
(gc-need-expectation far_recall closure -0.05 human-asserted (expectation-source human:protocosmo2-prior))
