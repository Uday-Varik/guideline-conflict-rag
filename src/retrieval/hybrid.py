"""Hybrid retrieval: BM25 + dense fused via reciprocal rank fusion, then
optionally reranked by a cross-encoder. This is the pipeline that replaces
the Week 1 dense-only baseline once callers opt in."""

from __future__ import annotations

from src.ingest import Chunk, load_chunks
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.dense import DenseRetriever
from src.retrieval.fusion import reciprocal_rank_fusion
from src.retrieval.reranker import Reranker


class HybridRetriever:
    def __init__(self, chunks: list[Chunk] | None = None):
        self.chunks = chunks or load_chunks()
        self.dense = DenseRetriever()
        self.bm25 = BM25Retriever(self.chunks)
        self.reranker = Reranker()

    def query(
        self, question: str, candidate_k: int = 15, top_k: int = 5, use_rerank: bool = True
    ) -> list[dict]:
        dense_hits = self.dense.query(question, top_k=candidate_k)
        bm25_hits = self.bm25.query(question, top_k=candidate_k)
        fused = reciprocal_rank_fusion([dense_hits, bm25_hits], top_k=candidate_k)
        if not use_rerank:
            return fused[:top_k]
        return self.reranker.rerank(question, fused, top_k=top_k)
