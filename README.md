# Black-Bar

Black-Bar helps lawyers redact sensitive documents before sharing them with
cloud AI tools for translation, summarization, or analysis. Document processing,
detection, OCR, and export verification run on your machine.

[Website](https://blackbar.pages.dev/) ·
[Try online (fixed sample)](https://blackbar.pages.dev/walkthrough/) ·
[Local setup](docs/LOCALHOST.md)

The public site lets visitors try redaction styles on fixed sample text in the
browser (nothing is uploaded). Install and run locally to redact your own
documents.

**v0.2 alpha.** Run the review app in your browser at `127.0.0.1`, or use the
headless CLI for unattended jobs. The signed macOS app is deferred.

## What you can redact

| Input | Output |
| --- | --- |
| Digital or scanned PDF | Redacted PDF with accepted text removed from the file and pixels destroyed in accepted image regions |
| PNG, JPEG, TIFF, BMP, GIF, WebP | Single-page PDF with pixels destroyed in accepted image regions |
| Word (`.docx`), PowerPoint (`.pptx`), Excel (`.xlsx`), HTML, Markdown | Editable censored file plus a verified redacted PDF proof |
| Legacy Word (`.doc`) and Hangul (`.hwp`, `.hwpx`) | LibreOffice converts the source to DOCX for review and export as censored DOCX plus PDF proof |

For external sharing or cloud AI, use the **redacted PDF**. Proof layout depends
on the renderer and document. For example, PowerPoint notes are checked in the
censored file, and editing part of an Excel formula cell can turn it into text.
[Format and OCR limitations](docs/LIMITATIONS.md)

## How it works

1. **Detect.** Uploading starts a Standard scan using pattern and checksum
   rules, contract structure, and local spaCy name and organization detection.
   The detection focus is English, Korean, and mixed English–Korean documents.
   The watchlist flags recurring terms. **Find more** runs Thorough detection,
   which can add local GLiNER or Presidio when installed and explicitly enabled.
2. **Review.** Accept or reject proposals, search for matter-specific terms
   and redact their occurrences, draw or resize boxes, and preview the result
   next to the original.
3. **Choose a style.** Use **Black out** for visual removal in PDFs and
   `[REDACTED]` in editable text, **Label** for labels such as
   “Person 1,” or **Replace** for realistic stand-ins. The local
   pseudonym vault keeps replacements consistent across documents. Accepted
   regions in embedded Office images are box-redacted in every style.
4. **Export.** PyMuPDF and pdfminer.six check for accepted text in the PDF.
   Export strips PDF metadata, attachments, bookmarks, links, and annotations.
   Black-Bar also re-reads censored Office and web files and re-runs OCR on
   applicable image content. Export refuses results that fail verification.
   These checks cover the redactions you accepted.

**Keep `manifest.json` and `legend.json` private.** They contain original
sensitive values. The shareable `receipt.json` records the PDF hash and a
summary of the checks and review counts. It omits source text and filename.

[Detection levels](docs/DETECTION.md) · [Counsel workflow](docs/COUNSEL_WORKFLOW.md)
· [Local data and threat model](docs/THREAT_MODEL.md)

## Run locally

You need Git, Python 3.10+, and Node.js 20.19+ (20.x) or 22.12+.

```bash
git clone https://codeberg.org/russkysong/black-bar.git
cd black-bar
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m spacy download en_core_web_md
.venv/bin/python -m spacy download ko_core_news_sm
(cd frontend && npm ci && npm run build)
.venv/bin/redactor doctor
.venv/bin/redactor serve
```

Those commands are for macOS and Linux. On Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m spacy download en_core_web_md
.\.venv\Scripts\python.exe -m spacy download ko_core_news_sm
cd frontend; npm ci; npm run build; cd ..
.\.venv\Scripts\redactor.exe doctor
.\.venv\Scripts\redactor.exe serve
```

Open `http://127.0.0.1:23175` on either system. If that port is taken, the terminal prints the address that was opened. The Korean spaCy model enables Korean name and
organization detection. For a first run, try the synthetic
[example NDA](tests/corpus/pdf/nda_two_party.pdf).

Optional OCR and Office conversion:

- Linux: `sudo apt-get install tesseract-ocr libreoffice` (`soffice` on `PATH`).
- macOS: `brew install tesseract`, and LibreOffice in `/Applications`.
- Windows: install Tesseract and LibreOffice (`winget install UB-Mannheim.TesseractOCR` and `winget install TheDocumentFoundation.LibreOffice`, or the LibreOffice installer). If `soffice` is not on `PATH`, Black-Bar uses `C:\Program Files\LibreOffice\program\soffice.exe`.

- **Scans and images.** Tesseract is the default local OCR engine. Install
  the relevant language data, such as `kor` for Korean. PaddleOCR is an
  explicit opt-in through `.[ocr-paddle]`, `REDACTOR_OCR_BACKEND=paddle`, and
  an explicit `REDACTOR_OCR_LANG` such as `eng` or `kor`. The app flags pages
  it could not OCR and requires acknowledgement before exporting them.
- **Office and web proofs.** LibreOffice is required for legacy Word and
  Hangul imports. Modern Office and web formats have a built-in text-based
  PDF proof fallback. Install `.[proof]` for the optional dxpdf DOCX renderer,
  or use LibreOffice for higher-fidelity PowerPoint and Excel proofs.

[Full setup and optional dependencies](docs/LOCALHOST.md)

### Headless CLI

The CLI accepts all detection proposals automatically. For interactive review,
use `redactor serve`.

```bash
.venv/bin/redactor redact contract.pdf
.venv/bin/redactor redact contract.pdf --thorough
.venv/bin/redactor redact contract.pdf --alias-labels
.venv/bin/redactor redact contract.pdf --replace
```

## Development

```bash
.venv/bin/python -m pytest
(cd frontend && npm test)
```

The Python engine and CLI live in `src/redactor/`, and the React review UI
lives in `frontend/`. The regression corpus tracks detection and export behavior.

[Product status](docs/STATUS.md)

## License

[MIT](LICENSE). The bundled Space Grotesk font is under the SIL Open Font License
([`site/assets/OFL.txt`](site/assets/OFL.txt)). The checksum and identifier validation code
draws on Microsoft Presidio (MIT). See [NOTICE](NOTICE) for attributions.
