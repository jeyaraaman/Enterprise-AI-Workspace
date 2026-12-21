
from app.services.semantic_search import (
    _content_hash,
    _deduplicate_content,
    _select_diverse_results,
)


def make_result(
    document_id,
    chunk_id,
    similarity,
    content=None,
):
    return {
        "document_id": document_id,
        "document_name": f"document_{document_id}.pdf",
        "chunk_id": chunk_id,
        "chunk_index": 0,
        "content": content or f"Unique content from chunk {chunk_id}",
        "similarity": similarity,
    }


def test_content_hash_normalizes_whitespace():
    first = "Machine Learning   is important."
    second = "Machine Learning\nis important."

    assert _content_hash(first) == _content_hash(second)


def test_duplicate_content_keeps_highest_similarity():
    results = [
        make_result(
            2, 201, 0.80,
            "Programming Fundamentals\nMachine Learning",
        ),
        make_result(
            3, 301, 0.90,
            "Programming Fundamentals Machine Learning",
        ),
    ]

    selected = _deduplicate_content(results)

    assert len(selected) == 1
    assert selected[0]["document_id"] == 3
    assert selected[0]["chunk_id"] == 301
    assert selected[0]["similarity"] == 0.90


def test_duplicate_content_preserves_source_metadata():
    results = [
        make_result(
            2, 201, 0.80,
            "Identical content",
        ),
        make_result(
            3, 301, 0.90,
            "Identical   content",
        ),
    ]

    selected = _deduplicate_content(results)

    assert selected[0]["document_name"] == "document_3.pdf"
    assert selected[0]["document_id"] == 3
    assert selected[0]["chunk_id"] == 301


def test_different_content_is_not_deduplicated():
    results = [
        make_result(1, 101, 0.95, "Machine Learning"),
        make_result(2, 201, 0.90, "Deep Learning"),
    ]

    selected = _deduplicate_content(results)

    assert len(selected) == 2


def test_diversity_prioritizes_different_documents():
    results = [
        make_result(1, 101, 0.95),
        make_result(1, 102, 0.90),
        make_result(1, 103, 0.85),
        make_result(2, 201, 0.80),
        make_result(3, 301, 0.75),
    ]

    selected = _select_diverse_results(results, top_k=3)

    assert [r["document_id"] for r in selected] == [1, 2, 3]


def test_diversity_fills_remaining_positions():
    results = [
        make_result(1, 101, 0.95),
        make_result(1, 102, 0.90),
        make_result(2, 201, 0.85),
    ]

    selected = _select_diverse_results(results, top_k=5)

    assert len(selected) == 3
    assert {r["chunk_id"] for r in selected} == {101, 102, 201}


def test_diversity_preserves_order_within_each_document():
    results = [
        make_result(1, 101, 0.95),
        make_result(1, 102, 0.90),
        make_result(2, 201, 0.85),
        make_result(2, 202, 0.80),
    ]

    selected = _select_diverse_results(results, top_k=4)

    assert [r["chunk_id"] for r in selected] == [
        101,
        201,
        102,
        202,
    ]


def test_diversity_returns_empty_for_empty_results():
    assert _select_diverse_results([], top_k=5) == []


def test_diversity_deduplicates_across_documents():
    results = [
        make_result(1, 101, 0.95, "Repeated roadmap content"),
        make_result(2, 201, 0.90, "Repeated roadmap content"),
        make_result(3, 301, 0.85, "Different content"),
    ]

    selected = _select_diverse_results(results, top_k=5)

    assert len(selected) == 2
    assert selected[0]["document_id"] == 1
    assert selected[1]["document_id"] == 3
