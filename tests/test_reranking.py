"""Unit tests for the rerank ordering step (no model download needed)."""

from src.reranking import rank_by_scores


def make_hit(text: str) -> dict:
    return {"_id": text, "_source": {"text": text}}


def test_orders_hits_by_descending_score():
    hits = [make_hit("a"), make_hit("b"), make_hit("c")]
    ranked = rank_by_scores(hits, [0.1, 0.9, 0.5], top_n=3)

    assert [hit["_id"] for hit in ranked] == ["b", "c", "a"]


def test_keeps_only_top_n_and_attaches_score():
    hits = [make_hit("a"), make_hit("b"), make_hit("c")]
    ranked = rank_by_scores(hits, [0.2, 0.7, 0.4], top_n=2)

    assert len(ranked) == 2
    assert ranked[0]["_id"] == "b"
    assert ranked[0]["_rerank_score"] == 0.7
    assert ranked[1]["_rerank_score"] == 0.4


def test_does_not_mutate_original_hits():
    hits = [make_hit("a")]
    rank_by_scores(hits, [1.0], top_n=1)

    assert "_rerank_score" not in hits[0]
