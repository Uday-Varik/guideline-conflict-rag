"""Load the generated corpus and split each document into retrieval chunks.

Chunking is section-based (split on markdown '## ' headers) rather than
fixed-size, since the generated documents are short and already structured
into Policy/Notes sections — splitting on that structure is more meaningful
than an arbitrary token-count window for documents this size.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX_PATH = ROOT / "data" / "raw" / "corpus_index.jsonl"


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    section: str
    text: str
    metadata: dict


def _split_sections(body: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_name = "header"
    current_lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("## "):
            if current_lines:
                sections.append((current_name, "\n".join(current_lines).strip()))
            current_name = line[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_name, "\n".join(current_lines).strip()))
    return [(name, text) for name, text in sections if text]


def load_chunks(index_path: Path = DEFAULT_INDEX_PATH) -> list[Chunk]:
    chunks: list[Chunk] = []
    with index_path.open(encoding="utf-8") as f:
        for line in f:
            doc = json.loads(line)
            doc_path = ROOT / doc["path"]
            body = doc_path.read_text(encoding="utf-8")
            for i, (section, text) in enumerate(_split_sections(body)):
                chunks.append(Chunk(
                    chunk_id=f"{doc['doc_id']}::{i}",
                    doc_id=doc["doc_id"],
                    section=section,
                    text=text,
                    metadata={
                        "doc_id": doc["doc_id"],
                        "title": doc["title"],
                        "investor": doc["investor"] or "",
                        "topic": doc["topic"] or "",
                        "category": doc["category"],
                        "effective_date": doc["effective_date"],
                        "superseded_by": doc["superseded_by"] or "",
                        "section": section,
                    },
                ))
    return chunks


if __name__ == "__main__":
    loaded = load_chunks()
    print(f"Loaded {len(loaded)} chunks from corpus index")
