"""Manual smoke test for dense retrieval only (no LLM call needed).

Run:
    python -m src.try_retrieval
"""

from __future__ import annotations

import json
from pathlib import Path

from src.retrieval.dense import DenseRetriever

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT / "data" / "raw" / "questions.jsonl"


def main() -> None:
    with QUESTIONS_PATH.open(encoding="utf-8") as f:
        all_questions = [json.loads(line) for line in f]

    by_category: dict[str, dict] = {}
    for q in all_questions:
        by_category.setdefault(q["category"], q)

    retriever = DenseRetriever()

    for category, q in by_category.items():
        print(f"\n=== {category.upper()} - {q['id']} ===")
        print(f"Q: {q['question']}")
        print(f"expected_doc_ids: {q['expected_doc_ids']}")
        hits = retriever.query(q["question"], top_k=4)
        for h in hits:
            m = h["metadata"]
            print(f"  hit: {m['doc_id']:<22} dist={h['distance']:.4f}  "
                  f"investor={m.get('investor') or '-':<24} section={m['section']}")


if __name__ == "__main__":
    main()
