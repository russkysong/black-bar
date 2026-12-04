# Run Black-Bar locally

**Supported app path:** localhost browser app (`redactor serve`).  
Setup currently requires developer tools (clone, venv, spaCy model, frontend build).

Documents never leave this machine. The public site has a browser walkthrough; use this path for real confidential work.

## Prerequisites

| Tool | Required? | Notes |
|------|-----------|--------|
| Python 3.10+ | Yes | |
| Node 20.19+ (20.x), or 22.12+ | Yes | Frontend build; matches the installed Vite engine requirement |
| spaCy model `en_core_web_md` | Yes | Detection |
| LibreOffice | Only for `.doc`/`.hwp`/`.hwpx` and Word-faithful PPTX/XLSX proofs | `.docx` uses dxpdf when installed (`pip install -e '.[proof]'`); HTML print and native text PDFs still work without LibreOffice |
| tesseract | Optional | Scanned pages / embedded images. Required for automatic OCR language selection even if Paddle is the recognizer |
| PaddleOCR | Optional | `pip install -e '.[ocr-paddle]'` then `REDACTOR_OCR_BACKEND=paddle` with an explicit `REDACTOR_OCR_LANG` (`eng` or `kor`). Default remains Tesseract. There is no automatic quality-triggered fallback. |
| Presidio / GLiNER | Optional | Thorough level only (not the default) |

## Setup (once)

macOS and Linux:

```bash
git clone https://codeberg.org/russkysong/black-bar.git
cd black-bar   # or blackbar — match your clone directory name
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m spacy download en_core_web_md
cd frontend && npm install && npm run build && cd ..
.venv/bin/redactor doctor
```

Windows (PowerShell). The console script is `redactor.exe` under `Scripts`:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m spacy download en_core_web_md
cd frontend; npm install; npm run build; cd ..
.\.venv\Scripts\redactor.exe doctor
```

Optional:

```bash
.venv/bin/python -m spacy download xx_ent_wiki_sm
.venv/bin/pip install presidio-analyzer gliner
.venv/bin/pip install -e '.[ocr-paddle]'   # optional PaddleOCR backend (CPU ONNX)
# Then: REDACTOR_OCR_BACKEND=paddle REDACTOR_OCR_LANG=eng
```

Black-Bar keeps model libraries offline. The first time you use GLiNER or
PaddleOCR, start once with `REDACTOR_ALLOW_MODEL_DOWNLOADS=1` so their models
can download, then start normally again.

On Windows, run those three `pip` / `spacy` lines with `.\.venv\Scripts\python.exe -m` instead of `.venv/bin/`.

Tesseract and LibreOffice, when you need OCR or legacy Office import:

- Linux: `sudo apt-get install tesseract-ocr libreoffice`
- macOS: `brew install tesseract`, and LibreOffice in `/Applications`
- Windows: `winget install UB-Mannheim.TesseractOCR` and `winget install TheDocumentFoundation.LibreOffice` (or the LibreOffice installer). If `soffice` is not on `PATH`, Black-Bar uses `C:\Program Files\LibreOffice\program\soffice.exe`.

## Run

macOS and Linux: `.venv/bin/redactor serve`

Windows: `.\.venv\Scripts\redactor.exe serve`

Open `http://127.0.0.1:23175`. If that port is taken, the terminal prints the address that was opened.

Upload → detect (starts automatically) → review → export. Prefer the **redacted PDF proof** for cloud AI. Never share the **manifest or legend**: both contain originals. The separate **verification receipt** contains no original text.

## First practice review

Before opening a confidential matter, choose `tests/corpus/pdf/nda_two_party.pdf`
from the cloned repository. It is a synthetic fixture and needs neither
LibreOffice nor OCR. Wait for Standard detection, review the findings, and use
search-and-redact for a term you want removed. Preview, export, and open the
downloaded PDF to check the result. Change a decision and confirm that a fresh
export is required. Keep the manifest and legend private, even during practice.

This is practice on known development data.

## Dependency status in the UI

The upload screen and top bar show local environment status:

- **Local · ready** — OCR available (LibreOffice optional except `.doc`/`.hwp`/`.hwpx`)
- **OCR missing** — scanned pages need manual boxes or acknowledgement
- **Extra detectors optional** — GLiNER/Presidio not installed (Thorough still runs Standard layers)

## Counsel-oriented docs

- [Detection levels](DETECTION.md) — Standard vs Thorough  
- [Counsel workflow](COUNSEL_WORKFLOW.md) — review → export → what to share  
- [Threat model](THREAT_MODEL.md) — localhost, sessions, vault, legend  
- [Limitations](LIMITATIONS.md) — format and OCR honesty  
- [Status](STATUS.md) — what the product is today  

## Headless CLI (unattended)

```bash
.venv/bin/redactor redact contract.pdf
```

Accepts **all** detections without review. Prefer the browser UI for confidential counsel work.
