"""BM25 (keyword) retrieval over the corpus chunks."""

from __future__ import annotations

from rank_bm25 import BM25Okapi

from src.ingest import Chunk


def _tokenize(text: str) -> list[str]:
    return text.lower().split()


class BM25Retriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        corpus_tokens = [_tokenize(c.text) for c in chunks]
        self.bm25 = BM25Okapi(corpus_tokens)

    def query(self, question: str, top_k: int = 10) -> list[dict]:
        scores = self.bm25.get_scores(_tokenize(question))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        hits = []
        for idx in ranked:
            chunk = self.chunks[idx]
            hits.append({
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "metadata": chunk.metadata,
                "score": float(scores[idx]),
            })
        return hits
