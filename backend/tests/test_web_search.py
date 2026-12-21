
from unittest.mock import patch

import pytest

from app.services.tools.web_search import search_web


def test_search_web_rejects_empty_query():
    with pytest.raises(ValueError, match="Search query cannot be empty"):
        search_web("")


def test_search_web_rejects_whitespace_query():
    with pytest.raises(ValueError, match="Search query cannot be empty"):
        search_web("   ")


@pytest.mark.parametrize("max_results", [0, -1, 11, 1.5, "5"])
def test_search_web_rejects_invalid_max_results(max_results):
    with pytest.raises(ValueError, match="max_results must be between 1 and 10"):
        search_web("machine learning", max_results=max_results)


def test_search_web_strips_query_and_forwards_parameters():
    with patch(
        "app.services.tools.web_search.web_search",
        return_value=[],
    ) as mocked_search:

        result = search_web("  machine learning  ", max_results=3)

    mocked_search.assert_called_once_with(
        query="machine learning",
        max_results=3,
    )
    assert result == []


def test_search_web_extracts_successful_webpage():
    search_results = [
        {
            "title": "Original title",
            "url": "https://example.com/article",
            "snippet": "Search result summary",
        }
    ]

    webpage = {
        "status": "success",
        "title": "Extracted article title",
        "url": "https://example.com/article",
        "content": "Detailed article content.",
        "published_date": "2026-12-19",
    }

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            return_value=webpage,
        ) as mocked_extract,
    ):
        results = search_web("machine learning")

    mocked_extract.assert_called_once_with(
        "https://example.com/article"
    )

    assert len(results) == 1
    assert results[0]["title"] == "Extracted article title"
    assert results[0]["content"] == "Detailed article content."
    assert results[0]["published_date"] == "2026-12-19"
    assert results[0]["extraction_status"] == "success"


def test_search_web_preserves_search_data_when_extraction_fails():
    search_results = [
        {
            "title": "Original title",
            "url": "https://example.com/article",
            "snippet": "Original search snippet",
        }
    ]

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            side_effect=Exception("Website unavailable"),
        ),
    ):
        results = search_web("machine learning")

    assert len(results) == 1
    assert results[0]["title"] == "Original title"
    assert results[0]["snippet"] == "Original search snippet"
    assert results[0]["content"] == ""
    assert results[0]["extraction_status"] == "failed"


def test_search_web_handles_empty_extracted_content():
    search_results = [
        {
            "title": "Original title",
            "url": "https://example.com/article",
            "snippet": "Search snippet",
        }
    ]

    webpage = {
        "status": "success",
        "content": "   ",
    }

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            return_value=webpage,
        ),
    ):
        results = search_web("machine learning")

    assert len(results) == 1
    assert results[0]["content"] == ""
    assert results[0]["extraction_status"] == "empty"


def test_search_web_handles_empty_extraction_status():
    search_results = [
        {
            "title": "Original title",
            "url": "https://example.com/article",
            "snippet": "Search snippet",
        }
    ]

    webpage = {
        "status": "empty",
        "url": "https://example.com/article",
        "published_date": "2026-12-19",
    }

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            return_value=webpage,
        ),
    ):
        results = search_web("machine learning")

    assert len(results) == 1
    assert results[0]["extraction_status"] == "empty"
    assert results[0]["published_date"] == "2026-12-19"


def test_search_web_skips_results_without_urls():
    search_results = [
        {"title": "Missing URL", "snippet": "No URL available"},
        None,
        "invalid result",
        {
            "title": "Valid result",
            "url": "https://example.com/article",
            "snippet": "Valid snippet",
        },
    ]

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            return_value={
                "status": "failed",
            },
        ) as mocked_extract,
    ):
        results = search_web("machine learning")

    mocked_extract.assert_called_once_with(
        "https://example.com/article"
    )

    assert len(results) == 1
    assert results[0]["title"] == "Valid result"


def test_search_web_continues_after_one_extraction_failure():
    search_results = [
        {
            "title": "First article",
            "url": "https://example.com/first",
            "snippet": "First snippet",
        },
        {
            "title": "Second article",
            "url": "https://example.com/second",
            "snippet": "Second snippet",
        },
    ]

    def mock_extract(url):
        if url.endswith("/first"):
            raise Exception("Extraction failed")

        return {
            "status": "success",
            "title": "Second extracted article",
            "content": "Second article full content.",
        }

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            side_effect=mock_extract,
        ),
    ):
        results = search_web("machine learning")

    assert len(results) == 2
    assert results[0]["extraction_status"] == "failed"
    assert results[1]["extraction_status"] == "success"
    assert results[1]["content"] == "Second article full content."


def test_search_web_handles_non_dictionary_extraction_result():
    search_results = [
        {
            "title": "Original title",
            "url": "https://example.com/article",
            "snippet": "Search snippet",
        }
    ]

    with (
        patch(
            "app.services.tools.web_search.web_search",
            return_value=search_results,
        ),
        patch(
            "app.services.tools.web_search.extract_webpage",
            return_value=None,
        ),
    ):
        results = search_web("machine learning")

    assert len(results) == 1
    assert results[0]["title"] == "Original title"
    assert results[0]["extraction_status"] == "failed"
