import re
import time
from urllib.parse import urlparse, urldefrag

from ddgs import DDGS


BLOCKED_REDIRECT_DOMAINS = {
    "duckduckgo.com",
    "www.duckduckgo.com",
}

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "by", "for", "from",
    "how", "in", "into", "is", "of", "on", "or", "the", "to",
    "vs", "what", "when", "where", "which", "with",
}


def is_valid_result(
    title: str,
    url: str,
    snippet: str,
) -> bool:
    """Reject malformed or low-quality search results."""

    if not title or not url:
        return False

    if len(title) > 180:
        return False

    if len(snippet) > 1200:
        return False

    suspicious_phrases = [
        "top stories",
        "related articles",
        "more stories",
    ]

    title_lower = title.lower()

    if any(
        phrase in title_lower
        for phrase in suspicious_phrases
    ):
        return False

    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        return False

    if not parsed.hostname:
        return False

    if parsed.username or parsed.password:
        return False

    if parsed.hostname.lower() in BLOCKED_REDIRECT_DOMAINS:
        return False

    return True


def _tokenize(value: str) -> set[str]:
    """Return meaningful words for lightweight search-result ranking."""

    words = re.findall(r"[a-z0-9][a-z0-9+#.-]*", (value or "").lower())
    return {
        word for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def _rank_result(result: dict, query_terms: set[str]) -> tuple[int, int]:
    """
    Rank results using only their search title and snippet.

    Title matches receive more weight than snippet matches.
    The second tuple value preserves the search engine's original order.
    """

    title_terms = _tokenize(result.get("title", ""))
    snippet_terms = _tokenize(result.get("snippet", ""))

    title_matches = query_terms & title_terms
    snippet_matches = query_terms & snippet_terms

    score = (len(title_matches) * 3) + len(snippet_matches)

    # A small boost when the title itself contains a meaningful multi-word
    # query phrase. This does not privilege any particular publisher.
    normalized_title = " ".join((result.get("title") or "").lower().split())
    normalized_query = " ".join(result.get("_query", "").lower().split())
    if normalized_query and normalized_query in normalized_title:
        score += 5

    return score, -result.get("_search_order", 0)


def search_backend(
    query: str,
    backend: str,
    max_results: int,
) -> list[dict]:
    """Search using one selected DDGS backend and rank relevant results."""

    # Over-fetch so weak general pages do not occupy all requested slots.
    fetch_limit = min(max_results * 2, 10)

    results = DDGS().text(
        query,
        safesearch="moderate",
        max_results=fetch_limit,
        backend=backend,
    )

    cleaned_results = []
    seen_urls = set()

    for index, result in enumerate(results):
        title = (result.get("title") or "").strip()
        url = (result.get("href") or "").strip()
        snippet = (result.get("body") or "").strip()

        if not is_valid_result(title, url, snippet):
            continue

        normalized_url = urldefrag(url.rstrip("/").lower()).url

        if normalized_url in seen_urls:
            continue

        seen_urls.add(normalized_url)

        cleaned_results.append({
            "title": title,
            "url": url,
            "snippet": snippet,
            "_query": query,
            "_search_order": index,
        })

    query_terms = _tokenize(query)

    if query_terms:
        cleaned_results.sort(
            key=lambda item: _rank_result(item, query_terms),
            reverse=True,
        )

    # Remove internal ranking fields before returning results.
    return [
        {
            "title": item["title"],
            "url": item["url"],
            "snippet": item["snippet"],
        }
        for item in cleaned_results[:max_results]
    ]


def web_search(
    query: str,
    max_results: int = 5,
) -> list[dict]:
    """Search Yahoo first, then DuckDuckGo as fallback."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(max_results, int) or not 1 <= max_results <= 10:
        raise ValueError(
            "max_results must be between 1 and 10."
        )

    backends = ["yahoo", "duckduckgo"]
    errors = []

    for backend in backends:
        for attempt in range(2):
            try:
                results = search_backend(
                    query=query.strip(),
                    backend=backend,
                    max_results=max_results,
                )

                if results:
                    return results

                errors.append(
                    f"{backend}: no usable results"
                )
                break

            except Exception as error:
                errors.append(
                    f"{backend}: {type(error).__name__}: {error}"
                )

                if attempt == 0:
                    time.sleep(1)

    raise RuntimeError(
        "All web search backends failed. "
        + " | ".join(errors)
    )
