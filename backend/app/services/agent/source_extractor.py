import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


_STOP_WORDS = {
    "the", "and", "for", "that", "with", "from", "this", "what",
    "when", "where", "which", "will", "would", "could", "should",
    "about", "into", "their", "there", "have", "has", "been", "being",
    "are", "was", "were", "how", "why", "who", "can", "does", "did",
    "its", "than", "then", "also", "such", "more", "most", "some",
    "many", "each", "other", "across", "between", "explain", "compare",
    "research", "discussed", "latest", "developments", "major", "important",
    "provide", "sources", "source", "findings", "please", "using", "based",
}

_TRACKING_PARAMS = {
    "fbclid", "gclid", "dclid", "msclkid", "ref", "source",
}


def _normalized_url(url: str) -> str:
    """Normalize URLs for duplicate detection without changing displayed URLs."""
    try:
        parsed = urlsplit(url.strip())
        hostname = (parsed.hostname or "").lower()
        if not hostname:
            return url.strip().rstrip("/").lower()

        port = parsed.port
        netloc = hostname if port is None else f"{hostname}:{port}"
        path = parsed.path.rstrip("/") or "/"
        query_items = []
        for key, value in parse_qsl(parsed.query, keep_blank_values=True):
            key_lower = key.lower()
            if key_lower.startswith("utm_") or key_lower in _TRACKING_PARAMS:
                continue
            query_items.append((key, value))
        query = urlencode(sorted(query_items))
        return urlunsplit((parsed.scheme.lower(), netloc, path, query, ""))
    except (TypeError, ValueError):
        return url.strip().rstrip("/").lower()


def _tokens(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-zA-Z0-9]{3,}", (value or "").lower())
        if token not in _STOP_WORDS
    }



def rank_web_sources(
    question: str,
    results: list[dict],
    limit: int = 5,
) -> list[dict]:
    """Deduplicate and rank web results, preferring extracted pages.

    Extraction quality is the primary tier. Relevance determines ordering
    within each tier. Original order is retained for equal scores.
    """
    if not isinstance(results, list) or limit < 1:
        return []

    query_terms = _tokens(question)
    ranked = []

    for original_index, result in enumerate(results):
        if not isinstance(result, dict):
            continue

        url = (result.get("url") or "").strip()
        if not url:
            continue

        title = str(result.get("title") or "")
        snippet = str(result.get("snippet") or "")
        content = str(result.get("content") or "")
        extraction_status = result.get("extraction_status", "failed")

        if not content.strip() and not snippet.strip():
            continue

        extracted = (
            len(content.strip()) >= 50
            and extraction_status == "success"
        )

        title_overlap = len(query_terms & _tokens(title))
        snippet_overlap = len(query_terms & _tokens(snippet))
        content_overlap = len(query_terms & _tokens(content[:12000]))

        relevance_score = (
            title_overlap * 6
            + snippet_overlap * 3
            + content_overlap
        )

        combined_text = f"{title} {snippet}".lower()

        if question.strip() and question.strip().lower() in combined_text:
            relevance_score += 8

        quality_tier = 1 if extracted else 0

        ranked.append(
            (
                quality_tier,
                relevance_score,
                -original_index,
                result,
            )
        )

    ranked.sort(
        key=lambda item: (item[0], item[1], item[2]),
        reverse=True,
    )

    # Deduplicate after ranking so the highest-quality result wins.
    unique_results = []
    seen_urls = set()

    for _, _, _, result in ranked:
        url = (result.get("url") or "").strip()
        normalized_url = _normalized_url(url)

        if normalized_url in seen_urls:
            continue

        seen_urls.add(normalized_url)
        unique_results.append(result)

        if len(unique_results) >= limit:
            break

    return unique_results



def extract_sources(tool_results: list[dict], question: str = "") -> dict:
    """Extract company sources and the same five ranked web sources used by the answer."""

    company_sources = []
    all_web_results = []
    seen_company_chunks = set()

    for item in tool_results:
        if not isinstance(item, dict):
            continue

        tool_name = item.get("tool")
        results = item.get("result", [])
        if not isinstance(results, list):
            continue

        if tool_name == "company_search":
            for result in results:
                if not isinstance(result, dict):
                    continue

                chunk_id = result.get("chunk_id")
                if chunk_id in seen_company_chunks:
                    continue
                seen_company_chunks.add(chunk_id)

                content = (result.get("content") or "").strip()
                company_sources.append({
                    "document_id": result.get("document_id"),
                    "document_name": result.get("document_name", ""),
                    "chunk_id": chunk_id,
                    "chunk_index": result.get("chunk_index"),
                    "similarity": result.get("similarity"),
                    "content": content[:600],
                })

        elif tool_name == "web_search":
            all_web_results.extend(
                result for result in results if isinstance(result, dict)
            )

    web_sources = []
    for result in rank_web_sources(question, all_web_results, limit=5):
        url = (result.get("url") or "").strip()
        content = (result.get("content") or "").strip()
        snippet = (result.get("snippet") or "").strip()
        extraction_status = result.get("extraction_status", "failed")

        if len(content) >= 50 and extraction_status == "success":
            evidence_type = "extracted_article"
        else:
            evidence_type = "search_snippet"

        if not content and not snippet:
            continue

        web_sources.append({
            "title": result.get("title", ""),
            "url": url,
            "snippet": snippet,
            "published_date": result.get("published_date"),
            "extraction_status": extraction_status,
            "evidence_type": evidence_type,
        })

    return {
        "company_sources": company_sources,
        "web_sources": web_sources,
    }
