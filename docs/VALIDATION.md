# Independent validation

Status: **not yet performed as part of the Astra fixes**. Existing corpus
scores are regression measurements. A passing export gate checks accepted
redactions, not whether every sensitive item was found.

## Fresh document evaluation

1. Have a reviewer select authorized documents not used in detector development.
   Keep private documents outside the repository. Include the formats, languages,
   scan quality, and document lengths the intended users actually handle.
2. Before running detection, freeze document hashes, occurrence-level labels,
   negative examples, scoring rules, and acceptance thresholds. Record the
   code revision, installed models, settings, and tool versions. Keep labels
   with the independent reviewer until the first run is complete.
3. Run once against the frozen implementation. Report every included document,
   conversion/OCR failure and skipped file; report recall and precision by
   category, language and format, as well as the aggregate. Separate detection
   misses from export-removal failures.
4. Preserve that first result. If its failures inform changes, move the examples
   into regression coverage and use another untouched set for the next
   generalization claim. Never relabel or exclude failures to improve a score.

## First independent lawyer session

Use an authorized test document with a private reference list of sensitive
content. Begin on a machine without Blackbar installed, using only
[the local setup guide](LOCALHOST.md). The participant should install, open a
document, review detections, add a missed item, preview, export, and select
the files they would share. Do not send files to an external service.

The observer records:

| Measure | Record |
|---------|--------|
| Setup effort | Time until the first document opens; errors and assistance |
| Review effort | Time from opening to final export; corrections and assistance |
| Missed content | Reference items still visible/recoverable in the selected PDF |
| Excess redaction | Useful content unnecessarily removed |
| Export mistakes | Wrong/stale artifact selected; manifest or legend selected for sharing |
| Independent completion | Completed without coaching, yes/no; exact blockers |

Keep the original observations, including failed attempts. Have an independent
reviewer inspect the chosen export against the reference list. A completed
session supports a usability finding for that participant and document; it
does not establish universal detection accuracy. Prioritize observed blockers
before expanding detection features.
