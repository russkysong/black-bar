# Product status

**Today (v0.2 alpha):** local browser app + headless CLI on Codeberg. Public site = walkthrough only.

| Claim | Reality |
|-------|---------|
| Local-first redaction | Yes — localhost API, sessions on disk |
| Detection | **Standard** (regex + structure + spaCy NER, default) + opt-in **Thorough** (GLiNER; Presidio only if enabled). See [DETECTION.md](DETECTION.md) |
| Local LLM / Ollama detection | **Removed** — ignore older planning docs that describe Ollama layers |
| Export gate | Dual extractors (PDF); Office adds native re-read + image re-OCR |
| macOS signed app | Deferred (unsigned builds are a bad first impression) |
| Regression corpus gate | Historical Standard score: 1.000 recall / 0.929 precision on 15 fixtures (2026-07-11). The detector was tuned against these failures; this is not an untouched generalization result. See [DETECTION.md](DETECTION.md) |
| Independent generalization / first-user validation | Not established by the regression scores. See [validation protocol](VALIDATION.md) |

Older planning audits (2026-06-02 FINAL, etc.) describe a pre-corpus stub. Prefer this file and the pytest suite for current truth.

See also [`PROVENANCE.md`](PROVENANCE.md) — skeleton and what is original vs open-source deps.
See also [`planning/README.md`](../planning/README.md) — planning folder is an archive; banners on `03`, `05_LLM`, `13`, and FINAL audit point here.
