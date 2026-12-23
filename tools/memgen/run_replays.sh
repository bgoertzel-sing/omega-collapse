#!/bin/sh
# M1 replays (docs/MEMGEN_SPEC.md). Usage: tools/memgen/run_replays.sh OUTDIR RUN [MAX_RECORDS] [TAG]
# Writes OUTDIR/RUN.plants.json, OUTDIR/RUN.off[TAG].json and OUTDIR/RUN.on[TAG].json (flag off / WMTM_WM_TURNOVER=1).
# A generated run with planted pairs (s1_run --plan wrote RUNS/RUN/plants.json) is scored on those plants as they are
# (replay.py --generated, no overlay); any other run gets the overlay plants of tools/memgen/plant.py, as before.
set -eu
OUT=$1; RUN=$2; MAX=${3:-0}; TAG=${4:-}
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
PY=${PY:-/hive/protocosmo/work/omega-collapse/.venv/bin/python}
RUNS=${RUNS:-/hive/protocosmo/work/dev6-check/results/dev_round_6/runs}
T=$RUNS/$RUN/transcript.jsonl
[ -f "$T" ] || T=$ROOT/results/s1_oa/runs/$RUN/transcript.jsonl
export WMTM_PATH=${WMTM_PATH:-/hive/protocosmo/work/wmtm-65cb77a} PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 HF_HOME=${HF_HOME:-/hive/protocosmo/work/cache/hf-bge-small} \
  OMEGA_ALLOW_WMTM_DRIFT=1 PATH=/hive/protocosmo/toolchain/env/bin:$PATH
# Replay pin: the order tests WMTM main 65cb77a (not the omega-collapse PINS.md pin 007ca489, which needs
# OMEGA_ALLOW_WMTM_DRIFT=1 above). Refuse any other checkout and print the commit into the run's log.
WMTM_REPLAY_PIN=65cb77abc3c66c73f87acc1d16f094320f56ce00
C=$(git -C "$WMTM_PATH" rev-parse HEAD) || { echo "refused: cannot read WMTM commit at $WMTM_PATH" >&2; exit 1; }
[ "$C" = "$WMTM_REPLAY_PIN" ] || { echo "refused: WMTM at $WMTM_PATH is $C, replay pin $WMTM_REPLAY_PIN" >&2; exit 1; }
[ -z "$(git -C "$WMTM_PATH" status --porcelain --untracked-files=no)" ] || { echo "refused: WMTM checkout has local changes" >&2; exit 1; }
echo "WMTM $C at $WMTM_PATH"
mkdir -p "$OUT"; cd "$ROOT"
GEN=
if [ -f "$(dirname "$T")/plants.json" ]; then
  cp "$(dirname "$T")/plants.json" "$OUT/$RUN.plants.json"; GEN=--generated
else
  $PY tools/memgen/plant.py "$T" "$OUT/$RUN.plants.json"
fi
env -u WMTM_WM_TURNOVER $PY tools/memgen/replay.py --transcript "$T" --plants "$OUT/$RUN.plants.json" $GEN --max-records "$MAX" --out "$OUT/$RUN.off$TAG.json"
WMTM_WM_TURNOVER=1 $PY tools/memgen/replay.py --transcript "$T" --plants "$OUT/$RUN.plants.json" $GEN --max-records "$MAX" --out "$OUT/$RUN.on$TAG.json"
