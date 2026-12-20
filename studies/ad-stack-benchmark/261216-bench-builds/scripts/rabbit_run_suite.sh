#!/bin/bash
# usage: rabbit_run_suite.sh <worktree> <logdir> <jobs>   (run inside the container)
# Copied from /work/submit/lavezzo/alphaS/rabbit-validate-fdb007ca-logs/run_suite.sh (the fdb007ca validation); wums from bench-wrem.
# Mirrors fdb007ca .github/workflows/main.yml all-unit-tests: collect, then one pytest process per file.
set -o pipefail
source /opt/venv/bin/activate
WT=$1; export LOGS=$2; JOBS=${3:-4}
export PYTHONPATH=$WT:/work/submit/lavezzo/alphaS/bench-wrem/wums
export PATH=$WT/bin:$PATH
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 TF_NUM_INTRAOP_THREADS=4 TF_NUM_INTEROP_THREADS=2
export UNIT_TEST_TIMEOUT=30m
cd $WT
rm -rf "$LOGS" && mkdir -p "$LOGS"
T0=$SECONDS
echo "rev $(git rev-parse --short HEAD) start $(date)" > "$LOGS/summary.txt"
python - <<'PY' >> "$LOGS/summary.txt"
import sys
from importlib.metadata import PackageNotFoundError, version
print("python", sys.version.split()[0], sys.executable)
for pkg in ("numpy","scipy","tensorflow","tensorflow-probability","h5py","hist","boost-histogram","wums","pytest"):
    try: print(pkg, version(pkg))
    except PackageNotFoundError: print(pkg, "not installed")
import rabbit, wums; print("rabbit from", rabbit.__file__); print("wums from", wums.__file__)
PY
python -m pytest tests/ --collect-only -qq --continue-on-collection-errors > "$LOGS/collected.txt" 2>&1; echo "collect rc $?" >> "$LOGS/summary.txt"
grep -o '^tests/[^:]*\.py' "$LOGS/collected.txt" | sort -u > "$LOGS/files.txt"
xargs -P "$JOBS" -I{} bash -c '
  f=$1; b="$LOGS/${f//\//_}"; t0=$SECONDS
  timeout --kill-after=1m "$UNIT_TEST_TIMEOUT" python -m pytest "$f" -q --capture=sys > "$b.log" 2>&1
  rc=$?; echo "$rc" > "$b.rc"
  echo "$f: exit $rc after $((SECONDS - t0)) s" >> "$LOGS/progress.txt"
' _ {} < "$LOGS/files.txt"
echo "done $(date) wall $((SECONDS-T0)) s" >> "$LOGS/summary.txt"
