# Seed-2 judge: same recipe as s1_oa_arms/judge/run.sh (deepseek, $0 hive endpoint), seed2-only runs dir so seeds0-1 judge.json untouched. Key never printed.
# 18:58: runs_bdp = finished B/Dthin/P only (A_s2 running); A_s2 judged later in runs_ab (A_s2+B_s2), ref B_s2.
W=/hive/protomega/work/omega-collapse; Q=$W/s1_seed2
cd $W/wt-third-seed; export TMPDIR=$W/tmp
export JUDGE_API_KEY="$EMBEDDING_API_KEY"
env -u PYTHONPATH timeout 7200 $W/repo/.venv/bin/python -m omega_collapse.eval.judge_runs --runs-dir $Q/judge/runs_bdp --base-url "$EMBEDDING_BASE_URL" --ref-arm B --windows 5 --max-tokens 32000 --skip-unusable > $Q/judge/judge.out 2>&1
echo "$(date -u +%H:%M:%S) judge rc=$?" >> $Q/judge/judge.out
