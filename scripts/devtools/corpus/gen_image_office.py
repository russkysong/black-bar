"""Demo/manual fixture: an office file with sensitive text inside an embedded
image. Not wired into the CI gate — OCR transcription is non-deterministic
(e.g. a hyphen may read as '.'), so a committed GT tied to exact OCR output
would be flaky. The deterministic CI gate is the programmatic end-to-end test
in tests/test_office_images.py (asserts OCR-robust digit content + re-OCR
safety). This script is for hand-checking the embedded-image flow in the UI.

Run:  .venv/bin/python scripts/devtools/corpus/gen_image_office.py
"""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "tests" / "corpus" / "office_images"


def _text_png(text: str, path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (900, 160), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 44)
    except Exception:
        font = ImageFont.load_default()
    draw.text((20, 55), text, fill="black", font=font)
    img.save(path)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    from docx import Document
    from docx.shared import Inches

    img = OUT / "_exhibit.png"
    _text_png("SSN 545-12-0734  acct GFC-2025-0091", img)

    doc = Document()
    doc.add_paragraph("Deal summary (sensitive details are in the exhibit image):")
    doc.add_picture(str(img), width=Inches(6.5))
    out = OUT / "exhibit_in_docx.docx"
    doc.save(str(out))
    img.unlink()
    print(f"wrote {out} (embedded image carries an SSN + matter id)")
    print("Upload it in the UI and run Detect — the image text surfaces as OCR proposals.")


if __name__ == "__main__":
    main()
