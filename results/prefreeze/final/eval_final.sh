#!/bin/sh
# answer 3 (cos 14:34): README three-step path ONCE. Step 1 was done in attempt 3 (pf_out/equalized).
# Frozen code at manifest commit, same settings as eval.sh. No OpenAI.
cd /home/omegarunner/work/oc-pf
PY="env -u PYTHONPATH HF_HOME=/home/omegarunner/work/oc-sensor/.venv/hf HF_HUB_OFFLINE=1 PYTHONPATH=. ../oc-sensor/.venv/bin/python"
E=/home/omegarunner/work/pf_eval; Q=/home/omegarunner/work/pf_out/equalized; OUT=/home/omegarunner/work/pf_out/final
date -u +%FT%TZ > $OUT/step2.started
$PY -m omega_collapse.eval.judge_runs --runs-dir $Q --base-url "$EMBEDDING_BASE_URL" --key-env EMBEDDING_API_KEY --skip-unusable > $OUT/judge_eq.json 2> $OUT/judge_eq.err
echo "judge_runs rc=$?" > $OUT/step2.rc
[ "$(cat $OUT/step2.rc)" = "judge_runs rc=0" ] || exit 1
date -u +%FT%TZ > $OUT/step3.started
$PY -m omega_harness.s2_eval --results $E --cache-dir /home/omegarunner/work/pf_cache --judge-dir $E \
  --margin-file results/prefreeze/m_order.json --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024 \
  --base-url "$EMBEDDING_BASE_URL" --key-env EMBEDDING_API_KEY \
  --judge-equal-dir $Q --out $OUT/s2_eval > $OUT/s2_eval.stdout 2> $OUT/s2_eval.err
echo "s2_eval rc=$?" > $OUT/step3.rc
