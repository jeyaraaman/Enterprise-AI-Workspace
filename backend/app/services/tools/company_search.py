
from app.services.semantic_search import semantic_search


def search_company_documents(
    db,
    user_id: int,
    query: str,
    top_k: int = 5,
    similarity_threshold: float = 0.55,
    diversify_documents: bool = False,
) -> list[dict]:
    """
    Search the current user's uploaded company documents.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    results = semantic_search(
        db=db,
        user_id=user_id,
        query=query,
        top_k=top_k,
        similarity_threshold=similarity_threshold,
        diversify_documents=diversify_documents,
    )

    return [
        {
            "document_id": result["document_id"],
            "document_name": result["document_name"],
            "chunk_id": result["chunk_id"],
            "chunk_index": result["chunk_index"],
            "similarity": result["similarity"],
            "content": result["content"],
        }
        for result in results
    ]
