"""Run the detection eval against the labeled corpus.

Usage:
  .venv/bin/python scripts/devtools/eval/run_eval.py --mode regex          # patterns only
  .venv/bin/python scripts/devtools/eval/run_eval.py --mode deterministic  # + spaCy NER
  .venv/bin/python scripts/devtools/eval/run_eval.py --mode enhanced       # + optional local detectors

Gates (per mydocs/stages/02-plan/output/task_m02_2.md, regex gate added in task #4):
  regex:         recall >= 0.80
  deterministic: recall >= 0.85
  enhanced:      recall >= 0.85
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from redactor.detection.engine import build_engine  # noqa: E402
from redactor.evaluation import evaluate_corpus, format_report  # noqa: E402

GATES = {
    "regex": (0.80, None),
    "deterministic": (0.85, None),
    "enhanced": (0.85, None),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=list(GATES), default="deterministic")
    parser.add_argument("--corpus", default=str(REPO / "tests" / "corpus" / "pdf"))
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="walk corpus subdirectories (e.g. tests/corpus/**)",
    )
    args = parser.parse_args()

    t0 = time.monotonic()
    engine = build_engine(args.mode)
    result = evaluate_corpus(Path(args.corpus), engine, recursive=args.recursive)
    elapsed = time.monotonic() - t0

    print(format_report(result, args.mode))
    print(f"elapsed: {elapsed:.1f}s")

    recall_gate, precision_gate = GATES[args.mode]
    ok = True
    if recall_gate is not None and result.recall < recall_gate:
        print(f"FAIL: recall {result.recall:.3f} < gate {recall_gate}")
        ok = False
    if precision_gate is not None and result.precision < precision_gate:
        print(f"FAIL: precision {result.precision:.3f} < gate {precision_gate}")
        ok = False
    if ok and recall_gate is not None:
        print("GATES PASSED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
