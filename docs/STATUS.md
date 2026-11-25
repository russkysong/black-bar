# Product status

**Today (v0.2 alpha):** local browser app + headless CLI on Codeberg. Public site = marketing + fixed-sample walkthrough only (no document uploads).

| Claim | Reality |
|-------|---------|
| Local-first redaction | Yes — localhost API, sessions on disk |
| Online try | Fixed-sample walkthrough on Pages (services agreement, KO–EN NDA excerpt, scanned-page mock). Install for real docs. |
| Detection | **Standard** (regex + structure + spaCy NER, default) + opt-in **Thorough** (GLiNER; Presidio only if enabled). See [DETECTION.md](DETECTION.md) |
| Local LLM / Ollama detection | **Removed** — ignore older planning docs that describe Ollama layers |
| Hosted / online models | **Blocked** — constitution forbids cloud OCR and remote inference; Thorough GLiNER stays Mac-local until qualified and an explicit override exists |
| Export gate | Dual extractors (PDF); Office adds native re-read + image re-OCR |
| macOS signed app | Deferred (unsigned builds are a bad first impression) |
| Regression corpus gate | Historical Standard score: 1.000 recall / 0.929 precision on 15 fixtures (2026-07-11). The detector was tuned against these failures; treat the score as a regression floor, not a marketing claim. See [DETECTION.md](DETECTION.md) |

Older planning audits (2026-06-02 FINAL, etc.) describe a pre-corpus stub. Prefer this file and the pytest suite for current truth.

See also [`PROVENANCE.md`](PROVENANCE.md) — skeleton and what is original vs open-source deps. Pre-adoption planning notes stay local on this machine when present; they are not published.
