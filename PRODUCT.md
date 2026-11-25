# Black-Bar — product

## Product

Local-first document redactor. A lawyer drops a confidential file, local detection
proposes sensitive spans, the lawyer reviews each proposal, and export produces a
redacted file whose accepted content is verifiably destroyed (text and pixels, not a
cosmetic overlay). Nothing leaves the machine except the files the user exports.

## Users and job

- Primary user: practicing lawyers who must strip names, parties, IDs, amounts and
  other sensitive content from contracts before sending them to cloud AI for
  translation, summarization or analysis. (From CONSTITUTION.md.)
- Language focus: Korean, English, and Korean–English hybrid documents. (AGENTS.md.)
- Scene (inferred): at a desk on a laptop or external monitor, office daylight,
  mid-matter, under time pressure; a review session lasts minutes, repeated many
  times a week.

## Core workflow

Upload → Detect (starts automatically) → Review (accept / reject each proposal,
search-and-redact, manual boxes, watchlist) → Export (verification, redacted PDF
proof, censored Office file, receipt; private manifest/legend).

## Constraints

- Local only: no cloud OCR, remote inference, or document upload.
- Human review is first-class: detections are proposals until accepted.
- Redaction must destroy content; never a decryptable or cosmetic blackout.
- Manifest and legend contain originals and stay private; the receipt is shareable.
- Disclaimer-type wording is banned in every surface (see AGENTS.md attorney rule).
- Keyboard review loop (j/k, a, r, Delete) must keep working.

## Surfaces

- Review app (`frontend/`): Operate mode. Upload screen + three-pane workspace.
- Marketing site (`site/`): Persuade mode, deployed to Cloudflare Pages. Separate.

## Brand commitments

- Name: Black-Bar. Favicon / mark: `frontend/public/favicon.svg`.
- 2026-11-25: owner chose a **new visual world** for the review app (replacing the
  incumbent paper/amber/Space Grotesk look). The marketing site is not in scope.

## Platform

web
