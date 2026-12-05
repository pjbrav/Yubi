#!/bin/sh
# End-to-end run: invariant/unit/property test suite, then the full
# evaluation (in-sample, out-of-sample, ablation, head-to-head) + benchmarks.
# Non-zero exit if any test fails or any invariant violation is observed.
set -eu
START=$(date +%s)
OUT="${MM_OUT:-/app/reports}"
mkdir -p "$OUT" 2>/dev/null || true
# A bind-mounted reports/ dir can hold files from an earlier run (or a fresh
# git checkout) owned by another uid, e.g. the host user. We may not be able to
# overwrite those, but a writable directory lets us delete them first.
for f in summary.md dashboard.html results.json bench.json; do rm -f "$OUT/$f" 2>/dev/null || true; done
# a stale subdirectory we cannot empty (foreign owner, mode 755) is moved aside
for d in real real_holdout; do
  rm -rf "$OUT/$d" 2>/dev/null || mv "$OUT/$d" "$OUT/$d.stale.$$" 2>/dev/null || true
done
STALE=""
for f in summary.md dashboard.html results.json bench.json real/results.json real_holdout/results.json; do
  [ -e "$OUT/$f" ] && [ ! -w "$OUT/$f" ] && STALE="$f"
done
if [ ! -w "$OUT" ] || [ -n "$STALE" ]; then
  echo "warning: $OUT (or $STALE in it) is not writable by uid $(id -u); writing reports to /tmp/reports instead"
  OUT=/tmp/reports
  mkdir -p "$OUT"
fi

echo "== [1/2] test suite (runs alongside the evaluation; its report follows) and [2/2] evaluation suites + benchmarks (spec: ${MM_SPEC:-data/eval_spec.json}) =="
# The tests use one core and the evaluation spreads over all of them, so running
# them together hides the tests' wall time. Both must pass.
TEST_LOG=$(mktemp)
python -m pytest > "$TEST_LOG" 2>&1 &
TEST_PID=$!
EVAL_RC=0
if [ -n "${MM_WORKERS:-}" ]; then
  python -m mm all --spec "${MM_SPEC:-data/eval_spec.json}" --out "$OUT" --workers "$MM_WORKERS" || EVAL_RC=$?
else
  python -m mm all --spec "${MM_SPEC:-data/eval_spec.json}" --out "$OUT" || EVAL_RC=$?
fi
TEST_RC=0
wait "$TEST_PID" || TEST_RC=$?
echo "== test suite =="
cat "$TEST_LOG"
rm -f "$TEST_LOG"
if [ "$TEST_RC" -ne 0 ] || [ "$EVAL_RC" -ne 0 ]; then
  echo "FAILED: tests exit $TEST_RC, evaluation exit $EVAL_RC"
  exit 1
fi

echo "== done in $(( $(date +%s) - START ))s; reports in $OUT (summary.md, dashboard.html, results.json, bench.json) =="
