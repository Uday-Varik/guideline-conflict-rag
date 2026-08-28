"""Reciprocal rank fusion for combining BM25 and dense retrieval result lists."""

from __future__ import annotations


def reciprocal_rank_fusion(
    rank_lists: list[list[dict]], k: int = 60, top_k: int = 10
) -> list[dict]:
    scores: dict[str, float] = {}
    items: dict[str, dict] = {}
    for rank_list in rank_lists:
        for rank, hit in enumerate(rank_list):
            chunk_id = hit["chunk_id"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
            items[chunk_id] = hit
    ranked_ids = sorted(scores, key=lambda cid: scores[cid], reverse=True)[:top_k]
    return [items[cid] for cid in ranked_ids]
