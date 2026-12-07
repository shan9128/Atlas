import pytest

from atlas.tools.hybrid_retriever import (
    reciprocal_rank_fusion,
    filter_relevant_chunks
)


def test_rrf_rank_order():

    ranked_lists = [
        ["A", "B"],
        ["A", "B", "C"]
    ]

    results = reciprocal_rank_fusion(ranked_lists)

    assert [item[0] for item in results] == ["A", "B", "C"]


def test_rrf_score():

    results = reciprocal_rank_fusion([
        ["A"],
        ["A"]
    ])

    assert results[0][1] == pytest.approx(2 / 61)


def test_rrf_empty_input():

    assert reciprocal_rank_fusion([]) == []


def test_rrf_invalid_k():

    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["A"]], k=0)


def test_rrf_state_isolation():

    ranked_lists = [["A", "B"], ["A", "C"]]

    assert (
        reciprocal_rank_fusion(ranked_lists)
        == reciprocal_rank_fusion(ranked_lists)
    )


def test_filter_relevant_chunks():

    results = [
        {"chunk_id": "A", "bm25_score": 8.8, "similarity": 0.93},
        {"chunk_id": "B", "similarity": 0.75},
        {"chunk_id": "C", "similarity": 0.55},
        {"chunk_id": "D", "bm25_score": 2.0},
        {"chunk_id": "E", "bm25_score": None, "similarity": None}
    ]

    filtered = filter_relevant_chunks(results)

    assert [item["chunk_id"] for item in filtered] == [
        "A", "B", "D"
    ]


def test_filter_empty_results():

    assert filter_relevant_chunks([]) == []


@pytest.mark.parametrize("threshold", [-0.1, 1.1])
def test_filter_invalid_threshold(threshold):

    with pytest.raises(ValueError):
        filter_relevant_chunks([], min_similarity=threshold)