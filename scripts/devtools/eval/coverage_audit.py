#!/usr/bin/env python3
"""Coverage audit with document-redactor-style ship gate.

Usage:
    python scripts/devtools/eval/coverage_audit.py [--mode deterministic] [--corpus tests/corpus]
    python scripts/devtools/eval/coverage_audit.py --doc path/to/file.pdf --gt path/to/file.gt.json

Exit 0 when recall >= 90% and precision >= 70%; exit 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from redactor.detection.engine import build_engine  # noqa: E402
from redactor.evaluation import (  # noqa: E402
    evaluate_corpus,
    evaluate_doc,
    format_report,
    read_canonical_text,
    _normalize_gt,
)


RECALL_SHIP = 0.90
PRECISION_SHIP = 0.70
FP_RATE_WARN = 0.30


def _decision(recall: float, precision: float) -> tuple[str, int]:
    fp_rate = 1.0 - precision if precision < 1.0 else 0.0
    if recall >= RECALL_SHIP and precision >= PRECISION_SHIP:
        return "SHIP", 0
    if recall >= 0.80 and fp_rate < FP_RATE_WARN:
        return "TUNE (borderline recall)", 1
    if recall >= RECALL_SHIP and fp_rate >= FP_RATE_WARN:
        return "TUNE (high false positives)", 1
    return "BLOCK (recall below 80%)", 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Blackbar detection coverage audit")
    parser.add_argument(
        "--mode",
        default="deterministic",
        choices=["regex", "deterministic", "enhanced"],
    )
    parser.add_argument("--corpus", type=Path, default=ROOT / "tests" / "corpus")
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--doc", type=Path, help="Single document path")
    parser.add_argument("--gt", type=Path, help="Ground truth JSON for --doc")
    args = parser.parse_args(argv)

    engine = build_engine(args.mode)

    if args.doc:
        if not args.gt:
            print("ERROR: --gt required with --doc", file=sys.stderr)
            return 2
        gt = _normalize_gt(json.loads(args.gt.read_text()))
        text = read_canonical_text(args.doc)
        detected = engine.detect(text)
        from redactor.evaluation import EvalResult

        result = EvalResult(docs=[evaluate_doc(args.doc, gt, detected, text)])
    else:
        result = evaluate_corpus(args.corpus, engine, recursive=args.recursive)

    print(format_report(result, args.mode))
    decision, code = _decision(result.recall, result.precision)
    print(f"\nSHIP GATE: {decision}")
    print(f"  recall    {result.recall:.3f} (ship >= {RECALL_SHIP})")
    print(f"  precision {result.precision:.3f} (ship >= {PRECISION_SHIP})")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
