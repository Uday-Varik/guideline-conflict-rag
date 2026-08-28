"""Cross-encoder reranking on top of a fused candidate set."""

from __future__ import annotations

from sentence_transformers import CrossEncoder

RERANKER_MODEL = "BAAI/bge-reranker-base"


class Reranker:
    def __init__(self, model_name: str = RERANKER_MODEL):
        self.model = CrossEncoder(model_name)

    def rerank(self, question: str, hits: list[dict], top_k: int = 5) -> list[dict]:
        if not hits:
            return []
        pairs = [(question, h["text"]) for h in hits]
        scores = self.model.predict(pairs)
        for hit, score in zip(hits, scores):
            hit["rerank_score"] = float(score)
        return sorted(hits, key=lambda h: h["rerank_score"], reverse=True)[:top_k]
