#!/bin/sh
# One-command entry point behind `make run`.
#
#   MM_MODE=auto   (default) use Docker if the engine is reachable, else local
#   MM_MODE=docker build + run the pinned container (fails if Docker is down)
#   MM_MODE=local  hash-locked virtualenv on the host's Python 3.11
#
# Both paths execute the same scripts/run_all.sh (tests -> evaluation -> bench)
# and write reports to ./reports. Exit code is non-zero on any test failure or
# invariant violation.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd)
IMAGE="${IMAGE:-aegis-mm:1.0.0}"
MODE="${MM_MODE:-auto}"

docker_up() {
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1
}

run_docker() {
  echo "== mode: docker ($IMAGE) =="
  docker build -t "$IMAGE" .
  mkdir -p "$ROOT/reports"
  chmod a+rwx "$ROOT/reports" 2>/dev/null || true
  HOST_REPORTS="$ROOT/reports"
  if command -v cygpath >/dev/null 2>&1; then
    # Git Bash / MSYS on Windows: hand Docker a native path and stop MSYS
    # from rewriting the container-side path.
    HOST_REPORTS=$(cygpath -w "$ROOT/reports")
    export MSYS_NO_PATHCONV=1
  fi
  docker run --rm -v "$HOST_REPORTS:/app/reports" "$IMAGE"
}

find_python() {
  # Prefer an exact 3.11 interpreter (the pinned version); accept newer 3.x
  # with a warning so a grader without 3.11 still gets a run.
  for c in python3.11 "py -3.11" python3 python py; do
    v=$($c -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null) || continue
    case "$v" in
      3.11) echo "$c"; return 0 ;;
    esac
  done
  for c in python3 python py; do
    v=$($c -c 'import sys; print(int(sys.version_info >= (3, 11)))' 2>/dev/null) || continue
    if [ "$v" = "1" ]; then
      echo "warning: Python 3.11 not found; using $($c --version 2>&1) (pinned: 3.11)" >&2
      echo "$c"; return 0
    fi
  done
  return 1
}

run_local() {
  PY=$(find_python) || { echo "error: need Docker or Python >= 3.11" >&2; exit 2; }
  echo "== mode: local virtualenv ($($PY --version 2>&1)) =="
  if [ ! -d .venv ]; then
    $PY -m venv .venv
  fi
  if [ -x .venv/bin/python ]; then VPY=.venv/bin/python; else VPY=.venv/Scripts/python.exe; fi
  "$VPY" -m pip install --quiet --disable-pip-version-check \
    --require-hashes --no-deps -r requirements-dev.lock
  mkdir -p reports
  # same environment the container sets
  PATH="$(dirname "$VPY"):$PATH" \
  PYTHONPATH="$ROOT/src" PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 \
  HYPOTHESIS_PROFILE=ci MM_OUT="${MM_OUT:-$ROOT/reports}" \
    sh scripts/run_all.sh
}

case "$MODE" in
  docker) run_docker ;;
  local)  run_local ;;
  auto)
    if docker_up; then
      run_docker
    else
      echo "Docker engine not reachable -> falling back to the local hash-locked virtualenv"
      run_local
    fi ;;
  *) echo "unknown MM_MODE=$MODE (auto|docker|local)" >&2; exit 2 ;;
esac
