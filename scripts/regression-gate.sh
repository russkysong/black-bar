#!/usr/bin/env bash
# Blackbar regression gate
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SKIP_OCR=0
for arg in "$@"; do
  case "$arg" in
    --skip-ocr) SKIP_OCR=1 ;;
    --help|-h)
      echo "Usage: scripts/regression-gate.sh [--skip-ocr]"
      exit 0
      ;;
  esac
done

PY="${ROOT}/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "ERROR: missing .venv python"
  exit 1
fi

PASS=0
FAIL=0
run() {
  local name="$1"
  shift
  echo ""
  echo "==> $name"
  if "$@"; then
    echo "PASS $name"
    PASS=$((PASS + 1))
  else
    echo "FAIL $name"
    FAIL=$((FAIL + 1))
  fi
}

echo "Blackbar regression gate (root=$ROOT)"

run "watchlist + search" \
  "$PY" -m pytest tests/test_watchlist.py tests/test_search_redact_matching.py -q --tb=line

run "held-out pytest floors" \
  "$PY" -m pytest tests/test_detection.py tests/test_detection_korean.py -k held_out -q --tb=line

run "language-accuracy held-out eval" \
  "$PY" scripts/devtools/eval/run_eval.py --mode deterministic --corpus tests/corpus/held_out --recursive

if [[ $SKIP_OCR -eq 1 ]]; then
  echo ""
  echo "SKIP OCR smoke (--skip-ocr)"
else
  run "OCR smoke" \
    "$PY" -m pytest tests/test_ocr.py -q --tb=line
fi

echo ""
echo "==== Blackbar gate: $PASS passed, $FAIL failed ===="
[[ $FAIL -eq 0 ]]

