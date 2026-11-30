"""OCR for scanned pages (ADR-002).

One page in, word boxes out — in PDF points, so OCR words slot into the same
word index extractable text uses. Tesseract is the default CPU backend
(subprocess, TSV confidence). PaddleOCR is an optional detect+recognize
backend selected with REDACTOR_OCR_BACKEND=paddle. Automatic language
selection still uses Tesseract OSD even when Paddle is the recognizer;
set REDACTOR_OCR_LANG explicitly to run Paddle without Tesseract.

Limitation (documented): coordinates assume unrotated pages; rotated scans
come out usable but boxes may be offset — review catches them, and the
re-OCR verification still guards the export.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re
from statistics import median

import fitz

from redactor.config import get_settings


@lru_cache(maxsize=1)
def tesseract_available() -> bool:
    try:
        subprocess.run(
            [get_settings().tesseract_bin, "--version"], capture_output=True, timeout=20
        )
        return True
    except Exception:
        return False


def _ocr_backend() -> str:
    return get_settings().ocr_backend.strip().lower()


def ocr_available() -> bool:
    """True when the configured OCR backend can run."""
    if _ocr_backend() == "paddle":
        from redactor.ocr.paddle import paddle_available

        return paddle_available()
    return tesseract_available()


class OcrError(RuntimeError):
    pass


def classify_ocr_skip(exc: OcrError) -> str:
    """Stable skip token for session/UI; not a free-form exception string."""
    msg = str(exc).lower()
    if "timed out" in msg:
        return "timeout"
    if "not found" in msg or "install it" in msg:
        return "unavailable"
    if "quality is too low" in msg:
        return "low_quality"
    return "error"


@dataclass(frozen=True)
class OcrWord:
    """One recognized word, rect in PDF points (top-left origin, y-down)."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    confidence: float  # 0.0-1.0
    block: int = 0  # tesseract block number (line grouping for the index)
    line: int = 0


_SCRIPT_LANG = {
    "Korean": "kor",
    "Japanese": "jpn",
    "Han": "chi_sim",
    "HanS": "chi_sim",
    "HanT": "chi_tra",
    "Latin": "eng",
}


def script_to_ocr_lang(script: str, available: set[str]) -> str:
    """Map Tesseract OSD's script name to an installed OCR model.

    Non-Latin scripts fail closed when their model is missing. Silently
    falling back to English is what turned a Korean contract into plausible-
    looking garbage and poisoned every detector downstream.
    """
    lang = _SCRIPT_LANG.get(script, "eng")
    if lang not in available:
        raise OcrError(
            f"OCR detected {script or 'an unknown script'}, but the required "
            f"Tesseract language data ({lang}) is not installed. Install that "
            "language pack or set REDACTOR_OCR_LANG explicitly."
        )
    return lang


def ocr_quality_ok(words: list[OcrWord], minimum: float) -> bool:
    """True when recognized words are reliable enough to enter detection."""
    if not words:
        return True
    return median(w.confidence for w in words) >= minimum


def ocr_psm_for_lang(lang: str) -> str:
    """Korean contracts OCR more accurately as one uniform text block."""
    return "6" if "kor" in lang.split("+") else "3"


@lru_cache(maxsize=1)
def _tesseract_languages() -> set[str]:
    settings = get_settings()
    try:
        result = subprocess.run(
            [settings.tesseract_bin, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except subprocess.TimeoutExpired as exc:
        raise OcrError("tesseract timed out after 20s") from exc
    if result.returncode != 0:
        raise OcrError("could not list installed Tesseract language data")
    return {
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip() and not line.startswith("List of available languages")
    }


def _detect_script(image_path: Path) -> str:
    settings = get_settings()
    try:
        result = subprocess.run(
            [
                settings.tesseract_bin,
                str(image_path),
                "stdout",
                "-l",
                "osd",
                "--psm",
                "0",
            ],
            capture_output=True,
            text=True,
            timeout=settings.ocr_timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise OcrError(
            f"tesseract timed out after {settings.ocr_timeout_seconds:.0f}s"
        ) from exc
    output = "\n".join((result.stdout, result.stderr))
    match = re.search(r"^Script:\s*(\S+)", output, re.MULTILINE)
    if result.returncode != 0 or not match:
        # Sparse/redacted pages may not contain enough characters for OSD.
        # Use English provisionally; the median-confidence gate below still
        # rejects a non-English page when that fallback produces garbage.
        return "Latin"
    return match.group(1)


def _resolve_ocr_lang(image_path: Path) -> str:
    configured = get_settings().ocr_lang.strip()
    if configured and configured.lower() != "auto":
        return configured
    return script_to_ocr_lang(_detect_script(image_path), _tesseract_languages())


_CJK_MODELS = ("kor", "jpn", "chi_sim", "chi_tra")


def _run_tesseract(
    image_path: Path,
    scale: float,
    lang: str | None = None,
    *,
    enforce_quality: bool = True,
    retry_cjk: bool = True,
) -> list[OcrWord]:
    """OCR an image file and return words with bboxes scaled by `scale`."""
    settings = get_settings()
    lang = lang or _resolve_ocr_lang(image_path)
    cmd = [
        settings.tesseract_bin,
        str(image_path),
        "stdout",
        "-l",
        lang,
        "--psm",
        ocr_psm_for_lang(lang),
        "tsv",
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=settings.ocr_timeout_seconds
        )
    except subprocess.TimeoutExpired as exc:
        raise OcrError(
            f"tesseract timed out after {settings.ocr_timeout_seconds:.0f}s"
        ) from exc
    except FileNotFoundError as exc:
        raise OcrError(
            "tesseract not found. Install it (brew install tesseract) or set "
            "REDACTOR_TESSERACT_BIN to the full path."
        ) from exc
    if result.returncode != 0:
        err = (result.stderr or "").strip()
        raise OcrError(f"tesseract failed (exit {result.returncode}): {err[:300]}")
    words = _parse_tsv(result.stdout, scale)
    # A handful of words is too small a sample for a reliable page-level
    # quality verdict (and is common in signatures / embedded exhibits). Let
    # those through; downstream OCR confidence still prevents bulk acceptance.
    if (
        enforce_quality
        and len(words) >= 5
        and not ocr_quality_ok(words, settings.ocr_min_median_confidence)
    ):
        # Auto mode trusts one OSD guess per document. On a page of mostly
        # digits with a little Hangul, OSD says "Japanese" and jpn reads it at
        # 6% confidence. Before refusing, let the other installed CJK models
        # read the page and keep the best one that passes the same gate.
        # The same holds for "eng": a redacted Korean page has too few glyphs
        # left for OSD, which then falls back to English (seen re-reading a
        # blacked-out DART page during export verification).
        configured = settings.ocr_lang.strip().lower()
        if retry_cjk and configured in ("", "auto") and lang in (*_CJK_MODELS, "eng"):
            best: tuple[float, list[OcrWord]] | None = None
            installed = _tesseract_languages()
            candidates = [m for m in _CJK_MODELS if m in installed]
            if {"kor", "eng"} <= installed:
                candidates.append("kor+eng")
            for other in (m for m in candidates if m != lang):
                try:
                    alt = _run_tesseract(image_path, scale, other,
                                         enforce_quality=True, retry_cjk=False)
                except OcrError:
                    continue
                score = median(w.confidence for w in alt) if alt else 0.0
                if best is None or score > best[0]:
                    best = (score, alt)
            if best is not None:
                return best[1]
        score = median(w.confidence for w in words)
        raise OcrError(
            f"OCR quality is too low to detect safely (language {lang}, median "
            f"confidence {score:.0%}). Choose the correct OCR language or use "
            "a clearer scan. No automatic proposals were created."
        )
    return words


def _contrast_stretch_gray(samples: bytes) -> bytes:
    """Expand faded gray range via a 256-entry LUT (C-speed bytes.translate)."""
    if not samples:
        return samples
    lo = min(samples)
    hi = max(samples)
    span = hi - lo
    if span < 32:
        return samples
    # Table lookup beats a per-pixel Python loop on multi-megabyte page pixmaps.
    lut = bytes((i - lo) * 255 // span if lo <= i <= hi else (0 if i < lo else 255)
                for i in range(256))
    return samples.translate(lut)


def _pgm_bytes(width: int, height: int, samples: bytes) -> bytes:
    return f"P5\n{width} {height}\n255\n".encode("ascii") + samples


def _write_page_pgm(page: fitz.Page, pgm: Path, dpi: int | None = None) -> float:
    """Rasterize page once to PGM; return pixels→PDF-points scale."""
    settings = get_settings()
    dpi = dpi if dpi is not None else settings.ocr_dpi
    scale = 72.0 / dpi
    pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
    samples = pix.samples
    if settings.ocr_contrast_stretch:
        samples = _contrast_stretch_gray(samples)
    pgm.write_bytes(_pgm_bytes(pix.width, pix.height, samples))
    return scale


def ocr_page(
    page: fitz.Page, lang: str | None = None, *, enforce_quality: bool = True
) -> list[OcrWord]:
    """Rasterize one page and OCR it. Returns words in reading order.

    When ``lang`` is None and settings use auto, OSD + OCR share one pixmap.
    """
    if _ocr_backend() == "paddle":
        from redactor.ocr.paddle import ocr_page as paddle_ocr_page

        return paddle_ocr_page(page, lang, enforce_quality=enforce_quality)
    with tempfile.TemporaryDirectory(prefix="blackbar_ocr_") as tmp:
        pgm = Path(tmp) / "page.pgm"
        scale = _write_page_pgm(page, pgm)
        if lang is None:
            lang = _resolve_ocr_lang(pgm)
        return _run_tesseract(pgm, scale, lang, enforce_quality=enforce_quality)


def _resolve_page_ocr_lang(page: fitz.Page) -> str:
    """Resolve a scanned document's language from its first indexed page."""
    with tempfile.TemporaryDirectory(prefix="blackbar_osd_") as tmp:
        pgm = Path(tmp) / "page.pgm"
        _write_page_pgm(page, pgm)
        return _resolve_ocr_lang(pgm)


def _ocr_page_auto_shared(page: fitz.Page) -> tuple[str, list[OcrWord]]:
    """One pixmap for OSD language detect + OCR (lang=auto first page)."""
    if _ocr_backend() == "paddle":
        from redactor.ocr.paddle import ocr_page_auto_shared

        return ocr_page_auto_shared(page)
    with tempfile.TemporaryDirectory(prefix="blackbar_ocr_") as tmp:
        pgm = Path(tmp) / "page.pgm"
        scale = _write_page_pgm(page, pgm)
        lang = _resolve_ocr_lang(pgm)
        return lang, _run_tesseract(pgm, scale, lang)


def ocr_image(path: str | Path) -> list[OcrWord]:
    """OCR an image file directly. Bboxes stay in the image's own pixel space
    (scale 1.0) — embedded-image redaction draws in that same space."""
    if _ocr_backend() == "paddle":
        from redactor.ocr.paddle import ocr_image as paddle_ocr_image

        return paddle_ocr_image(path)
    return _run_tesseract(Path(path), 1.0)


def _parse_tsv(tsv: str, scale: float) -> list[OcrWord]:
    """Tesseract TSV: level 5 rows are words; conf -1 marks non-word rows."""
    words: list[OcrWord] = []
    lines = tsv.splitlines()
    if not lines:
        return words
    header = lines[0].split("\t")
    idx = {name: i for i, name in enumerate(header)}
    required = (
        "level", "block_num", "line_num", "left", "top", "width", "height",
        "conf", "text",
    )
    if any(k not in idx for k in required):
        raise OcrError(f"unexpected tesseract TSV header: {header!r}")
    for line in lines[1:]:
        cols = line.split("\t")
        if len(cols) < len(header):
            continue
        if cols[idx["level"]] != "5":
            continue
        text = cols[idx["text"]].strip()
        conf = float(cols[idx["conf"]])
        if not text or conf < 0:
            continue
        left = float(cols[idx["left"]])
        top = float(cols[idx["top"]])
        width = float(cols[idx["width"]])
        height = float(cols[idx["height"]])
        words.append(
            OcrWord(
                text=text,
                x0=left * scale,
                y0=top * scale,
                x1=(left + width) * scale,
                y1=(top + height) * scale,
                confidence=conf / 100.0,
                block=int(cols[idx["block_num"]]),
                line=int(cols[idx["line_num"]]),
            )
        )
    return words


# OCR is 1-3s per page; search/replace-all re-open the document per request.
# Small keyed cache so a scanned page is OCR'd once per session.
_PAGE_CACHE: dict[tuple, list[OcrWord]] = {}
_DOCUMENT_LANG_CACHE: dict[tuple, str] = {}
_PAGE_CACHE_MAX = 64


def ocr_runtime_fingerprint() -> tuple:
    """Cache identity for backend, language, raster geometry, and Paddle engine."""
    settings = get_settings()
    backend = settings.ocr_backend.strip().lower()
    device = ""
    infer = ""
    if backend == "paddle":
        device = (settings.ocr_paddle_device or "cpu").strip().lower()
        infer = (settings.ocr_paddle_engine or "onnxruntime").strip().lower()
    return (
        backend,
        settings.ocr_lang,
        int(settings.ocr_dpi),
        bool(settings.ocr_contrast_stretch),
        device,
        infer,
    )


def ocr_page_cached(pdf_path: str | Path, page: fitz.Page) -> list[OcrWord]:
    path = Path(pdf_path)
    mtime = path.stat().st_mtime
    fingerprint = ocr_runtime_fingerprint()
    configured = get_settings().ocr_lang
    lang: str | None = None
    if configured.strip().lower() == "auto":
        document_key = (str(path), mtime, *fingerprint)
        if document_key not in _DOCUMENT_LANG_CACHE:
            # First auto page: share one pixmap between OSD and OCR.
            lang, words = _ocr_page_auto_shared(page)
            _DOCUMENT_LANG_CACHE[document_key] = lang
            key = (str(path), page.number, mtime, lang, *fingerprint)
            if len(_PAGE_CACHE) >= _PAGE_CACHE_MAX:
                _PAGE_CACHE.clear()
            _PAGE_CACHE[key] = words
            return words
        lang = _DOCUMENT_LANG_CACHE[document_key]
    key = (
        str(path),
        page.number,
        mtime,
        lang or configured,
        *fingerprint,
    )
    if key not in _PAGE_CACHE:
        if len(_PAGE_CACHE) >= _PAGE_CACHE_MAX:
            _PAGE_CACHE.clear()
        _PAGE_CACHE[key] = ocr_page(page, lang)
    return _PAGE_CACHE[key]


def ocr_text(page: fitz.Page) -> str:
    """Plain recognized text of one page (verification re-OCR uses this)."""
    try:
        return " ".join(w.text for w in ocr_page(page))
    except subprocess.TimeoutExpired as exc:
        raise OcrError(
            f"tesseract timed out after {get_settings().ocr_timeout_seconds:.0f}s"
        ) from exc
