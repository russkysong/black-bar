# Limitations matrix

Honest limits of Black-Bar v0.2. Not exhaustive; see README for detail.

| Area | Behaviour | What you should do |
|------|-----------|-------------------|
| **PDF text layer** | Strong path: boxes + stream removal + dual extractors | Prefer digital PDFs |
| **PDF attachments, bookmarks, links, annotations** | Removed from exported PDFs in every style, including Office PDF proofs | Keep the original privately if you need these features; exported links are no longer clickable |
| **Scanned / image PDF** | Default OCR is tesseract. Optional PaddleOCR (`REDACTOR_OCR_BACKEND=paddle`) still needs an explicit language (`REDACTOR_OCR_LANG=kor` or `eng`); auto language uses Tesseract OSD. OCR can misread; re-OCR on export. Paddle line boxes over-redact when word boxes are absent; the 0.50 median-confidence gate is Tesseract-calibrated, not Paddle-calibrated. Adapter unit tests do not establish production OCR reliability. | Review low-confidence proposals; acknowledge residual risk if no OCR. Do not enable automatic Tesseract fallback. |
| **DOCX** | Exact XML edits; review on PDF proof (LibreOffice layout when available, otherwise a native text-layer proof) | Prefer redacted PDF proof for external AI |
| **LibreOffice** | Optional for `.docx`/`.pptx`/`.xlsx`/`.html`/`.md`. Required for `.doc`/`.hwp`/`.hwpx`. Default `REDACTOR_PROOF_BACKENDS`: dxpdf, libreoffice, chromium-html, weasyprint-html, pandoc-xelatex, native. GUI Pages only if `REDACTOR_PROOF_GUI=true` | Native proof is not Word-faithful. dxpdf is the in-process DOCX layout engine (`pip install -e '.[proof]'`). WeasyPrint needs Homebrew GLib. Repair LO for PPTX/XLSX layout |
| **PPTX** | Shapes, tables, **speaker notes**; proof shows slides only | Native re-read covers notes; use PDF proof externally |
| **XLSX** | Cells across sheets; partial numeric/formula replace → string | Check formulas after censor; prefer PDF for AI |
| **Embedded images in Office** | OCR + **pixel destroy** on export (always box style) | Confirm OCR hits on signature screenshots |
| **HTML / MD** | Carrier scrub + dual-ish safety path via proof | Same as Office for proof preference |
| **Manual boxes on Office** | No text offset — not applied to XML | Use search-and-redact for text |
| **Thorough (GLiNER/Presidio)** | Opt-in only; can add false positives | Use **Find more** sparingly; Standard is default |
| **CLI `redact`** | Accepts **all** proposals | Use UI for counsel-grade work |
| **Unsigned Mac app** | Deferred | Use localhost path |

## Extraction safety

Export refuses when independent extractors show accepted occurrences were not removed, or when prohibited PDF carriers remain. Detection can still miss sensitive content. The manifest and legend contain originals and must remain private; the separate verification receipt omits original text. Fresh independent detection and usability validation remains pending (see [VALIDATION.md](VALIDATION.md)).

**Staged verify policy:** `fitz` extractors (get_text, search_for, metadata/carriers) always run. `pdfminer` runs only when the fitz stage reported no leaks, as a confirmatory second extractor. A **safe** export still requires that confirmatory pdfminer pass — skipping pdfminer after a fitz failure does not weaken the gate (export is already refused); skipping pdfminer after a clean fitz result would weaken it and is not done.
