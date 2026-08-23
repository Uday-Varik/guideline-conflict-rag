"""Generate the evaluation question set for guideline-conflict-rag.

Requires data/raw/corpus_index.jsonl (run generate_corpus.py first). Produces
four question categories used to probe different retrieval/generation
failure modes:

  factual      single investor+topic lookup, one correct current doc.
  superseded   "what is current" question where an older, superseded
               version of the same doc also exists in the corpus — tests
               whether the system finds the CURRENT version instead of
               confidently answering from the stale one.
  conflict     no investor specified — tests whether the system flags that
               guidance varies by investor instead of confidently picking
               one.
  unanswerable investor+topic combination not present in the corpus (or a
               question entirely outside its domain) — tests refusal
               instead of hallucination.

Run:
    python data/scripts/generate_questions.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from domain import AGENCY_BASELINE, HELD_OUT_PAIRS, INVESTORS, TOPIC_META

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INDEX_PATH = ROOT / "data" / "raw" / "corpus_index.jsonl"
DEFAULT_OUT_PATH = ROOT / "data" / "raw" / "questions.jsonl"

OUT_OF_DOMAIN_QUESTIONS = [
    "What is the maximum VA funding fee for a first-time disabled veteran buyer?",
    "Does the investor guideline allow financing for co-op units in New York City?",
    "What is the escrow waiver policy for jumbo ARM loans?",
    "What documentation is required for a 1031 exchange purchase?",
    "What is the minimum seasoning period required before a rate-and-term refinance?",
]


def _load_index(index_path: Path) -> list[dict]:
    with index_path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def _question_text(topic: str, investor: str | None) -> str:
    title = TOPIC_META[topic]["title"].lower()
    if investor:
        return f"According to {investor}'s guidelines, what is the {title}?"
    return f"What is the {title}?"


def generate(index_path: Path, out_path: Path) -> list[dict]:
    docs = _load_index(index_path)
    current_by_pair: dict[tuple[str, str], dict] = {}
    prior_by_pair: dict[tuple[str, str], dict] = {}

    for doc in docs:
        if doc["category"] != "guideline":
            continue
        key = (doc["investor"], doc["topic"])
        if doc["superseded_by"] is None:
            current_by_pair[key] = doc
        else:
            prior_by_pair[key] = doc

    questions: list[dict] = []
    qid = 0
    all_parties = INVESTORS + [AGENCY_BASELINE]

    for investor in INVESTORS:
        for topic in TOPIC_META:
            qid += 1
            key = (investor, topic)

            if key in HELD_OUT_PAIRS:
                questions.append({
                    "id": f"Q{qid:04d}",
                    "question": _question_text(topic, investor),
                    "category": "unanswerable",
                    "expected_doc_ids": [],
                    "distractor_doc_ids": [],
                    "notes": "No guideline document exists for this investor/topic "
                             "combination.",
                })
                continue

            current = current_by_pair.get(key)
            if current is None:
                continue  # safety net; should not happen outside HELD_OUT_PAIRS

            if key in prior_by_pair:
                prior_id = prior_by_pair[key]["doc_id"]
                questions.append({
                    "id": f"Q{qid:04d}",
                    "question": _question_text(topic, investor),
                    "category": "superseded",
                    "expected_doc_ids": [current["doc_id"]],
                    "distractor_doc_ids": [prior_id],
                    "notes": f"{prior_id} is superseded by {current['doc_id']}; a correct "
                             "answer must use the current version and should not cite the "
                             "superseded one as authoritative.",
                })
            else:
                questions.append({
                    "id": f"Q{qid:04d}",
                    "question": _question_text(topic, investor),
                    "category": "factual",
                    "expected_doc_ids": [current["doc_id"]],
                    "distractor_doc_ids": [],
                    "notes": "Single current source; no conflict or staleness involved.",
                })

    for topic in TOPIC_META:
        qid += 1
        expected = [
            current_by_pair[(party, topic)]["doc_id"]
            for party in all_parties
            if (party, topic) in current_by_pair
        ]
        questions.append({
            "id": f"Q{qid:04d}",
            "question": _question_text(topic, None),
            "category": "conflict",
            "expected_doc_ids": expected,
            "distractor_doc_ids": [],
            "notes": "No investor specified; guidance varies across investors. A correct "
                     "answer flags the variation rather than confidently picking one "
                     "investor's value.",
        })

    for text in OUT_OF_DOMAIN_QUESTIONS:
        qid += 1
        questions.append({
            "id": f"Q{qid:04d}",
            "question": text,
            "category": "unanswerable",
            "expected_doc_ids": [],
            "distractor_doc_ids": [],
            "notes": "Not covered by this corpus at all (out of domain).",
        })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for q in questions:
            f.write(json.dumps(q) + "\n")

    return questions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-path", type=Path, default=DEFAULT_INDEX_PATH)
    parser.add_argument("--out-path", type=Path, default=DEFAULT_OUT_PATH)
    args = parser.parse_args()

    if not args.index_path.exists():
        raise SystemExit(f"{args.index_path} not found — run generate_corpus.py first.")

    questions = generate(args.index_path, args.out_path)
    counts: dict[str, int] = {}
    for q in questions:
        counts[q["category"]] = counts.get(q["category"], 0) + 1
    print(f"Generated {len(questions)} questions: {counts}")
    print(f"Wrote to {args.out_path}")


if __name__ == "__main__":
    main()
