"""v1 sign-off: a single automated gate across ALL supported formats.

Two cross-cutting criteria from planning/10_SUCCESS_CRITERIA.md:
  §3 detection quality — recall >= 0.85 (deterministic), precision >= 0.70 over
     the whole labeled corpus (PDF text, scanned PDF, DOCX, PPTX, XLSX, HTML, MD);
  §2/§3 extraction safety — for a representative document of every format
     family, accepting the ground-truth sensitive values and exporting yields an
     artifact from which NONE of those values is recoverable.

The per-format export tests (test_docx_export, test_office_export, test_web,
test_image, test_api) cover breadth; this file is the consolidated gate that
fails the build if any format regresses below the v1 bar.
"""

import json
from pathlib import Path

import fitz
import pytest

import redactor.service as service
from redactor.detection.engine import build_engine
from redactor.evaluation import evaluate_corpus, read_canonical_text
from redactor.models import ProposalStatus
from redactor.office.convert import proof_available_for
from redactor.session.store import SessionStore

CORPUS = Path(__file__).resolve().parents[3] / "tests" / "corpus"


def _gt_values(gt_file: Path) -> list[str]:
    gt = json.loads(gt_file.read_text())
    spans = gt.get("spans") or gt.get("expected") or gt.get("sensitive_spans") or []
    return [s["text"] for s in spans]


# --- §3 detection-quality gate over the whole multi-format corpus -----------


def test_unified_recall_precision_gate():
    engine = build_engine("deterministic")
    result = evaluate_corpus(CORPUS, engine, recursive=True)
    assert len(result.docs) >= 18, "corpus shrank unexpectedly"
    assert result.recall >= 0.85, f"recall {result.recall:.3f} below v1 gate 0.85"
    assert result.precision >= 0.70, f"precision {result.precision:.3f} below v1 gate 0.70"


def test_corpus_covers_every_format_family():
    # every v1 format family must carry at least one labeled document
    present = {p.suffix.lower() for p in CORPUS.rglob("*") if p.is_file()}
    for ext in (".pdf", ".docx", ".pptx", ".xlsx", ".html", ".md"):
        assert ext in present, f"no labeled {ext} document in the sign-off corpus"


# --- §2/§3 extraction-safety gate, one representative doc per family ---------

_REPRESENTATIVE = {
    "pdf": "pdf/nda_two_party",
    "docx": "docx/nda_contract",
    "pptx": "office/deal_deck",
    "xlsx": "office/deal_summary",
    "html": "web/nda",
    "md": "web/memo",
    "md_ko": "held_out/ko_hybrid_services",
}


def _export_with_gt_accepted(tmp_path, doc_path: Path, gt_values: list[str]):
    """Upload, force-accept every GT value present in canonical text via
    search-and-redact, and export in box mode. Returns (out_pdf, result,
    accepted_values)."""
    store = SessionStore(tmp_path / "sessions")
    doc_id = store.create_document(doc_path.name, doc_path.read_bytes())
    canonical = read_canonical_text(doc_path)
    accepted = [v for v in gt_values if v in canonical]
    for value in accepted:
        service.redact_text_everywhere(store, doc_id, value)
    # mark everything accepted (search-redact already does, but be explicit)
    with store.lock(doc_id):
        s = store.load(doc_id)
        s.proposals = [
            p.model_copy(update={"status": ProposalStatus.ACCEPTED}) for p in s.proposals
        ]
        store.save(doc_id, s)
    out, _, result = service.export_document(
        store, doc_id, mode="box", acknowledge_scanned=True
    )
    return out, result, accepted


@pytest.mark.parametrize("family,rel", list(_REPRESENTATIVE.items()))
def test_extraction_safe_per_format(tmp_path, family, rel):
    gt_file = CORPUS / f"{rel}.gt.json"
    doc_path = next(p for p in CORPUS.glob(f"{rel}.*") if p.suffix != ".json")
    if family != "pdf" and not proof_available_for(doc_path.suffix.lower()):
        pytest.skip(f"no PDF proof backend for {doc_path.suffix}")
    gt_values = _gt_values(gt_file)

    out, result, accepted = _export_with_gt_accepted(tmp_path, doc_path, gt_values)
    assert accepted, f"no GT values found in {rel} canonical text"
    assert result.safe and not result.leaks, f"{family}: {result.leaks}"

    # independent re-extraction of the exported artifact: nothing recoverable
    extracted = " ".join(page.get_text() for page in fitz.open(out))
    norm = " ".join(extracted.split()).casefold()
    leaked = [v for v in accepted if " ".join(v.split()).casefold() in norm]
    assert not leaked, f"{family}: recoverable after redaction: {leaked}"
