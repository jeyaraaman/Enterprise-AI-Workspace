
from unittest.mock import MagicMock

import pytest

import app.services.semantic_search as search_module


class FakeColumn:
    def cosine_distance(self, embedding):
        return FakeDistance()

    def is_not(self, value):
        return ("is_not", value)

    def in_(self, values):
        return ("in", values)


class FakeDistance:
    def label(self, name):
        return self

    def __le__(self, value):
        return ("distance_lte", value)


class FakeDocument:
    id = FakeColumn()
    owner_id = FakeColumn()
    original_filename = FakeColumn()


class FakeDocumentChunk:
    id = FakeColumn()
    document_id = FakeColumn()
    embedding = FakeColumn()


class FakeQuery:
    def __init__(self, results):
        self.results = results

    def join(self, *args, **kwargs):
        return self

    def filter(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, *args, **kwargs):
        return self

    def all(self):
        return self.results


def make_chunk(chunk_id, document_id, filename, index, content, distance):
    chunk = MagicMock()
    chunk.id = chunk_id
    chunk.document_id = document_id
    chunk.chunk_index = index
    chunk.content = content

    document = MagicMock()
    document.id = document_id
    document.original_filename = filename

    return chunk, document, distance


def test_empty_query_is_rejected():
    db = MagicMock()

    with pytest.raises(ValueError, match="Search query cannot be empty"):
        search_module.semantic_search(
            db=db,
            user_id=99,
            query="   ",
        )

    db.query.assert_not_called()


def test_invalid_top_k_is_rejected():
    db = MagicMock()

    with pytest.raises(ValueError, match="top_k must be between 1 and 20"):
        search_module.semantic_search(
            db=db,
            user_id=99,
            query="machine learning",
            top_k=25,
        )

    db.query.assert_not_called()


def test_invalid_similarity_threshold_is_rejected():
    db = MagicMock()

    with pytest.raises(ValueError, match="similarity_threshold"):
        search_module.semantic_search(
            db=db,
            user_id=99,
            query="machine learning",
            similarity_threshold=1.5,
        )

    db.query.assert_not_called()


def test_exact_filename_results_are_prioritized_and_deduplicated(
    monkeypatch,
):
    monkeypatch.setattr(
        search_module,
        "Document",
        FakeDocument,
    )

    monkeypatch.setattr(
        search_module,
        "DocumentChunk",
        FakeDocumentChunk,
    )

    monkeypatch.setattr(
        search_module,
        "generate_embedding",
        lambda query: [0.1, 0.2, 0.3],
    )

    document = MagicMock()
    document.id = 10
    document.original_filename = "machine-learning.pdf"

    exact_chunk = make_chunk(
        chunk_id=101,
        document_id=10,
        filename="machine-learning.pdf",
        index=0,
        content="Machine learning introduction.",
        distance=0.20,
    )

    semantic_duplicate = make_chunk(
        chunk_id=101,
        document_id=10,
        filename="machine-learning.pdf",
        index=0,
        content="Machine learning introduction.",
        distance=0.20,
    )

    semantic_other = make_chunk(
        chunk_id=102,
        document_id=10,
        filename="machine-learning.pdf",
        index=1,
        content="Machine learning algorithms.",
        distance=0.30,
    )

    db = MagicMock()

    db.query.side_effect = [
        FakeQuery([document]),
        FakeQuery([exact_chunk]),
        FakeQuery([semantic_duplicate, semantic_other]),
    ]

    results = search_module.semantic_search(
        db=db,
        user_id=99,
        query="Explain machine-learning.pdf",
        top_k=5,
        similarity_threshold=0.55,
    )

    assert len(results) == 2
    assert results[0]["chunk_id"] == 101
    assert results[1]["chunk_id"] == 102
    assert results[0]["document_name"] == "machine-learning.pdf"
    assert results[0]["similarity"] == pytest.approx(0.80)
    assert results[1]["similarity"] == pytest.approx(0.70)


def test_semantic_search_returns_empty_when_no_documents_match(
    monkeypatch,
):
    monkeypatch.setattr(
        search_module,
        "Document",
        FakeDocument,
    )

    monkeypatch.setattr(
        search_module,
        "DocumentChunk",
        FakeDocumentChunk,
    )

    monkeypatch.setattr(
        search_module,
        "generate_embedding",
        lambda query: [0.1, 0.2, 0.3],
    )

    db = MagicMock()

    db.query.side_effect = [
        FakeQuery([]),
        FakeQuery([]),
    ]

    results = search_module.semantic_search(
        db=db,
        user_id=99,
        query="unknown topic",
        top_k=5,
    )

    assert results == []
