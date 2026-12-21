
from unittest.mock import MagicMock, patch
import socket

import httpx
import pytest

from app.services.webpage_extraction_service import (
    extract_webpage,
    validate_url as real_validate_url,
    MAX_RESPONSE_SIZE,
    MAX_REDIRECTS,
)


class FakeStreamResponse:
    def __init__(
        self,
        status_code=200,
        headers=None,
        chunks=None,
        url="https://example.com/article",
        error=None,
    ):
        self.status_code = status_code
        self.headers = headers or {
            "content-type": "text/html; charset=utf-8"
        }
        self.chunks = chunks or []
        self.url = url
        self.error = error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def raise_for_status(self):
        if self.error:
            raise self.error

        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "HTTP error",
                request=MagicMock(),
                response=MagicMock(status_code=self.status_code),
            )

    def iter_bytes(self):
        yield from self.chunks


class FakeHTTPClient:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requested_urls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def stream(self, method, url, headers):
        self.requested_urls.append(url)

        assert method == "GET"
        assert "User-Agent" in headers

        return next(self.responses)


def make_client(responses):
    return FakeHTTPClient(responses)


def test_extract_webpage_successful_download():
    html_content = b"""
    <html>
        <head>
            <title>Machine Learning Guide</title>
        </head>
        <body>
            <article>
                <h1>Machine Learning</h1>
                <p>Detailed article content.</p>
            </article>
        </body>
    </html>
    """

    response = FakeStreamResponse(chunks=[html_content])
    client = make_client([response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "success"
    assert result["title"] == "Machine Learning Guide"
    assert "Detailed article content." in result["content"]
    assert result["url"] == "https://example.com/article"
    assert result["extracted_at"]


def test_extract_webpage_follows_redirect():
    redirect = FakeStreamResponse(
        status_code=302,
        headers={"location": "/final"},
        url="https://example.com/article",
    )

    final_html = b"""
    <html>
        <head><title>Final Article</title></head>
        <body>
            <article>Redirected article content.</article>
        </body>
    </html>
    """

    final_response = FakeStreamResponse(
        chunks=[final_html],
        url="https://example.com/final",
    )

    client = make_client([redirect, final_response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "success"
    assert result["url"] == "https://example.com/final"
    assert result["title"] == "Final Article"
    assert len(client.requested_urls) == 2
    assert client.requested_urls[1] == "https://example.com/final"


def test_extract_webpage_validates_redirect_destination():
    redirect = FakeStreamResponse(
        status_code=302,
        headers={"location": "http://127.0.0.1/admin"},
    )

    client = make_client([redirect])

    def validate_redirect(url):
        if "127.0.0.1" in url:
            raise ValueError(
                "Private or non-public IP addresses are blocked."
            )
        return url

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=validate_redirect,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "Private or non-public IP" in result["error"]
    assert len(client.requested_urls) == 1


def test_extract_webpage_validates_redirect_to_private_hostname():
    redirect = FakeStreamResponse(
        status_code=302,
        headers={
            "location": "https://internal.example.com/admin"
        },
    )

    client = make_client([redirect])

    private_address = [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            ("192.168.1.10", 443),
        )
    ]

    def validate_redirect(url):
        if "internal.example.com" in url:
            with patch(
                "app.services.webpage_extraction_service.socket.getaddrinfo",
                return_value=private_address,
            ):
                return real_validate_url(url)

        return url

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=validate_redirect,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "private or non-public IP" in result["error"]
    assert len(client.requested_urls) == 1


def test_extract_webpage_rejects_redirect_without_location():
    redirect = FakeStreamResponse(
        status_code=302,
        headers={},
    )

    client = make_client([redirect])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "Redirect response has no location" in result["error"]


def test_extract_webpage_rejects_non_html_response():
    response = FakeStreamResponse(
        headers={"content-type": "application/pdf"},
        chunks=[b"%PDF-1.4"],
    )

    client = make_client([response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/document")

    assert result["status"] == "failed"
    assert "not an HTML webpage" in result["error"]


def test_extract_webpage_rejects_oversized_content_length():
    response = FakeStreamResponse(
        headers={
            "content-type": "text/html",
            "content-length": str(MAX_RESPONSE_SIZE + 1),
        },
    )

    client = make_client([response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "maximum allowed size" in result["error"]


def test_extract_webpage_rejects_oversized_stream():
    response = FakeStreamResponse(
        headers={"content-type": "text/html"},
        chunks=[b"A" * (MAX_RESPONSE_SIZE + 1)],
    )

    client = make_client([response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "maximum allowed size" in result["error"]


def test_extract_webpage_handles_http_error():
    response = FakeStreamResponse(status_code=500)
    client = make_client([response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "HTTP error" in result["error"]


def test_extract_webpage_handles_request_timeout():
    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            side_effect=httpx.TimeoutException("Request timed out"),
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "Request timed out" in result["error"]


def test_extract_webpage_rejects_too_many_redirects():
    redirects = [
        FakeStreamResponse(
            status_code=302,
            headers={"location": f"/redirect{i + 1}"},
        )
        for i in range(MAX_REDIRECTS + 1)
    ]

    client = make_client(redirects)

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/article")

    assert result["status"] == "failed"
    assert "Too many redirects" in result["error"]
    assert len(client.requested_urls) == MAX_REDIRECTS + 1


def test_extract_webpage_returns_empty_when_no_readable_content():
    empty_html = b"""
    <html>
        <head><title>Empty Page</title></head>
        <body>
            <script>some_script()</script>
            <style>.hidden { display: none; }</style>
        </body>
    </html>
    """

    response = FakeStreamResponse(chunks=[empty_html])
    client = make_client([response])

    with (
        patch(
            "app.services.webpage_extraction_service.validate_url",
            side_effect=lambda url: url,
        ),
        patch(
            "app.services.webpage_extraction_service.httpx.Client",
            return_value=client,
        ),
    ):
        result = extract_webpage("https://example.com/empty")

    assert result["status"] == "empty"
    assert result["title"] == "Empty Page"
    assert result["content"] == ""
