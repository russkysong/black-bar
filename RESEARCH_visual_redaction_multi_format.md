# Research: Visual Redaction as Primary Method + Multi-Format Support

**Date**: 2026-06-02  
**Status**: Historical / Superseded  
**Project**: ai-redactor

> **SUPERSEDED** — This document captures early research and the initial "visual redaction as non-negotiable primary method" direction. The project later adopted a hybrid model per user direction: proper visual redaction (black boxes + stream removal) for PDFs and images; censored replacement (intelligent markers) for DOCX, PPTX, Excel, HTML, and Markdown, always paired with a high-quality redacted PDF proof for Tier A (mandatory) and Tier B (strong default). See `04_SCOPE_AND_PRIORITIES.md` §4 and §5 for the authoritative current approach. This file is retained for feasibility history and context only.

## Core Principle (Confirmed by User) (Historical)

**Visual Redaction is the primary and non-negotiable method.**

This means:
- The goal is not text replacement with placeholders (e.g. `[NAME REDACTED]`).
- The goal is to produce documents where sensitive content is **visually removed** (blacked out / covered / excised) while preserving as much of the original layout, structure, and appearance as possible.
- This applies especially to PDFs, where true visual redaction (removing content from the PDF content stream and drawing black rectangles) is achievable with high fidelity.

This decision was explicitly stated after reviewing existing projects (RedactAI, doc_redaction, etc.).

## Multi-Format Reality Check

The user also confirmed the desire for **true multi-format support**, including at minimum:
- PDF
- Word (.docx)
- HTML
- Excel (.xlsx / .xls)
- (Likely others: Markdown, plain text, possibly PPTX)

### Tension Between Goals

There is a fundamental tension:

| Format     | Ease of High-Quality Visual Redaction | Notes |
|------------|---------------------------------------|-------|
| PDF        | High (with PyMuPDF)                   | Best case. Can remove text from content stream + apply annotations. |
| Images     | High                                  | Pixel-level redaction is straightforward. |
| DOCX       | Low–Medium                            | python-docx allows text changes but struggles with complex layout preservation. True "visual" redaction usually requires conversion. |
| Excel      | Very Low                              | Extremely difficult due to formulas, charts, conditional formatting, multiple sheets. |
| HTML       | Medium                                | Can manipulate DOM or do text replacement, but "visual" output depends on rendering. |

**Conclusion**: It is not practical to deliver *excellent* native visual redaction across all formats with similar quality.

## Recommended Strategy: Visual Redaction First

Given the user's emphasis on **visual redaction** as the core method, the following strategy is proposed:

### Primary Approach: "Visual Core + Pragmatic Extensions"

1. **PDF and Image-based documents** → First-class visual redaction
   - Use PyMuPDF (fitz) as the foundation for detection mapping and redaction application.
   - This becomes the gold standard for quality.

2. **Office formats (DOCX, Excel, PPTX)** → Conversion-centric visual redaction
   - High-fidelity conversion to PDF (using tools like LibreOffice, docx2pdf, or pdf-lib equivalents).
   - Perform excellent visual redaction on the PDF version.
   - Options for output:
     - Deliver redacted PDF (simplest, highest visual quality)
     - Attempt conversion back to original format (with acknowledged quality loss)
   - Alternative: Layered approach (text-level redaction + optional visual PDF proof)

3. **HTML** → Hybrid
   - Option A: Convert to PDF → visual redaction
   - Option B: Structured text/DOM redaction with screenshot/PDF proof of redacted version

4. **Pure text formats** (txt, md, csv) → Structured redaction with visual proof (rendered PDF)

### Why This Approach?

- Honors the user's explicit requirement for **visual redaction** as the method.
- Maximizes quality where it matters most (PDFs are extremely common for sensitive/legal documents).
- Provides a realistic path for multi-format support without promising impossible fidelity on Office formats.
- Aligns with what the best existing tool (doc_redaction) ultimately does in practice for high-quality results.

## Alternative Approaches Considered

| Approach                        | Visual Quality | Multi-format Fidelity | Development Complexity | Fit with User Requirement |
|---------------------------------|----------------|-----------------------|------------------------|---------------------------|
| Pure Native per Format          | Inconsistent   | High                  | Very High              | Poor (violates visual priority) |
| Conversion to PDF (strong)      | Excellent      | Medium (output format) | Medium                 | Strong |
| Hybrid (this proposal)          | Excellent on PDF/images, Good elsewhere | Good | Medium-High | Best balance |

## Open Questions (Need User Input)

1. **Output Format Policy**
   - For DOCX/Excel files: Is delivering a high-quality **redacted PDF** acceptable as the primary output?
   - Or must we always try to return the redacted file in the original format?

2. **Conversion Tools**
   - What level of conversion quality is acceptable? (LibreOffice headless, cloud services, etc.)
   - Are we willing to depend on LibreOffice for DOCX → PDF conversion?

3. **Review Experience**
   - Should the review UI always show the **visually redacted version** (PDF/image), even for Office files?

4. **v1 Scope**
   - Which formats must have strong visual redaction support in the first version?

5. **Legal Use Case Weight**
   - Given the user's background in legal studies, how often do real legal documents arrive as DOCX/Excel vs PDF?

## Next Steps

- Capture this decision in the formal project documentation once Hyper-Waterfall adoption is complete.
- Use this as input for the Task Plan / Implementation Plan.
- Research specific conversion libraries and their quality limitations (LibreOffice, pdf2docx, etc.).

---

**Document Owner**: User (via conversation)  
**Recorded by**: Grok  
**Purpose**: To serve as clear context for future AI agents working on this project under Hyper-Waterfall methodology.

---

**Evolution Note (2026-06-02)**: Early research favored strong PDF-conversion for visual quality on Office formats. Later user decisions evolved the approach to:
- Hybrid: proper visual redaction (PyMuPDF-style) for PDFs + pragmatic censored replacement (text markers, structure-preserving) for DOCX/PPTX/Excel/HTML.
- **Dual output mandatory for Tier A**: censored original-format file + high-quality redacted PDF proof.
- Explicit "tier A" for PowerPoint and full/complex Excel (no artificial limits), with honest limitations documented in `04_SCOPE_AND_PRIORITIES.md`.
- User choice on replacement style (Fast vs Detailed) and model (Balanced 14B vs High Accuracy 32B).

This RESEARCH remains valuable as the initial technical feasibility exploration but is superseded by decisions recorded in `04` and `02`. The PDF-proof + censored original combination is the pragmatic resolution for "visual redaction desire + original format return" on non-PDF Tier A files.