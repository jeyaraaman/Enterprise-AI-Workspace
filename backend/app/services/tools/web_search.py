
from app.services.web_search_service import web_search
from app.services.webpage_extraction_service import extract_webpage


def search_web(
    query: str,
    max_results: int = 5,
) -> list[dict]:
    """
    Search the internet and temporarily enrich results
    with extracted webpage content.

    Extracted content is returned in memory for AI research.
    It is not written to files or the database here.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(max_results, int) or not 1 <= max_results <= 10:
        raise ValueError(
            "max_results must be between 1 and 10."
        )

    # Step 1: Search the web.
    search_results = web_search(
        query=query.strip(),
        max_results=max_results,
    )

    enriched_results = []

    # Step 2: Extract each webpage independently.
    for result in search_results:

        if not isinstance(result, dict):
            continue

        url = (result.get("url") or "").strip()

        if not url:
            continue

        # Preserve search information even if extraction fails.
        enriched_result = {
            "title": result.get("title", ""),
            "url": url,
            "snippet": result.get("snippet", ""),
            "content": "",
            "published_date": None,
            "extraction_status": "failed",
        }

        try:
            webpage = extract_webpage(url)

            if not isinstance(webpage, dict):
                enriched_results.append(enriched_result)
                continue

            status = webpage.get("status")

            if status == "success":

                content = (
                    webpage.get("content") or ""
                ).strip()

                if content:
                    enriched_result.update({
                        "title": (
                            webpage.get("title")
                            or result.get("title", "")
                        ),
                        "url": webpage.get("url") or url,
                        "content": content,
                        "published_date": webpage.get(
                            "published_date"
                        ),
                        "extraction_status": "success",
                    })
                else:
                    enriched_result["extraction_status"] = "empty"

            elif status == "empty":

                enriched_result.update({
                    "url": webpage.get("url") or url,
                    "published_date": webpage.get(
                        "published_date"
                    ),
                    "extraction_status": "empty",
                })

        except Exception:
            # One failed website must not stop other websites.
            enriched_result["extraction_status"] = "failed"

        enriched_results.append(enriched_result)

    return enriched_results
