
from app.services.agent.source_extractor import (
    _normalized_url,
    extract_sources,
    rank_web_sources,
)


def test_normalized_url_removes_tracking_parameters():
    url = "https://EXAMPLE.com/article/?utm_source=test&fbclid=123"

    assert _normalized_url(url) == "https://example.com/article"


def test_normalized_url_preserves_meaningful_query_parameters():
    url = "https://example.com/search?category=ai"

    assert _normalized_url(url) == "https://example.com/search?category=ai"


def test_rank_web_sources_prefers_extracted_articles():
    results = [
        {
            "url": "https://example.com/snippet",
            "title": "Machine Learning",
            "snippet": "Machine learning overview.",
            "content": "Short content",
            "extraction_status": "failed",
        },
        {
            "url": "https://example.com/article",
            "title": "Machine Learning Fundamentals",
            "snippet": "Programming and machine learning.",
            "content": "Machine learning article content. " * 10,
            "extraction_status": "success",
        },
    ]

    ranked = rank_web_sources("machine learning", results)

    assert ranked[0]["url"] == "https://example.com/article"


def test_rank_web_sources_removes_duplicate_urls():
    results = [
        {
            "url": "https://example.com/article?utm_source=google",
            "title": "First result",
            "snippet": "Machine learning article.",
        },
        {
            "url": "https://example.com/article",
            "title": "Duplicate result",
            "snippet": "Machine learning article.",
        },
    ]

    ranked = rank_web_sources("machine learning", results)

    assert len(ranked) == 1


def test_rank_web_sources_prefers_extracted_duplicate():
    results = [
        {
            "url": "https://example.com/article",
            "title": "Machine learning",
            "snippet": "Machine learning summary.",
            "content": "Short content",
            "extraction_status": "failed",
        },
        {
            "url": "https://example.com/article?utm_source=test",
            "title": "Machine learning fundamentals",
            "snippet": "Machine learning programming.",
            "content": "Detailed machine learning article. " * 10,
            "extraction_status": "success",
        },
    ]

    ranked = rank_web_sources("machine learning", results)

    assert len(ranked) == 1
    assert ranked[0]["extraction_status"] == "success"


def test_rank_web_sources_respects_limit():
    results = [
        {
            "url": f"https://example.com/article{i}",
            "title": "Machine learning",
            "snippet": "Machine learning article.",
        }
        for i in range(8)
    ]

    ranked = rank_web_sources("machine learning", results, limit=3)

    assert len(ranked) == 3


def test_rank_web_sources_ignores_invalid_results():
    results = [
        None,
        "invalid",
        {},
        {
            "url": "https://example.com/article",
            "title": "Machine learning",
            "snippet": "Machine learning article.",
        },
    ]

    ranked = rank_web_sources("machine learning", results)

    assert len(ranked) == 1


def test_rank_web_sources_returns_empty_for_invalid_input():
    assert rank_web_sources("machine learning", [], limit=5) == []
    assert rank_web_sources("machine learning", [], limit=0) == []
    assert rank_web_sources("machine learning", None, limit=5) == []


def test_extract_sources_deduplicates_company_chunks():
    tool_results = [
        {
            "tool": "company_search",
            "result": [
                {
                    "document_id": 1,
                    "document_name": "guide.pdf",
                    "chunk_id": 10,
                    "chunk_index": 0,
                    "similarity": 0.91,
                    "content": "Company document content.",
                },
                {
                    "document_id": 1,
                    "document_name": "guide.pdf",
                    "chunk_id": 10,
                    "chunk_index": 0,
                    "similarity": 0.91,
                    "content": "Duplicate company content.",
                },
            ],
        }
    ]

    sources = extract_sources(tool_results)

    assert len(sources["company_sources"]) == 1
    assert sources["company_sources"][0]["chunk_id"] == 10


def test_extract_sources_limits_company_content_to_600_characters():
    tool_results = [
        {
            "tool": "company_search",
            "result": [
                {
                    "document_id": 1,
                    "document_name": "guide.pdf",
                    "chunk_id": 11,
                    "chunk_index": 0,
                    "similarity": 0.90,
                    "content": "A" * 1000,
                }
            ],
        }
    ]

    sources = extract_sources(tool_results)

    assert len(sources["company_sources"][0]["content"]) == 600


def test_extract_sources_identifies_extracted_web_articles():
    tool_results = [
        {
            "tool": "web_search",
            "result": [
                {
                    "title": "Machine Learning Guide",
                    "url": "https://example.com/ml",
                    "snippet": "Machine learning guide.",
                    "content": "Detailed machine learning article. " * 10,
                    "published_date": "2026-12-19",
                    "extraction_status": "success",
                }
            ],
        }
    ]

    sources = extract_sources(tool_results, question="machine learning")

    assert len(sources["web_sources"]) == 1
    assert sources["web_sources"][0]["evidence_type"] == "extracted_article"
    assert sources["web_sources"][0]["published_date"] == "2026-12-19"


def test_extract_sources_identifies_search_snippets():
    tool_results = [
        {
            "tool": "web_search",
            "result": [
                {
                    "title": "Machine Learning Guide",
                    "url": "https://example.com/ml",
                    "snippet": "Machine learning guide.",
                    "content": "Short content",
                    "extraction_status": "failed",
                }
            ],
        }
    ]

    sources = extract_sources(tool_results, question="machine learning")

    assert len(sources["web_sources"]) == 1
    assert sources["web_sources"][0]["evidence_type"] == "search_snippet"


def test_extract_sources_ignores_invalid_tool_results():
    sources = extract_sources(
        [
            None,
            "invalid",
            {"tool": "company_search", "result": "invalid"},
            {"tool": "web_search", "result": None},
        ]
    )

    assert sources == {
        "company_sources": [],
        "web_sources": [],
    }


def test_extract_sources_returns_both_source_types():
    tool_results = [
        {
            "tool": "company_search",
            "result": [
                {
                    "document_id": 1,
                    "document_name": "guide.pdf",
                    "chunk_id": 20,
                    "chunk_index": 0,
                    "similarity": 0.95,
                    "content": "Company document content.",
                }
            ],
        },
        {
            "tool": "web_search",
            "result": [
                {
                    "title": "AI article",
                    "url": "https://example.com/ai",
                    "snippet": "AI article snippet.",
                    "extraction_status": "failed",
                }
            ],
        },
    ]

    sources = extract_sources(tool_results, question="AI article")

    assert len(sources["company_sources"]) == 1
    assert len(sources["web_sources"]) == 1
