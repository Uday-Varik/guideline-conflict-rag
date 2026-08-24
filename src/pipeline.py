"""End-to-end query pipeline: dense retrieval, then LLM generation."""

from __future__ import annotations

from src.generate import answer_question
from src.retrieval.dense import DenseRetriever

_retriever: DenseRetriever | None = None


def get_retriever() -> DenseRetriever:
    global _retriever
    if _retriever is None:
        _retriever = DenseRetriever()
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
