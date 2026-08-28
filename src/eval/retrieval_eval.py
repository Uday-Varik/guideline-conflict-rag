"""Retrieval-only ablation: dense-only vs hybrid (BM25+dense) vs hybrid+rerank.

Deliberately requires no LLM — it measures whether retrieval finds the right
source documents, using expected_doc_ids from data/raw/questions.jsonl as
ground truth. This is separate from the RAGAS harness (src/eval/ragas_eval.py),
which measures generation quality and needs an LLM to run.

For factual/superseded questions (single expected doc), the metric is
doc-level hit@k: did any expected doc appear in the top-k retrieved chunks.
For conflict questions (multiple expected docs, one per investor), the
metric is coverage@k: what fraction of the expected investor docs appeared.

Run:
    python -m src.eval.retrieval_eval
"""

from __future__ import annotations

import json
from pathlib import Path

from src.ingest import load_chunks
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.dense import DenseRetriever
from src.retrieval.fusion import reciprocal_rank_fusion
from src.retrieval.reranker import Reranker

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS_PATH = ROOT / "data" / "raw" / "questions.jsonl"

TOP_K = 5
CANDIDATE_K = 15


def _doc_ids(hits: list[dict]) -> list[str]:
    seen: list[str] = []
    for hit in hits:
        doc_id = hit["metadata"]["doc_id"]
        if doc_id not in seen:
            seen.append(doc_id)
    return seen


def _score(category: str, expected: set[str], got: list[str]) -> float:
    if category == "conflict":
        return len(expected & set(got)) / len(expected)
    return 1.0 if expected & set(got) else 0.0


def _rank1_correct(expected: set[str], got: list[str]) -> float:
    """Stricter than hit@k: does the #1 ranked hit land on an expected doc?
    For 'superseded' questions this is the metric that actually matters —
    hit@5 is saturated (both the current and stale doc fit in top-5
    regardless of method), but rank-1 tests whether retrieval actually
    prefers the current version over the near-identical stale one."""
    if not got:
        return 0.0
    return 1.0 if got[0] in expected else 0.0


def evaluate() -> None:
    with QUESTIONS_PATH.open(encoding="utf-8") as f:
        questions = [json.loads(line) for line in f]

    chunks = load_chunks()
    dense = DenseRetriever()
    bm25 = BM25Retriever(chunks)
    reranker = Reranker()

    results: dict[str, dict[str, list[float]]] = {
        "factual": {"dense": [], "hybrid": [], "hybrid_rerank": []},
        "superseded": {"dense": [], "hybrid": [], "hybrid_rerank": []},
        "conflict": {"dense": [], "hybrid": [], "hybrid_rerank": []},
    }
    rank1_results: dict[str, list[float]] = {"dense": [], "hybrid": [], "hybrid_rerank": []}
    unanswerable_top_distances: list[float] = []

    for q in questions:
        category = q["category"]
        question_text = q["question"]
        dense_hits = dense.query(question_text, top_k=CANDIDATE_K)

        if category == "unanswerable":
            if dense_hits:
                unanswerable_top_distances.append(dense_hits[0]["distance"])
            continue

        expected = set(q["expected_doc_ids"])
        if not expected or category not in results:
            continue

        bm25_hits = bm25.query(question_text, top_k=CANDIDATE_K)
        fused = reciprocal_rank_fusion([dense_hits, bm25_hits], top_k=CANDIDATE_K)
        reranked = reranker.rerank(question_text, fused, top_k=TOP_K)

        dense_ids = _doc_ids(dense_hits[:TOP_K])
        hybrid_ids = _doc_ids(fused[:TOP_K])
        rerank_ids = _doc_ids(reranked)

        results[category]["dense"].append(_score(category, expected, dense_ids))
        results[category]["hybrid"].append(_score(category, expected, hybrid_ids))
        results[category]["hybrid_rerank"].append(_score(category, expected, rerank_ids))

        if category == "superseded":
            rank1_results["dense"].append(_rank1_correct(expected, dense_ids))
            rank1_results["hybrid"].append(_rank1_correct(expected, hybrid_ids))
            rank1_results["hybrid_rerank"].append(_rank1_correct(expected, rerank_ids))

    print(f"Retrieval ablation (top_{TOP_K}, candidate_k={CANDIDATE_K})\n")
    header = f"{'category':<12} {'n':>4} {'dense':>8} {'hybrid':>8} {'+rerank':>8}"
    print(header)
    print("-" * len(header))
    for category, methods in results.items():
        n = len(methods["dense"])
        if n == 0:
            continue
        avg = {m: sum(v) / n for m, v in methods.items()}
        print(
            f"{category:<12} {n:>4} {avg['dense']:>8.3f} {avg['hybrid']:>8.3f} "
            f"{avg['hybrid_rerank']:>8.3f}"
        )

    n_rank1 = len(rank1_results["dense"])
    if n_rank1:
        avg_rank1 = {m: sum(v) / n_rank1 for m, v in rank1_results.items()}
        print(
            f"\nsuperseded rank-1 accuracy (does the #1 hit land on the CURRENT doc, not the "
            f"stale one? n={n_rank1}):\n"
            f"  dense={avg_rank1['dense']:.3f}  hybrid={avg_rank1['hybrid']:.3f}  "
            f"+rerank={avg_rank1['hybrid_rerank']:.3f}"
        )

    if unanswerable_top_distances:
        avg_dist = sum(unanswerable_top_distances) / len(unanswerable_top_distances)
        print(
            f"\nunanswerable questions: avg top-1 dense distance = {avg_dist:.3f} "
            f"(n={len(unanswerable_top_distances)}; higher = less confident match, which "
            "is the desired signal)"
        )


if __name__ == "__main__":
    evaluate()
