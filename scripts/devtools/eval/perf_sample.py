"""Timing sample: hybrid detection on a generated N-page contract.

Builds a synthetic contract by tiling the corpus generator's MSA pages with
varied entities, then times detect (per layer) and reports memory. Used for
the Stage 4 30-page sample and scaled up by perf_100p.py in Stage 7.

Usage: .venv/bin/python scripts/devtools/eval/perf_sample.py [--pages 30] [--mode enhanced]
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts" / "devtools" / "corpus"))

import fitz  # noqa: E402

from gen_contracts import MARGIN, PAGE_H, PAGE_W  # noqa: E402
from redactor.detection.engine import build_engine  # noqa: E402
from redactor.pdf.document import PdfDocument  # noqa: E402

_PARTIES = [
    ("Acme Holdings LLC", "Margaret Ellison", "$1,250,000.00", "(503) 555-0147"),
    ("Birchwood Analytics Inc.", "Theodore Vance", "$87,300.00", "(212) 555-0186"),
    ("Quarrystone Capital Partners LP", "Henrietta Boateng", "$3,400,000.00", "(617) 555-0163"),
    ("Tidewater Composites LLC", "Carlotta Esposito-Marin", "$2,340.00", "(757) 555-0192"),
    ("Meridian Freight Systems Inc.", "Rosalind Achterberg", "$487,500.00", "(415) 555-0114"),
]


def build_pdf(pages: int, path: Path) -> None:
    doc = fitz.open()
    for i in range(pages):
        org, person, amount, phone = _PARTIES[i % len(_PARTIES)]
        body = (
            f"ARTICLE {i + 1}\n\n"
            f"Section {i + 1}.1. The obligations of {org} under this Agreement are "
            f"administered by {person}, who may be reached at {phone}. All payments "
            f"of {amount} shall be made on the first business day of each month, "
            f"commencing March 14, 2025, referencing Matter No. ACM-2025-{1000 + i}.\n\n"
            f"Section {i + 1}.2. Each party shall maintain the confidentiality of all "
            f"information disclosed in connection with this Agreement, subject to the "
            f"exceptions set forth in Article IV. Notices shall be sent to the address "
            f"of record at 4821 Sycamore Avenue, Suite 300, Portland, Oregon 97204.\n\n"
            f"Section {i + 1}.3. This Agreement is governed by the laws of the State "
            f"of Delaware, without regard to its conflicts-of-law principles. The "
            f"parties consent to exclusive jurisdiction in the courts located therein. "
            f"Counterparts may be executed and delivered electronically."
        )
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        page.insert_textbox(fitz.Rect(MARGIN, MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN),
                            body, fontsize=11, fontname="helv")
    doc.save(path)
    doc.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=int, default=30)
    parser.add_argument(
        "--mode",
        choices=["regex", "deterministic", "enhanced"],
        default="enhanced",
    )
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = Path(tmp) / f"perf_{args.pages}p.pdf"
        build_pdf(args.pages, pdf_path)

        t0 = time.monotonic()
        with PdfDocument(pdf_path) as doc:
            t_index = time.monotonic() - t0
            engine = build_engine(args.mode)
            t1 = time.monotonic()
            spans = engine.detect(doc.text)
            t_detect = time.monotonic() - t1

        try:
            import psutil

            rss_gb = psutil.Process().memory_info().rss / 1e9
        except ImportError:
            rss_gb = float("nan")

        print(f"pages={args.pages} mode={args.mode}")
        print(f"index: {t_index:.1f}s  detect: {t_detect:.1f}s  total: {t_index + t_detect:.1f}s")
        print(f"spans: {len(spans)}  rss: {rss_gb:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
