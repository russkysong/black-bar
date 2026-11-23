"""Build redacted artifacts for the v1 extraction-safety sign-off.

For each representative labeled document (one per format family), upload it,
force-accept every ground-truth sensitive value present in its canonical text,
export in box mode, and copy the outputs to an output directory together with a
manifest. The manifest lets an independent adversarial audit probe the redacted
artifacts for recoverable sensitive tokens without re-running the pipeline.

Usage:
    .venv/bin/python scripts/devtools/eval/signoff_artifacts.py <out_dir>
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import redactor.service as service
from redactor.evaluation import read_canonical_text
from redactor.models import ProposalStatus
from redactor.session.store import SessionStore

CORPUS = Path(__file__).resolve().parents[3] / "tests" / "corpus"

REPRESENTATIVE = {
    "pdf": "pdf/nda_two_party",
    "docx": "docx/nda_contract",
    "pptx": "office/deal_deck",
    "xlsx": "office/deal_summary",
    "html": "web/nda",
    "md": "web/memo",
}


def _gt_values(gt_file: Path) -> list[str]:
    gt = json.loads(gt_file.read_text())
    spans = gt.get("spans") or gt.get("expected") or gt.get("sensitive_spans") or []
    return [s["text"] for s in spans]


def build(out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sessions = out_dir / "_sessions"
    manifest: list[dict] = []
    for family, rel in REPRESENTATIVE.items():
        gt_file = CORPUS / f"{rel}.gt.json"
        doc_path = next(p for p in CORPUS.glob(f"{rel}.*") if p.suffix != ".json")
        gt_values = _gt_values(gt_file)

        store = SessionStore(sessions)
        doc_id = store.create_document(doc_path.name, doc_path.read_bytes())
        canonical = read_canonical_text(doc_path)
        accepted = [v for v in gt_values if v in canonical]
        for value in accepted:
            service.redact_text_everywhere(store, doc_id, value)
        with store.lock(doc_id):
            s = store.load(doc_id)
            s.proposals = [
                p.model_copy(update={"status": ProposalStatus.ACCEPTED})
                for p in s.proposals
            ]
            store.save(doc_id, s)
        out_pdf, _, result = service.export_document(
            store, doc_id, mode="box", acknowledge_scanned=True
        )

        fam_dir = out_dir / family
        fam_dir.mkdir(exist_ok=True)
        redacted = fam_dir / "redacted.pdf"
        shutil.copyfile(out_pdf, redacted)
        original = fam_dir / ("original" + doc_path.suffix)
        shutil.copyfile(doc_path, original)
        entry = {
            "family": family,
            "original": str(original),
            "redacted_pdf": str(redacted),
            "gt_accepted": accepted,
            "gate_safe": result.safe,
            "gate_leaks": result.leaks,
        }
        kind = store.load(doc_id).meta.kind
        if kind in ("docx", "pptx", "xlsx", "html", "md"):
            censored_src = store.censored_office(doc_id, kind)
            if censored_src.is_file():
                censored = fam_dir / f"censored.{kind}"
                shutil.copyfile(censored_src, censored)
                entry["censored"] = str(censored)
        manifest.append(entry)
        print(f"{family:5s} safe={result.safe} accepted={len(accepted)} -> {fam_dir}")

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    shutil.rmtree(sessions, ignore_errors=True)
    return manifest


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("signoff_artifacts")
    build(out)
    print(f"\nmanifest: {out / 'manifest.json'}")
