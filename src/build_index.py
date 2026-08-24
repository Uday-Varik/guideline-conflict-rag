"""Build (or rebuild) the Chroma dense index from the generated corpus.

Run from the repo root:
    python -m src.build_index
"""

from __future__ import annotations

from src.ingest import load_chunks
from src.retrieval.dense import DEFAULT_DB_DIR, DenseRetriever


def main() -> None:
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks")
    retriever = DenseRetriever()
    retriever.build_index(chunks)
    print(f"Indexed {len(chunks)} chunks into Chroma at {DEFAULT_DB_DIR}")


if __name__ == "__main__":
    main()
