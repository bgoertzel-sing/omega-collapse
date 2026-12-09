# usage: score.sh RUNS_DIR OUT [extra pipeline args]  -- real text-embedding-3-large, shared cache; key read from file, never printed
W=/hive/protomega/work/omega-collapse; O=$W/s1_oa
cd $W/wt-s1-openai; export TMPDIR=/tmp
OPENAI_API_KEY=$(cat /hive/protomega/secrets/openai_key) env -u PYTHONPATH $W/repo/.venv/bin/python -m omega_collapse.eval.pipeline --runs-dir $1 --cache-dir $O/cache --out $2 $3 > $2.log 2>&1
echo "$(date -u +%H:%M:%S) score $2 rc=$?" >> $O/queue.log
