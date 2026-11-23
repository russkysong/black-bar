#!/usr/bin/env python3
"""Score Blackbar Standard detection on a stratified K-PII-Bench sample.

Dataset: https://huggingface.co/datasets/woohyun212/k-pii-bench (CC BY 4.0).
Does not commit raw data — caches under mydocs/external-eval/cache/.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Repo root on sys.path when run as scripts/devtools/eval/…
_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

# K-PII-Bench entity type → Blackbar Category.value
# Types we cannot map fairly are skipped (counted in skipped_types).
_LABEL_MAP: dict[str, str | None] = {
    "PERSON": "person",
    "ORGANIZATION": "org",
    "EMAIL_ADDRESS": "email",
    "KR_PHONE_NUMBER": "phone",
    "KR_RRN": "gov_id",
    "KR_DRIVER_LICENSE": "gov_id",
    "KR_PASSPORT": "gov_id",
    "KR_BANK_ACCOUNT": "bank",
    "CREDIT_CARD": "credit_card",
    "IP_ADDRESS": "ip",
    "URL": "url",
    "DATE_OF_BIRTH": "date",
    "KR_LOCATION": "address",
    # Mapped to ID (generic identifier bucket) — imperfect but measurable.
    "KR_NHIS": "id",
    "KR_VEHICLE_PLATE": "id",
    "USERNAME": "id",
    # Skipped: not a Blackbar first-class redaction target / noisy for Standard.
    "NRP": None,
    "PERSONAL_ATTRIBUTE": None,
}

_HEADLINE_DOMAINS = frozenset({"legal", "government", "employment", "document"})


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
    )  # caught, total, fp
    per_domain: dict[str, list[int]] = field(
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


def map_entities(row: dict) -> tuple[list[SpanHit], int]:
    text = row["text"]
    domain = row.get("domain") or "unknown"
    doc_id = str(row.get("doc_id") or row.get("id") or "")
    hits: list[SpanHit] = []
    skipped = 0
    for ent in row.get("entities") or []:
        src_type = str(ent.get("type") or "")
        if src_type not in _LABEL_MAP:
            skipped += 1
            continue
        mapped = _LABEL_MAP[src_type]
        if mapped is None:
            skipped += 1
            continue
        start = int(ent["start"])
        end = int(ent["end"])
        surface = ent.get("surface") or text[start:end]
        if text[start:end] != surface:
            # Prefer offset slice when surface drifts.
            surface = text[start:end]
        if start >= end or not surface:
            continue
        hits.append(
            SpanHit(
                start=start,
                end=end,
                text=surface,
                category=mapped,
                domain=domain,
                doc_id=doc_id,
                source_type=src_type,
            )
        )
    return hits, skipped


def stratified_indices(domains: list[str], sample: int, seed: int) -> list[int]:
    by_domain: dict[str, list[int]] = defaultdict(list)
    for i, d in enumerate(domains):
        by_domain[d].append(i)
    rng = random.Random(seed)
    # Even quota per domain, remainder to largest domains.
    domains_sorted = sorted(by_domain.keys())
    if not domains_sorted:
        return []
    base = sample // len(domains_sorted)
    rem = sample % len(domains_sorted)
    chosen: list[int] = []
    for i, d in enumerate(domains_sorted):
        pool = by_domain[d]
        rng.shuffle(pool)
        n = min(len(pool), base + (1 if i < rem else 0))
        chosen.extend(pool[:n])
    # If some domains were short, top up from leftovers.
    if len(chosen) < sample:
        leftovers = [i for i in range(len(domains)) if i not in set(chosen)]
        rng.shuffle(leftovers)
        chosen.extend(leftovers[: sample - len(chosen)])
    rng.shuffle(chosen)
    return chosen[:sample]


def score_doc(gt: list[SpanHit], detected, board: ScoreBoard, max_examples: int) -> None:
    board.docs += 1
    for g in gt:
        board.gt_total += 1
        board.per_category[g.category][1] += 1
        board.per_domain[g.domain][1] += 1
        coverers = [d for d in detected if d.start <= g.start and d.end >= g.end]
        if any(d.category.value == g.category for d in coverers):
            board.caught += 1
            board.per_category[g.category][0] += 1
            board.per_domain[g.domain][0] += 1
        else:
            board.miss_by_type[g.source_type] += 1
            if len(board.missed_examples) < max_examples:
                board.missed_examples.append(
                    {
                        "doc_id": g.doc_id,
                        "domain": g.domain,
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
            board.per_domain[
                gt[0].domain if gt else "unknown"
            ][2] += 1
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


def run(args: argparse.Namespace) -> int:
    from datasets import load_dataset

    from redactor.detection.engine import build_engine

    cache = Path(args.cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    reports = Path(args.reports_dir)
    reports.mkdir(parents=True, exist_ok=True)

    print(f"Loading {args.dataset} split={args.split} …", flush=True)
    ds = load_dataset(
        args.dataset,
        split=args.split,
        cache_dir=str(cache / "hf"),
    )
    if args.domains:
        allow = {d.strip() for d in args.domains.split(",") if d.strip()}
        ds = ds.filter(lambda row: row.get("domain") in allow)
        print(f"Filtered to domains {sorted(allow)} → {len(ds)} docs", flush=True)

    domains = list(ds["domain"])
    idxs = stratified_indices(domains, args.sample, args.seed)
    print(
        f"Scoring {len(idxs)} docs (sample={args.sample}, seed={args.seed}, "
        f"mode={args.mode}) …",
        flush=True,
    )

    engine = build_engine(args.mode)
    board = ScoreBoard()
    for n, i in enumerate(idxs, 1):
        row = ds[int(i)]
        gt, skipped = map_entities(row)
        board.skipped_entities += skipped
        text = row["text"]
        detected = engine.detect(text)
        score_doc(gt, detected, board, args.examples)
        if n % 200 == 0 or n == len(idxs):
            print(
                f"  [{n}/{len(idxs)}] recall={board.recall:.3f} "
                f"precision={board.precision:.3f} f1={board.f1():.3f}",
                flush=True,
            )

    # Headline legal/gov slice from per_domain totals is approximate (fp
    # attributed to first GT domain). Recompute headline recall from examples
    # is heavy; instead report domain recall only (caught/total).
    domain_table = {}
    for dom, (caught, total, fp) in sorted(board.per_domain.items()):
        domain_table[dom] = {
            "caught": caught,
            "total": total,
            "fp": fp,
            "recall": (caught / total) if total else 0.0,
        }
    headline = {
        d: domain_table[d]
        for d in sorted(_HEADLINE_DOMAINS & set(domain_table))
    }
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
        "dataset": args.dataset,
        "split": args.split,
        "sample": len(idxs),
        "seed": args.seed,
        "mode": args.mode,
        "docs": board.docs,
        "gt_total": board.gt_total,
        "caught": board.caught,
        "false_positives": board.false_positives,
        "skipped_entities": board.skipped_entities,
        "recall": board.recall,
        "precision": board.precision,
        "f1": board.f1(),
        "headline_domains": headline,
        "per_category": cat_table,
        "per_domain": domain_table,
        "miss_by_type": dict(board.miss_by_type.most_common()),
        "fp_by_category": dict(board.fp_by_category.most_common()),
        "missed_examples": board.missed_examples,
        "fp_examples": board.fp_examples,
    }
    out = reports / f"k_pii_bench_{args.mode}_n{len(idxs)}_s{args.seed}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print("\n=== SCOREBOARD ===")
    print(f"docs={board.docs} gt={board.gt_total} skipped_unmapped={board.skipped_entities}")
    print(
        f"recall={board.recall:.3f} precision={board.precision:.3f} "
        f"f1={board.f1():.3f} fp={board.false_positives}"
    )
    print("\nHeadline domains (recall):")
    for d, row in headline.items():
        print(f"  {d:16} {row['recall']:.3f} ({row['caught']}/{row['total']})")
    print("\nPer category:")
    for cat, row in cat_table.items():
        print(
            f"  {cat:16} r={row['recall']:.3f} p={row['precision']:.3f} "
            f"({row['caught']}/{row['total']}, fp={row['fp']})"
        )
    print("\nTop miss types:")
    for t, c in board.miss_by_type.most_common(12):
        print(f"  {t:24} {c}")
    print("\nTop FP categories:")
    for t, c in board.fp_by_category.most_common(12):
        print(f"  {t:16} {c}")
    print(f"\nWrote {out}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", default="woohyun212/k-pii-bench")
    p.add_argument("--split", default="test_track_a")
    p.add_argument("--sample", type=int, default=5000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--mode", default="deterministic", choices=["regex", "deterministic", "enhanced"])
    p.add_argument("--domains", default="", help="Comma-separated domain filter")
    p.add_argument(
        "--cache-dir",
        default=str(_ROOT / "mydocs" / "external-eval" / "cache"),
    )
    p.add_argument(
        "--reports-dir",
        default=str(_ROOT / "mydocs" / "external-eval" / "reports"),
    )
    p.add_argument("--examples", type=int, default=40)
    return run(p.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
