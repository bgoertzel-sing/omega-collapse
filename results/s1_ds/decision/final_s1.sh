# 05:34 12-07: after the judge_runs rc line -> combined scoring of all DS runs (cached embeddings) for cross_run -> decide_s1.py
W=/hive/protomega/work/omega-collapse; cd $W; LOG=$W/pilot_queue.log
until grep -q "judge_runs rc=" $LOG; do sleep 60; done
mkdir -p score_ds/runs_all; for d in pilot/*_s[0-9]; do r=$(basename $d); [ -f $d/transcript.jsonl ] && ln -sfn ../../pilot/$r score_ds/runs_all/$r; done
# judge.json lives in judge_ds/<run>/; pipeline reads <run_dir>/judge.json -> copy judge.json into pilot dirs if not there
for j in judge_ds/*/judge.json; do r=$(basename $(dirname $j)); [ -e pilot/$r/judge.json ] || cp $j pilot/$r/judge.json; done
cd repo; export PATH=$W/bin:$PATH HF_HOME=$PWD/.venv/hf TMPDIR=/tmp
env -u PYTHONPATH .venv/bin/python -m omega_collapse.eval.pipeline --runs-dir $W/score_ds/runs_all --cache-dir $W/score_ds/cache --out $W/score_ds/ALL_score.json --cross-check-model WhereIsAI/UAE-Large-V1 --dim 1024 --base-url "$EMBEDDING_BASE_URL" --key-env EMBEDDING_API_KEY > $W/score_ds/ALL_score.log 2>&1
echo "$(date -u +%H:%M:%S) ALL scored rc=$? (final_s1.sh)" >> $LOG
cd $W; .venv_py=repo/.venv/bin/python; repo/.venv/bin/python decide_s1.py score_ds/ALL_score.json > decide_s1.out 2>&1
echo "$(date -u +%H:%M:%S) decide_s1 done (final_s1.sh)" >> $LOG
