"""Generate the synthetic lending-guideline corpus for guideline-conflict-rag.

Deterministic given --seed. Writes one markdown file per document to
data/raw/corpus/ and an index (data/raw/corpus_index.jsonl) with the
metadata needed by generate_questions.py and the retrieval pipeline.

Run:
    python data/scripts/generate_corpus.py
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

from domain import (
    AGENCY_BASELINE,
    FILLER_BULLETINS,
    HELD_OUT_PAIRS,
    INVESTOR_CODES,
    INVESTORS,
    TOPIC_META,
    GeneratedDoc,
    render_bulletin_body,
    render_guideline_body,
    sample_topic_value,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = ROOT / "data" / "raw" / "corpus"
DEFAULT_INDEX_PATH = ROOT / "data" / "raw" / "corpus_index.jsonl"

TODAY = date(2026, 8, 23)


def _random_date(rng: random.Random, months_ago_low: int, months_ago_high: int) -> date:
    days_ago = rng.randint(months_ago_low * 30, months_ago_high * 30)
    return TODAY - timedelta(days=days_ago)


def _make_guideline_docs(rng: random.Random) -> list[GeneratedDoc]:
    docs: list[GeneratedDoc] = []
    all_parties = INVESTORS + [AGENCY_BASELINE]

    for topic, meta in TOPIC_META.items():
        for investor in all_parties:
            if (investor, topic) in HELD_OUT_PAIRS:
                continue

            code = INVESTOR_CODES[investor]
            base_id = f"{code}-{topic.upper()}"
            has_prior_version = rng.random() < 0.45

            raw_current, display_current = sample_topic_value(rng, meta)
            current_effective = _random_date(rng, 1, 6)
            current_doc_id = f"{base_id}-v2" if has_prior_version else f"{base_id}-v1"
            current_version = 2 if has_prior_version else 1

            prior_doc_id = None
            if has_prior_version:
                raw_prior, display_prior = sample_topic_value(rng, meta)
                prior_effective = current_effective - timedelta(days=rng.randint(365, 730))
                prior_doc_id = f"{base_id}-v1"
                docs.append(GeneratedDoc(
                    doc_id=prior_doc_id,
                    title=meta["title"],
                    investor=investor,
                    topic=topic,
                    category="guideline",
                    version=1,
                    effective_date=prior_effective.isoformat(),
                    superseded_by=current_doc_id,
                    supersedes=None,
                    numeric_value=raw_prior if meta["kind"] != "choice" else None,
                    display_value=display_prior,
                    body=render_guideline_body(
                        investor, meta, display_prior,
                        prior_effective.isoformat(), prior_doc_id, 1,
                        superseded_note=None,
                    ),
                ))

            superseded_note = None
            if has_prior_version:
                superseded_note = (
                    f"This version supersedes {prior_doc_id}, effective "
                    f"{current_effective.isoformat()}."
                )

            docs.append(GeneratedDoc(
                doc_id=current_doc_id,
                title=meta["title"],
                investor=investor,
                topic=topic,
                category="guideline",
                version=current_version,
                effective_date=current_effective.isoformat(),
                superseded_by=None,
                supersedes=prior_doc_id,
                numeric_value=raw_current if meta["kind"] != "choice" else None,
                display_value=display_current,
                body=render_guideline_body(
                    investor, meta, display_current,
                    current_effective.isoformat(), current_doc_id, current_version,
                    superseded_note=superseded_note,
                ),
            ))

    return docs


def _make_filler_docs(rng: random.Random) -> list[GeneratedDoc]:
    docs: list[GeneratedDoc] = []
    for cat_idx, (title, text) in enumerate(FILLER_BULLETINS):
        n_revisions = rng.randint(3, 5)
        for rev in range(1, n_revisions + 1):
            bulletin_no = cat_idx * 100 + rev
            doc_id = f"BUL-{cat_idx:02d}-{rev}"
            effective = _random_date(rng, 1, 30)
            docs.append(GeneratedDoc(
                doc_id=doc_id,
                title=title,
                investor=None,
                topic=None,
                category="bulletin",
                version=rev,
                effective_date=effective.isoformat(),
                superseded_by=None,
                supersedes=None,
                numeric_value=None,
                display_value="",
                body=render_bulletin_body(
                    title, text, effective.isoformat(), doc_id, bulletin_no
                ),
            ))
    return docs


def generate(seed: int, out_dir: Path, index_path: Path) -> list[GeneratedDoc]:
    rng = random.Random(seed)
    docs = _make_guideline_docs(rng) + _make_filler_docs(rng)

    out_dir.mkdir(parents=True, exist_ok=True)
    index_path.parent.mkdir(parents=True, exist_ok=True)

    with index_path.open("w", encoding="utf-8") as index_file:
        for doc in docs:
            doc_path = out_dir / f"{doc.doc_id}.md"
            doc_path.write_text(doc.body, encoding="utf-8")
            index_file.write(json.dumps({
                "doc_id": doc.doc_id,
                "title": doc.title,
                "investor": doc.investor,
                "topic": doc.topic,
                "category": doc.category,
                "version": doc.version,
                "effective_date": doc.effective_date,
                "superseded_by": doc.superseded_by,
                "supersedes": doc.supersedes,
                "numeric_value": doc.numeric_value,
                "display_value": doc.display_value,
                "path": str(doc_path.relative_to(ROOT)),
            }) + "\n")

    return docs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--index-path", type=Path, default=DEFAULT_INDEX_PATH)
    args = parser.parse_args()

    docs = generate(args.seed, args.out_dir, args.index_path)
    n_guideline = sum(1 for d in docs if d.category == "guideline")
    n_bulletin = sum(1 for d in docs if d.category == "bulletin")
    n_superseded = sum(1 for d in docs if d.superseded_by is not None)
    print(f"Generated {len(docs)} documents ({n_guideline} guideline, {n_bulletin} bulletin)")
    print(f"  {n_superseded} guideline docs are superseded by a newer version")
    print(f"  {len(HELD_OUT_PAIRS)} investor/topic pairs deliberately held out")
    print(f"Wrote markdown to {args.out_dir}")
    print(f"Wrote index to {args.index_path}")


if __name__ == "__main__":
    main()
