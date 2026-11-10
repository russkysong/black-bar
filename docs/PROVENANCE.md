# Project skeleton and provenance

Blackbar’s product engine is **original** (Apache-2.0, copyright russkysong). It calls open-source libraries as dependencies and adapts a small, attributed slice of Microsoft Presidio checksum logic. It is **not** a fork or accidental copy of another redactor.

Legal source of truth for third-party attribution: [`NOTICE`](../NOTICE) and [`LICENSE`](../LICENSE).

## Short answer

The only *adapted source* called out in-repo is identifier-checksum validators from **Microsoft Presidio** (MIT) in [`src/redactor/detection/checksums.py`](../src/redactor/detection/checksums.py). AGPL projects such as `doc_redaction` were used for **design comparison only** — [`NOTICE`](../NOTICE) states no AGPL code was copied.

```mermaid
flowchart TB
  subgraph product [Original product code]
    CLI[cli.py / service.py]
    Det[detection/]
    PDF[pdf/]
    Office[office/ docx/]
    API[api/ FastAPI]
    UI[frontend/ React]
  end
  subgraph deps [Open-source libraries used as deps]
    PyMuPDF[PyMuPDF]
    spaCy[spaCy]
    pdfminer[pdfminer.six]
    OfficeLibs[python-docx pptx openpyxl]
    OCR[tesseract / optional PaddleOCR]
    OptML[optional Presidio / GLiNER]
  end
  subgraph adapted [Small adapted snippet]
    Checksums[checksums.py from Presidio MIT]
  end
  UI --> API
  API --> CLI
  CLI --> Det
  CLI --> PDF
  CLI --> Office
  Det --> spaCy
  Det --> Checksums
  Det -.-> OptML
  PDF --> PyMuPDF
  PDF --> pdfminer
  PDF -.-> OCR
  Office --> OfficeLibs
```

## Project skeleton (top level)

| Area | Path | Role |
|------|------|------|
| **Engine (Python)** | [`src/redactor/`](../src/redactor/) | Core product: detect → review session → redact → verify |
| **Review UI** | [`frontend/src/`](../frontend/src/) | React + Vite localhost review app |
| **Public site** | [`site/`](../site/) | Marketing + walkthrough (Cloudflare Pages) |
| **Desktop (deferred)** | [`desktop/`](../desktop/) | Tauri packaging; not the current primary path |
| **Tests** | [`tests/`](../tests/) | pytest corpus / regression |
| **Docs** | [`docs/`](./), [`CONSTITUTION.md`](../CONSTITUTION.md), [`CONTEXT.md`](../CONTEXT.md) | Product law + task routing |
| **Planning history** | [`planning/`](../planning/) | Pre-adoption briefs/ADRs (ask-first) |
| **Agent workspace** | [`mydocs/`](../mydocs/) | Notes, research, autoresearch |

Routing tip from [`CONTEXT.md`](../CONTEXT.md): detection/OCR → `src/redactor/`; review UI → `frontend/src/`; CLI → `src/redactor/cli.py`.

## Engine internals (`src/redactor/`) — original orchestration

These packages are the Blackbar pipeline (not vendored from another app):

- **`detection/`** — hybrid detector: regex/patterns, contract structure, spaCy NER (EN/KO), precision filter, watchlist, merge/propagate in [`engine.py`](../src/redactor/detection/engine.py); opt-in wrappers for Presidio/GLiNER
- **`pdf/`** — index text + geometry, visual redaction, scanned-page path, verification hooks (PyMuPDF + pdfminer)
- **`office/` + `docx/`** — LibreOffice proof conversion, OOXML character-exact edits, dual export
- **`ocr/`** — local OCR integration (tesseract default; optional Paddle)
- **`api/`** — FastAPI localhost server for the review UI
- **`session/`** — session store, audit manifest
- **`pseudonyms.py`**, **`service.py`**, **`cli.py`** — export styles, vault, headless CLI

Default path: **deterministic detection + human review + extraction-safe export**. Optional “deep scan” can call Presidio/GLiNER as **libraries**, not as the product core.

## What is open source vs original

### 1. Original product code (self-made)

- Almost all of `src/redactor/**` and `frontend/src/**`
- Copyright: **2026 russkysong**, Apache-2.0 ([`NOTICE`](../NOTICE))

### 2. Adapted snippet (not a full-engine copy)

- [`src/redactor/detection/checksums.py`](../src/redactor/detection/checksums.py) — checksum / ID validity (SSN, cards, IBAN, Korean RRN/passport, etc.) **adapted from Microsoft Presidio**, MIT, with attribution in the file header and [`NOTICE`](../NOTICE)
- README also notes validators adapted from Microsoft Presidio

### 3. Runtime libraries (dependencies, not copied into the engine)

From [`pyproject.toml`](../pyproject.toml) and README:

| Library | Use |
|---------|-----|
| **PyMuPDF** | PDF text/geometry, redaction burn-in |
| **pdfminer.six** | Independent export verification |
| **spaCy** | NER layer (EN/KO pipelines) |
| **FastAPI / uvicorn / pydantic** | Localhost API |
| **python-docx / python-pptx / openpyxl / lxml** | Office XML edit |
| **faker** | Pseudonym generation |
| **markdown** | MD path |
| **tesseract** (system) | Default OCR (ADR-002) |
| **PaddleOCR** (optional extra) | Experimental OCR |
| **Presidio / GLiNER** (optional) | Thorough/deep scan only |

Frontend ([`frontend/package.json`](../frontend/package.json)): React, Vite, Zustand, pdf.js (`pdfjs-dist`), Fontsource fonts.

### 4. Explicitly *not* copied

[`NOTICE`](../NOTICE): *“No source code was copied from AGPL-licensed projects (e.g. doc_redaction); those informed design comparison only.”*

Research notes under `mydocs/github-research/` are **study artifacts**, not vendored engines.

## How to think about “is the engine ours?”

| Layer | Ours? |
|-------|--------|
| Index → detect → merge → review → redact → verify orchestration | **Yes — Blackbar** |
| Contract-structure / precision / watchlist / KO–EN hybrid logic | **Yes — Blackbar** |
| ID checksum algorithms | **Adapted from Presidio (attributed)** |
| PDF/OCR/NER ML stacks | **Open-source libs called as deps** |
| Whole-product fork of Presidio / another redactor | **No** |

Blackbar is a custom engine that **uses** standard open-source building blocks and **properly attributes** one adapted Presidio utility module.
