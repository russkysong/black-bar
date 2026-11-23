"""Scanned-PDF corpus: rasterized variants of labeled text fixtures.

Each source fixture from tests/corpus/pdf is rendered to images (200 DPI,
a realistic office-scanner resolution) and written as an image-only PDF to
tests/corpus/scanned, with the GT copied verbatim — so the eval measures the
full OCR + detection chain against the same ground truth the text corpus
uses. Deterministic: re-running reproduces identical fixtures.

Run:  .venv/bin/python scripts/devtools/corpus/gen_scanned.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import fitz

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

SRC_DIR = REPO / "tests" / "corpus" / "pdf"
OUT_DIR = REPO / "tests" / "corpus" / "scanned"

# A representative subset: signatures/aliases (nda), narrow wrapped entities
# (wrap_test), and the checksummed identifier types (financial_disclosure).
SOURCES = ["nda_two_party", "wrap_test_contract", "financial_disclosure"]

DPI = 200


def rasterize(src: Path, out: Path) -> int:
    src_doc = fitz.open(src)
    out_doc = fitz.open()
    for page in src_doc:
        pix = page.get_pixmap(dpi=DPI)
        new = out_doc.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(page.rect, pixmap=pix)
    pages = len(out_doc)
    src_doc.close()
    out_doc.save(out, deflate=True)
    out_doc.close()
    return pages


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in SOURCES:
        src = SRC_DIR / f"{name}.pdf"
        out = OUT_DIR / f"{name}_scanned.pdf"
        pages = rasterize(src, out)
        shutil.copyfile(SRC_DIR / f"{name}.gt.json", OUT_DIR / f"{name}_scanned.gt.json")
        print(f"{out.name}: {pages} pages rasterized at {DPI} DPI")


if __name__ == "__main__":
    main()
