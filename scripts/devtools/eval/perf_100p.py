"""Success-criteria performance run: 100-page text PDF, full pipeline.

Criterion (planning/10_SUCCESS_CRITERIA.md): 100-page text PDF in Balanced
mode on the target M4 16GB: <= 8 min wall clock, <= 10 GB RAM, no crash.

Measures the whole pipeline — index, hybrid detect, locate, apply, verify —
and samples this process's peak RSS.

Usage: .venv/bin/python scripts/devtools/eval/perf_100p.py [--pages 100] [--mode enhanced]
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts" / "devtools" / "eval"))

import psutil  # noqa: E402

from perf_sample import build_pdf  # noqa: E402
from redactor.detection.engine import build_engine  # noqa: E402
from redactor.models import Proposal, ProposalStatus  # noqa: E402
from redactor.pdf.document import PdfDocument  # noqa: E402
from redactor.pdf.locate import locate  # noqa: E402
from redactor.pdf.redact import TextRequirement, apply_redactions, verify_redaction  # noqa: E402

GATE_SECONDS = 8 * 60
GATE_RSS_GB = 10.0


class RssSampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.peak = 0
        self._stop = threading.Event()

    def run(self):
        proc = psutil.Process()
        while not self._stop.is_set():
            self.peak = max(self.peak, proc.memory_info().rss)
            self._stop.wait(0.5)

    def stop(self):
        self._stop.set()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=int, default=100)
    parser.add_argument(
        "--mode",
        choices=["regex", "deterministic", "enhanced"],
        default="enhanced",
    )
    args = parser.parse_args()

    sampler = RssSampler()
    sampler.start()
    timings: dict[str, float] = {}
    t_start = time.monotonic()

    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = Path(tmp) / "perf100.pdf"
        out_path = Path(tmp) / "perf100_redacted.pdf"
        build_pdf(args.pages, pdf_path)
        timings["generate"] = time.monotonic() - t_start

        t = time.monotonic()
        engine = build_engine(args.mode)
        timings["engine_init"] = time.monotonic() - t

        t = time.monotonic()
        with PdfDocument(pdf_path) as doc:
            timings["index"] = time.monotonic() - t

            t = time.monotonic()
            spans = engine.detect(doc.text)
            timings["detect"] = time.monotonic() - t

            t = time.monotonic()
            proposals = [
                Proposal(
                    id=str(i),
                    span=span,
                    boxes=locate(doc, span.start, span.end),
                    status=ProposalStatus.ACCEPTED,
                )
                for i, span in enumerate(spans)
            ]
            proposals = [p for p in proposals if p.boxes]
            boxes = [b for p in proposals for b in p.boxes]
            timings["locate"] = time.monotonic() - t

        t = time.monotonic()
        apply_redactions(pdf_path, boxes, out_path)
        timings["apply"] = time.monotonic() - t

        t = time.monotonic()
        counts: dict[str, int] = {}
        for p in proposals:
            counts[p.span.text] = counts.get(p.span.text, 0) + 1
        requirements = [TextRequirement(t_, c) for t_, c in counts.items()]
        result = verify_redaction(pdf_path, out_path, requirements)
        timings["verify"] = time.monotonic() - t

    total = time.monotonic() - t_start
    sampler.stop()
    rss_gb = sampler.peak / 1e9

    print(f"\npages={args.pages} mode={args.mode}")
    for k, v in timings.items():
        print(f"{k:12s} {v:8.1f}s")
    print(f"{'TOTAL':12s} {total:8.1f}s  (gate {GATE_SECONDS}s)")
    print(f"proposals: {len(proposals)}  boxes: {len(boxes)}")
    print(f"extraction-safe: {result.safe}" + (f"  LEAKS: {result.leaks[:3]}" if not result.safe else ""))
    print(f"peak RSS (this process): {rss_gb:.2f} GB  (gate {GATE_RSS_GB} GB)")

    ok = result.safe and total <= GATE_SECONDS and rss_gb <= GATE_RSS_GB
    print("PERF GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
