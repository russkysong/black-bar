#!/usr/bin/env python3
"""Score Blackbar Standard detection on KDPII (Korean Dialogue PII) V3.

Dataset: Zenodo record 16759166 ``PII_dataset_V3.json`` (see README).
Caches under mydocs/external-eval/cache/kdpii/; does not commit raw data.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

# KDPII PNE label → Blackbar Category.value (None = skip).
_LABEL_MAP: dict[str, str | None] = {
    "PS_NAME": "person",
    "TMI_EMAIL": "email",
    "QT_PHONE": "phone",
    "QT_MOBILE": "phone",
    "LC_ADDRESS": "address",
    "QT_RESIDENT_NUMBER": "gov_id",
    "QT_ALIEN_NUMBER": "gov_id",
    "QT_PASSPORT_NUMBER": "gov_id",
    "QT_DRIVER_NUMBER": "gov_id",
    "QT_ACCOUNT_NUMBER": "bank",
    "QT_CARD_NUMBER": "credit_card",
    "QT_IP": "ip",
    "TMI_SITE": "url",
    "DT_BIRTH": "date",
    "OG_WORKPLACE": "org",
    "OGG_EDUCATION": "org",
    "OGG_CLUB": "org",
    "OGG_RELIGION": "org",
    # Skipped: nicknames, soft demographics, plates, usernames, etc.
    "PS_NICKNAME": None,
    "PS_ID": None,
    "LC_PLACE": None,
    "LCP_COUNTRY": None,
    "CV_POSITION": None,
    "CV_SEX": None,
    "CV_MILITARY_CAMP": None,
    "OG_DEPARTMENT": None,
    "FD_MAJOR": None,
    "QT_LENGTH": None,
    "QT_AGE": None,
    "QT_WEIGHT": None,
    "QT_GRADE": None,
    "TM_BLOOD_TYPE": None,
    "QT_PLATE_NUMBER": None,
}

_PERSON_MIN_LEN = 3
_DEFAULT_JSON = "mydocs/external-eval/cache/kdpii/PII_dataset_V3.json"
_ZENODO_URL = (
    "https://zenodo.org/records/16759166/files/PII_dataset_V3.json?download=1"
)


@dataclass
class SpanHit:
    start: int
    end: int
    text: str
    category: str
    domain: str
    doc_id: str
    source_type: str


@dataclass
class ScoreBoard:
    docs: int = 0
    gt_total: int = 0
    caught: int = 0
    false_positives: int = 0
    skipped_entities: int = 0
    per_category: dict[str, list[int]] = field(
        default_factory=lambda: defaultdict(lambda: [0, 0, 0])
    )
    missed_examples: list[dict] = field(default_factory=list)
    fp_examples: list[dict] = field(default_factory=list)
    miss_by_type: Counter = field(default_factory=Counter)
    fp_by_category: Counter = field(default_factory=Counter)

    @property
    def recall(self) -> float:
        return self.caught / self.gt_total if self.gt_total else 0.0

    @property
    def precision(self) -> float:
        denom = self.caught + self.false_positives
        return self.caught / denom if denom else 0.0

    def f1(self) -> float:
        r, p = self.recall, self.precision
        return 2 * p * r / (p + r) if (p + r) else 0.0


def flatten_dialog(dialog: dict, doc_id: str) -> tuple[str, list[SpanHit], int]:
    """Join utterances with newlines; remap per-utterance PNE offsets."""
    parts: list[str] = []
    hits: list[SpanHit] = []
    skipped = 0
    offset = 0
    for sent in dialog.get("sentence") or []:
        form = sent.get("form") or ""
        for pne in sent.get("PNE") or []:
            label = str(pne.get("label") or "")
            if label not in _LABEL_MAP:
                skipped += 1
                continue
            mapped = _LABEL_MAP[label]
            if mapped is None:
                skipped += 1
                continue
            begin = int(pne["begin"])
            end = int(pne["end"])
            surface = form[begin:end]
            if mapped == "person" and len(surface.strip()) < _PERSON_MIN_LEN:
                skipped += 1
                continue
            if begin >= end or not surface:
                continue
            hits.append(
                SpanHit(
                    start=offset + begin,
                    end=offset + end,
                    text=surface,
                    category=mapped,
                    domain="dialogue",
                    doc_id=doc_id,
                    source_type=label,
                )
            )
        parts.append(form)
        offset += len(form) + 1  # +1 for joining newline
    return "\n".join(parts), hits, skipped


def score_doc(gt: list[SpanHit], detected, board: ScoreBoard, max_examples: int) -> None:
    board.docs += 1
    for g in gt:
        board.gt_total += 1
        board.per_category[g.category][1] += 1
        coverers = [d for d in detected if d.start <= g.start and d.end >= g.end]
        if any(d.category.value == g.category for d in coverers):
            board.caught += 1
            board.per_category[g.category][0] += 1
        else:
            board.miss_by_type[g.source_type] += 1
            if len(board.missed_examples) < max_examples:
                board.missed_examples.append(
                    {
                        "doc_id": g.doc_id,
                        "type": g.source_type,
                        "category": g.category,
                        "text": g.text,
                        "start": g.start,
                        "end": g.end,
                        "covered_as": [d.category.value for d in coverers],
                    }
                )
    for d in detected:
        overlap = any(
            d.start < g.end and d.end > g.start and g.category == d.category.value
            for g in gt
        )
        if not overlap:
            board.false_positives += 1
            board.per_category[d.category.value][2] += 1
            board.fp_by_category[d.category.value] += 1
            if len(board.fp_examples) < max_examples:
                board.fp_examples.append(
                    {
                        "category": d.category.value,
                        "text": d.text,
                        "start": d.start,
                        "end": d.end,
                        "sources": [s.value for s in d.sources],
                    }
                )


def ensure_dataset(path: Path, fetch: bool) -> Path:
    if path.is_file():
        return path
    if not fetch:
        raise SystemExit(
            f"Missing {path}. Pass --fetch to download from Zenodo, or place "
            f"PII_dataset_V3.json there manually."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {_ZENODO_URL} → {path} …", flush=True)
    import urllib.request

    urllib.request.urlretrieve(_ZENODO_URL, path)
    return path


def run(args: argparse.Namespace) -> int:
    from redactor.detection.engine import build_engine

    data_path = ensure_dataset(Path(args.data), args.fetch)
    reports = Path(args.reports_dir)
    reports.mkdir(parents=True, exist_ok=True)

    print(f"Loading {data_path} …", flush=True)
    dialogs = json.loads(data_path.read_text(encoding="utf-8"))
    if not isinstance(dialogs, list):
        raise SystemExit("Expected a JSON list of dialogs")

    rng = random.Random(args.seed)
    idxs = list(range(len(dialogs)))
    rng.shuffle(idxs)
    if args.sample and args.sample < len(idxs):
        idxs = idxs[: args.sample]

    print(
        f"Scoring {len(idxs)} dialogs (sample={args.sample or 'all'}, "
        f"seed={args.seed}, mode={args.mode}) …",
        flush=True,
    )

    engine = build_engine(args.mode)
    board = ScoreBoard()
    for n, i in enumerate(idxs, 1):
        doc_id = f"kdpii-{i}"
        text, gt, skipped = flatten_dialog(dialogs[i], doc_id)
        board.skipped_entities += skipped
        detected = engine.detect(text)
        score_doc(gt, detected, board, args.examples)
        if n % 200 == 0 or n == len(idxs):
            print(
                f"  [{n}/{len(idxs)}] recall={board.recall:.3f} "
                f"precision={board.precision:.3f} f1={board.f1():.3f}",
                flush=True,
            )

    cat_table = {}
    for cat, (caught, total, fp) in sorted(board.per_category.items()):
        prec = caught / (caught + fp) if (caught + fp) else 0.0
        cat_table[cat] = {
            "caught": caught,
            "total": total,
            "fp": fp,
            "recall": (caught / total) if total else 0.0,
            "precision": prec,
        }

    report = {
        "dataset": "kdpii/PII_dataset_V3.json",
        "zenodo": "https://zenodo.org/records/16759166",
        "mode": args.mode,
        "docs": board.docs,
        "gt_total": board.gt_total,
        "caught": board.caught,
        "false_positives": board.false_positives,
        "skipped_entities": board.skipped_entities,
        "recall": board.recall,
        "precision": board.precision,
        "f1": board.f1(),
        "per_category": cat_table,
        "miss_by_type": dict(board.miss_by_type.most_common()),
        "fp_by_category": dict(board.fp_by_category.most_common()),
        "missed_examples": board.missed_examples,
        "fp_examples": board.fp_examples,
        "person_min_length": _PERSON_MIN_LEN,
    }
    out = reports / f"kdpii_{args.mode}_n{board.docs}_seed{args.seed}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\nrecall={board.recall:.3f} precision={board.precision:.3f} "
        f"f1={board.f1():.3f}  (gt={board.gt_total}, fp={board.false_positives})"
    )
    print(f"Wrote {out}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default=_DEFAULT_JSON)
    p.add_argument("--fetch", action="store_true", help="Download V3 JSON if missing")
    p.add_argument("--sample", type=int, default=0, help="0 = all dialogs")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--mode", default="deterministic")
    p.add_argument("--examples", type=int, default=40)
    p.add_argument(
        "--reports-dir",
        default="mydocs/external-eval/reports",
    )
    return run(p.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
