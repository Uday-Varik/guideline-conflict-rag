"""LLM-based answer generation with source citation, given retrieved chunks.

Requires ANTHROPIC_API_KEY to be set (see .env.example).
"""

from __future__ import annotations

import os

from anthropic import Anthropic

DEFAULT_MODEL = "claude-sonnet-4-5"

SYSTEM_PROMPT = """You are an underwriting assistant answering questions about lending \
guidelines using ONLY the provided source excerpts. Rules:

1. Cite every claim with the doc_id(s) it came from, e.g. [MERC-DTI_MAX-v2].
2. If the retrieved sources disagree across investors, say so explicitly and summarize \
each investor's value rather than picking one.
3. If a source is marked SUPERSEDED BY another doc_id, do not treat it as current — use \
the current version instead, and note that an older version exists.
4. If none of the sources actually answer the question, say the knowledge base does not \
cover it. Do not guess or use outside knowledge.
"""


def build_context(hits: list[dict]) -> str:
    blocks = []
    for hit in hits:
        meta = hit["metadata"]
        superseded = (
            f" (SUPERSEDED BY {meta['superseded_by']})" if meta.get("superseded_by") else ""
        )
        investor = meta.get("investor") or "firm-wide"
        blocks.append(
            f"[{meta['doc_id']}]{superseded} — {meta['title']} ({investor})\n{hit['text']}"
        )
    return "\n\n---\n\n".join(blocks)


def answer_question(question: str, hits: list[dict], client: Anthropic | None = None) -> str:
    client = client or Anthropic()
    context = build_context(hits)
    response = client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL),
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"Sources:\n\n{context}\n\nQuestion: {question}",
        }],
    )
    return response.content[0].text
