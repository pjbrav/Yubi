#!/bin/sh
# End-to-end run: invariant/unit/property test suite, then the full
# evaluation (in-sample, out-of-sample, ablation, head-to-head) + benchmarks.
# Non-zero exit if any test fails or any invariant violation is observed.
set -eu
START=$(date +%s)
OUT="${MM_OUT:-/app/reports}"
mkdir -p "$OUT" 2>/dev/null || true
if [ ! -w "$OUT" ]; then
  echo "warning: $OUT is not writable by uid $(id -u); writing reports to /tmp/reports instead"
  OUT=/tmp/reports
  mkdir -p "$OUT"
fi

echo "== [1/2] invariant, property-based, edge-case and adversarial test suite =="
python -m pytest

echo "== [2/2] evaluation suites + benchmarks (spec: ${MM_SPEC:-data/eval_spec.json}) =="
if [ -n "${MM_WORKERS:-}" ]; then
  python -m mm all --spec "${MM_SPEC:-data/eval_spec.json}" --out "$OUT" --workers "$MM_WORKERS"
else
  python -m mm all --spec "${MM_SPEC:-data/eval_spec.json}" --out "$OUT"
fi

echo "== done in $(( $(date +%s) - START ))s; reports in $OUT (summary.md, dashboard.html, results.json, bench.json) =="
