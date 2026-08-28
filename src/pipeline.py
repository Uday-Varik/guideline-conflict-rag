"""End-to-end query pipeline: hybrid retrieval, then LLM generation.

Uses HybridRetriever (BM25 + dense + rerank) rather than the Week 1
dense-only baseline — src/eval/retrieval_eval.py showed hybrid+rerank beats
dense-only on the conflict category (0.592 vs 0.506 coverage@5), which is
the capability this project is meant to demonstrate.
"""

from __future__ import annotations

from src.generate import answer_question
from src.retrieval.hybrid import HybridRetriever

_retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever


def answer(question: str, top_k: int = 5) -> dict:
    retriever = get_retriever()
    hits = retriever.query(question, top_k=top_k)
    text = answer_question(question, hits)
    return {
        "question": question,
        "answer": text,
        "sources": [h["metadata"]["doc_id"] for h in hits],
    }
