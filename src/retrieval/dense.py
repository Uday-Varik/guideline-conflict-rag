"""Dense (embedding-based) retrieval over the corpus, backed by Chroma.

Week 1 scope: dense-only. Hybrid BM25 fusion + cross-encoder reranking are
layered on top of this in Week 2 (src/retrieval/bm25.py, reranker.py) —
this module is the baseline the ablation gets compared against.
"""

from __future__ import annotations

from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from src.ingest import Chunk

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_DIR = ROOT / "chroma_db"
COLLECTION_NAME = "guideline_chunks"
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"


class DenseRetriever:
    def __init__(self, db_dir: Path = DEFAULT_DB_DIR, model_name: str = EMBEDDING_MODEL):
        self.client = chromadb.PersistentClient(path=str(db_dir))
        self.model = SentenceTransformer(model_name)
        self.collection = self.client.get_or_create_collection(COLLECTION_NAME)

    def build_index(self, chunks: list[Chunk]) -> None:
        if self.collection.count() > 0:
            self.client.delete_collection(COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(COLLECTION_NAME)

        texts = [c.text for c in chunks]
        embeddings = self.model.encode(
            texts, show_progress_bar=True, normalize_embeddings=True
        )
        self.collection.add(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings.tolist(),
            documents=texts,
            metadatas=[c.metadata for c in chunks],
        )

    def query(self, question: str, top_k: int = 5) -> list[dict]:
        query_embedding = self.model.encode([question], normalize_embeddings=True)[0]
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=top_k,
        )
        hits = []
        for doc, meta, dist, chunk_id in zip(
            results["documents"][0], results["metadatas"][0],
            results["distances"][0], results["ids"][0],
        ):
            hits.append({
                "chunk_id": chunk_id,
                "text": doc,
                "metadata": meta,
                "distance": dist,
            })
        return hits
