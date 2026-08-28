from src.retrieval.fusion import reciprocal_rank_fusion


def test_fusion_prefers_items_ranked_highly_in_multiple_lists():
    list_a = [{"chunk_id": "a"}, {"chunk_id": "b"}, {"chunk_id": "c"}]
    list_b = [{"chunk_id": "b"}, {"chunk_id": "a"}, {"chunk_id": "d"}]

    fused = reciprocal_rank_fusion([list_a, list_b], top_k=4)
    fused_ids = [h["chunk_id"] for h in fused]

    assert fused_ids[0] in {"a", "b"}
    assert set(fused_ids) == {"a", "b", "c", "d"}


def test_fusion_respects_top_k():
    list_a = [{"chunk_id": str(i)} for i in range(10)]
    fused = reciprocal_rank_fusion([list_a], top_k=3)
    assert len(fused) == 3
    assert [h["chunk_id"] for h in fused] == ["0", "1", "2"]


def test_fusion_handles_empty_lists():
    assert reciprocal_rank_fusion([[], []], top_k=5) == []
