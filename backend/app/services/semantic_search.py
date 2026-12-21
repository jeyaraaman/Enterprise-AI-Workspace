
import hashlib
import re
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding_service import generate_embedding


def _content_hash(content: str) -> str:
    """
    Generate a stable hash after normalizing whitespace.
    """
    normalized_content = re.sub(
        r"\s+",
        " ",
        content,
    ).strip().casefold()

    return hashlib.sha256(
        normalized_content.encode("utf-8")
    ).hexdigest()


def _deduplicate_content(
    results: list[dict],
) -> list[dict]:
    """
    Remove exact duplicate content across documents.

    Keep the result with the highest similarity.
    If similarities are equal, preserve the first result.
    Source metadata is retained from the selected result.
    """

    unique_results = {}

    for result in results:
        content_hash = _content_hash(result["content"])

        existing = unique_results.get(content_hash)

        if (
            existing is None
            or result["similarity"] > existing["similarity"]
        ):
            unique_results[content_hash] = result

    return list(unique_results.values())


def _select_diverse_results(
    results: list[dict],
    top_k: int,
) -> list[dict]:
    """
    Remove exact duplicate content, then select results
    in rounds across different documents.

    The first round selects the best available result
    from each document. Later rounds select additional
    chunks from those documents.
    """

    unique_results = _deduplicate_content(results)

    grouped_results = defaultdict(list)

    for result in unique_results:
        grouped_results[result["document_id"]].append(result)

    selected = []

    while len(selected) < top_k:
        added_in_round = False

        for document_results in grouped_results.values():
            if document_results:
                selected.append(document_results.pop(0))
                added_in_round = True

                if len(selected) >= top_k:
                    break

        if not added_in_round:
            break

    return selected


def semantic_search(
    db: Session,
    user_id: int,
    query: str,
    top_k: int = 5,
    similarity_threshold: float = 0.55,
    diversify_documents: bool = False,
) -> list[dict]:

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20.")

    if not 0.0 <= similarity_threshold <= 1.0:
        raise ValueError(
            "similarity_threshold must be between 0 and 1."
        )

    query_embedding = generate_embedding(query)
    normalized_query = query.casefold()

    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    )

    search_results = []
    seen_chunk_ids = set()

    candidate_limit = (
        min(top_k * 4, 100)
        if diversify_documents
        else top_k
    )

    # 1. Find documents whose exact filename appears in the query.
    user_documents = (
        db.query(Document)
        .filter(Document.owner_id == user_id)
        .all()
    )

    matching_document_ids = [
        document.id
        for document in user_documents
        if document.original_filename
        and document.original_filename.casefold() in normalized_query
    ]

    # 2. Retrieve exact filename matches first.
    if matching_document_ids:
        exact_results = (
            db.query(
                DocumentChunk,
                Document,
                distance.label("distance"),
            )
            .join(
                Document,
                Document.id == DocumentChunk.document_id,
            )
            .filter(
                Document.owner_id == user_id,
                Document.id.in_(matching_document_ids),
                DocumentChunk.embedding.is_not(None),
            )
            .order_by(distance)
            .limit(candidate_limit)
            .all()
        )

        for chunk, document, chunk_distance in exact_results:
            similarity = 1.0 - float(chunk_distance)

            search_results.append(
                {
                    "document_id": document.id,
                    "document_name": document.original_filename,
                    "chunk_id": chunk.id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "similarity": similarity,
                }
            )

            seen_chunk_ids.add(chunk.id)

    # 3. Perform normal semantic search.
    semantic_results = (
        db.query(
            DocumentChunk,
            Document,
            distance.label("distance"),
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id,
        )
        .filter(
            Document.owner_id == user_id,
            DocumentChunk.embedding.is_not(None),
            distance <= (1.0 - similarity_threshold),
        )
        .order_by(distance)
        .limit(candidate_limit)
        .all()
    )

    # 4. Add semantic results without duplicating chunk IDs.
    for chunk, document, chunk_distance in semantic_results:
        if chunk.id in seen_chunk_ids:
            continue

        similarity = 1.0 - float(chunk_distance)

        search_results.append(
            {
                "document_id": document.id,
                "document_name": document.original_filename,
                "chunk_id": chunk.id,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "similarity": similarity,
            }
        )

        seen_chunk_ids.add(chunk.id)

    # 5. Optionally deduplicate content and diversify documents.
    if diversify_documents:
        return _select_diverse_results(
            results=search_results,
            top_k=top_k,
        )

    return search_results[:top_k]
