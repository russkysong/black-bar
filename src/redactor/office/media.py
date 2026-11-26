"""Embedded raster images in office files: list, OCR, and pixel-redact.

Office files (.docx/.pptx/.xlsx) are zips; embedded images live under
word/media/, ppt/media/, xl/media/. Text inside those images (scanned
signature blocks, screenshots, pasted exhibits) is invisible to the
text-layer detectors and — because LibreOffice rasterizes images straight
into the PDF proof — would otherwise survive in the "redacted" output.

This module OCRs each raster image and, on export, paints solid black
rectangles over accepted regions in the image bytes, writing the image back
into the zip so the pixels are destroyed in both the censored file and the
proof. Per ADR-002, image content is box-redacted regardless of the
document's text mode.
"""

from __future__ import annotations

import io
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from posixpath import dirname, join as posix_join, normpath

# Raster formats tesseract/Pillow can read; vector (emf/wmf) is skipped.
_RASTER_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".gif")
_IMAGE_REL_SUFFIXES = ("/image",)
_CHART_REL_SUFFIXES = ("/chart",)


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def resolve_opc_target(rels_path: str, target: str) -> str:
    """Resolve a relationship Target against the part that owns the .rels file."""
    target = (target or "").replace("\\", "/").strip()
    if not target or "://" in target:
        return ""
    if target.startswith("/"):
        return target.lstrip("/")
    rels_path = rels_path.replace("\\", "/")
    base = dirname(rels_path)
    if base.endswith("/_rels") or base.endswith("_rels"):
        base = dirname(base)
    resolved = normpath(posix_join(base, target) if base else target)
    return resolved.lstrip("./")


def _is_visual_reltype(reltype: str) -> bool:
    lower = reltype.lower()
    return any(lower.endswith(suffix) for suffix in _IMAGE_REL_SUFFIXES + _CHART_REL_SUFFIXES)


def list_unrendered_visuals(path: str | Path) -> list[str]:
    """Embedded images/charts a text-only native proof cannot draw.

    Discovery is by OPC image/chart relationships, not ZIP folder names.
    HWPX packages list their pictures in the content.hpf manifest instead.
    """
    if Path(path).suffix.lower() == ".hwpx":
        from redactor.hwpx.document import list_visuals

        return list_visuals(path)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        zip_names = {name.replace("\\", "/") for name in names if not name.endswith("/")}
        found: set[str] = set()
        for name in names:
            rels_path = name.replace("\\", "/")
            if not rels_path.endswith(".rels"):
                continue
            try:
                root = ET.fromstring(z.read(name))
            except ET.ParseError:
                continue
            for el in root.iter():
                if _local_tag(el.tag) != "Relationship":
                    continue
                if (el.attrib.get("TargetMode") or "").lower() == "external":
                    continue
                if not _is_visual_reltype(el.attrib.get("Type") or ""):
                    continue
                resolved = resolve_opc_target(rels_path, el.attrib.get("Target") or "")
                if resolved in zip_names:
                    found.add(resolved)
    return sorted(found)


def is_raster_media(name: str) -> bool:
    return name.replace("\\", "/").lower().endswith(_RASTER_EXT)


def list_media(path: str | Path) -> list[str]:
    """Names of raster image parts inside the office zip, sorted."""
    return [name for name in list_unrendered_visuals(path) if is_raster_media(name)]


def read_media(path: str | Path, part: str) -> bytes:
    with zipfile.ZipFile(path) as z:
        return z.read(part)


@dataclass(frozen=True)
class ImageWord:
    """An OCR word from an embedded image; bbox in the image's pixel space."""

    part: str
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    confidence: float


def ocr_media(path: str | Path) -> list[ImageWord]:
    """OCR every embedded raster image. Returns words across all images, in
    (part, reading) order."""
    from redactor.ocr.engine import ocr_image

    out: list[ImageWord] = []
    parts = list_media(path)
    with zipfile.ZipFile(path) as z:
        for part in parts:
            data = z.read(part)
            with tempfile.NamedTemporaryFile(
                suffix=Path(part).suffix, delete=True
            ) as tmp:
                tmp.write(data)
                tmp.flush()
                try:
                    words = ocr_image(tmp.name)
                except Exception:
                    continue  # an unreadable image must not break detection
            for w in words:
                out.append(
                    ImageWord(part, w.text, w.x0, w.y0, w.x1, w.y1, w.confidence)
                )
    return out


def redact_media(
    src: str | Path,
    out: str | Path,
    boxes_by_part: dict[str, list[tuple[float, float, float, float]]],
) -> int:
    """Copy src→out, painting black rectangles into the named image parts.

    `boxes_by_part` maps a media part name to pixel-space (x0,y0,x1,y1) rects.
    Untouched parts are written back byte-identical. Returns the number of
    images modified."""
    from PIL import Image, ImageDraw

    src, out = Path(src), Path(out)
    modified = 0
    with tempfile.NamedTemporaryFile(suffix=out.suffix, dir=out.parent, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                rects = boxes_by_part.get(item.filename)
                if rects:
                    data = _paint_black(Image, ImageDraw, data, Path(item.filename).suffix, rects)
                    modified += 1
                zout.writestr(item, data)
        tmp.replace(out)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return modified


def _paint_black(Image, ImageDraw, data: bytes, suffix: str, rects) -> bytes:
    img = Image.open(io.BytesIO(data))
    fmt = img.format  # preserve the original encoding
    work = img.convert("RGB") if img.mode not in ("RGB", "L") else img
    draw = ImageDraw.Draw(work)
    for x0, y0, x1, y1 in rects:
        draw.rectangle([x0, y0, x1, y1], fill=(0, 0, 0) if work.mode == "RGB" else 0)
    buf = io.BytesIO()
    save_fmt = fmt or {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}.get(
        suffix.lower(), "PNG"
    )
    work.save(buf, format=save_fmt)
    return buf.getvalue()
