"""Office corpus: a labeled PPTX deck and XLSX workbook for the detection +
export gates. Entities are placed in every text-bearing location (slide body,
table, speaker notes; cells across sheets) so the recall gate exercises the
parts the prior-generation code missed (notes especially).

GT format (office): {"expected": [{"text", "category"}], "negatives": [...]}.
Deterministic — re-running reproduces identical fixtures.

Run:  .venv/bin/python scripts/devtools/corpus/gen_office.py
"""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "tests" / "corpus" / "office"

# Shared entity set (so cross-format vault behavior is exercisable).
ORG_A = "Greenfield Capital Partners LLC"
ORG_B = "Halcyon Logistics Inc."
PERSON_A = "Beatrice Mwangi"
PERSON_B = "Theodore Vance"
EMAIL = "b.mwangi@greenfieldcap.example"
PHONE = "(415) 555-0182"
AMOUNT = "$2,450,000.00"
DATE = "March 14, 2025"
MATTER = "Matter No. GFC-2025-0091"


def make_deck(path: Path) -> dict:
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    title = s.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(1))
    title.text_frame.text = f"Acquisition of {ORG_B} by {ORG_A}"
    body = s.shapes.add_textbox(Inches(0.5), Inches(1.6), Inches(9), Inches(2))
    tf = body.text_frame
    tf.text = f"Lead partner: {PERSON_A}"
    tf.add_paragraph().text = f"Consideration: {AMOUNT}, closing {DATE}."

    tbl = s.shapes.add_table(2, 2, Inches(0.5), Inches(4), Inches(6), Inches(1)).table
    tbl.cell(0, 0).text = "Contact"
    tbl.cell(0, 1).text = EMAIL
    tbl.cell(1, 0).text = "Direct line"
    tbl.cell(1, 1).text = PHONE

    notes = s.notes_slide.notes_text_frame
    notes.text = (
        f"Confidential: {PERSON_B} (counsel) flagged {MATTER}. "
        "Do not circulate outside deal team."
    )
    prs.save(str(path))
    return {
        "expected": [
            {"text": ORG_A, "category": "org"},
            {"text": ORG_B, "category": "org"},
            {"text": PERSON_A, "category": "person"},
            {"text": PERSON_B, "category": "person"},  # in NOTES
            {"text": EMAIL, "category": "email"},
            {"text": PHONE, "category": "phone"},
            {"text": AMOUNT, "category": "amount"},
            {"text": DATE, "category": "date"},
            {"text": MATTER, "category": "id"},          # in NOTES
        ],
        "negatives": ["deal team", "Direct line", "Confidential"],
    }


def make_workbook(path: Path) -> dict:
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    rows = [
        ("Acquirer", ORG_A),
        ("Target", ORG_B),
        ("Lead partner", PERSON_A),
        ("Email", EMAIL),
        ("Phone", PHONE),
        ("Consideration", AMOUNT),
        ("Close date", DATE),
    ]
    for i, (k, v) in enumerate(rows, start=1):
        ws.cell(row=i, column=1, value=k)
        ws.cell(row=i, column=2, value=v)
    notes = wb.create_sheet("Counsel")
    notes["A1"] = f"Reviewing attorney: {PERSON_B}"
    notes["A2"] = MATTER
    wb.save(str(path))
    return {
        "expected": [
            {"text": ORG_A, "category": "org"},
            {"text": ORG_B, "category": "org"},
            {"text": PERSON_A, "category": "person"},
            {"text": PERSON_B, "category": "person"},  # second sheet
            {"text": EMAIL, "category": "email"},
            {"text": PHONE, "category": "phone"},
            {"text": AMOUNT, "category": "amount"},
            {"text": DATE, "category": "date"},
            {"text": MATTER, "category": "id"},
        ],
        "negatives": ["Lead partner", "Close date", "Acquirer"],
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, maker in [("deal_deck.pptx", make_deck), ("deal_summary.xlsx", make_workbook)]:
        path = OUT / name
        gt = maker(path)
        (OUT / f"{path.stem}.gt.json").write_text(json.dumps(gt, indent=2) + "\n")
        print(f"{name}: {len(gt['expected'])} expected entities")


if __name__ == "__main__":
    main()
