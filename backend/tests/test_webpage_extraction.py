
from unittest.mock import patch
import socket

import pytest
from lxml import html

from app.services.webpage_extraction_service import (
    validate_url,
    extract_page_metadata,
    extract_readable_text,
    MAX_EXTRACTED_TEXT,
)


# ============================================================
# URL VALIDATION TESTS
# ============================================================

def test_validate_url_accepts_public_ip():
    url = "https://8.8.8.8/article"
    assert validate_url(url) == url


def test_validate_url_rejects_empty_url():
    with pytest.raises(ValueError, match="URL cannot be empty"):
        validate_url("")


def test_validate_url_rejects_non_string_url():
    with pytest.raises(ValueError, match="URL cannot be empty"):
        validate_url(None)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com",
        "file:///etc/passwd",
        "javascript:alert(1)",
    ],
)
def test_validate_url_rejects_unsupported_schemes(url):
    with pytest.raises(ValueError, match="Only HTTP and HTTPS"):
        validate_url(url)


def test_validate_url_rejects_missing_hostname():
    with pytest.raises(ValueError, match="hostname"):
        validate_url("https://")


def test_validate_url_rejects_credentials():
    with pytest.raises(ValueError, match="credentials"):
        validate_url("https://user:password@example.com")


@pytest.mark.parametrize(
    "hostname",
    [
        "localhost",
        "localhost.localdomain",
        "metadata.google.internal",
    ],
)
def test_validate_url_rejects_blocked_hostnames(hostname):
    with pytest.raises(ValueError, match="Local and metadata hosts"):
        validate_url(f"https://{hostname}/")


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "10.0.0.1",
        "192.168.1.1",
        "172.16.0.1",
        "169.254.169.254",
    ],
)
def test_validate_url_rejects_private_ip_addresses(ip):
    with pytest.raises(ValueError, match="Private or non-public"):
        validate_url(f"http://{ip}/")


@pytest.mark.parametrize(
    "ip",
    [
        "::1",
        "fc00::1",
        "fe80::1",
    ],
)
def test_validate_url_rejects_private_ipv6_addresses(ip):
    with pytest.raises(ValueError, match="Private or non-public"):
        validate_url(f"http://[{ip}]/")


def test_validate_url_rejects_hostname_resolving_to_private_ip():
    private_address = [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            ("192.168.1.10", 443),
        )
    ]

    with patch(
        "app.services.webpage_extraction_service.socket.getaddrinfo",
        return_value=private_address,
    ):
        with pytest.raises(
            ValueError,
            match="private or non-public IP",
        ):
            validate_url("https://internal.example.com")


def test_validate_url_rejects_mixed_public_and_private_dns():
    mixed_addresses = [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            ("8.8.8.8", 443),
        ),
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            ("192.168.1.10", 443),
        ),
    ]

    with patch(
        "app.services.webpage_extraction_service.socket.getaddrinfo",
        return_value=mixed_addresses,
    ):
        with pytest.raises(
            ValueError,
            match="private or non-public IP",
        ):
            validate_url("https://mixed.example.com")


def test_validate_url_rejects_unresolvable_hostname():
    with patch(
        "app.services.webpage_extraction_service.socket.getaddrinfo",
        side_effect=socket.gaierror("DNS failure"),
    ):
        with pytest.raises(
            ValueError,
            match="Unable to resolve",
        ):
            validate_url("https://unknown.example.com")


def test_validate_url_accepts_public_hostname():
    public_address = [
        (
            socket.AF_INET,
            socket.SOCK_STREAM,
            socket.IPPROTO_TCP,
            "",
            ("8.8.8.8", 443),
        )
    ]

    with patch(
        "app.services.webpage_extraction_service.socket.getaddrinfo",
        return_value=public_address,
    ):
        url = "https://example.com/article"
        assert validate_url(url) == url


# ============================================================
# METADATA EXTRACTION TESTS
# ============================================================

def test_extract_page_metadata_reads_title_and_publication_date():
    document = html.fromstring(
        """
        <html>
            <head>
                <title>Machine Learning Guide</title>
                <meta
                    property="article:published_time"
                    content="2026-12-19"
                />
            </head>
            <body>
                <p>Article content.</p>
            </body>
        </html>
        """
    )

    metadata = extract_page_metadata(document)

    assert metadata["title"] == "Machine Learning Guide"
    assert metadata["published_date"] == "2026-12-19"


def test_extract_page_metadata_supports_time_datetime():
    document = html.fromstring(
        """
        <html>
            <head>
                <title>Test Article</title>
            </head>
            <body>
                <time datetime="2026-12-20">December 20</time>
            </body>
        </html>
        """
    )

    metadata = extract_page_metadata(document)

    assert metadata["published_date"] == "2026-12-20"


def test_extract_page_metadata_handles_missing_metadata():
    document = html.fromstring(
        """
        <html>
            <head></head>
            <body><p>Article</p></body>
        </html>
        """
    )

    metadata = extract_page_metadata(document)

    assert metadata == {
        "title": "",
        "published_date": None,
    }


# ============================================================
# READABLE TEXT EXTRACTION TESTS
# ============================================================

def test_extract_readable_text_prefers_main_article():
    document = html.fromstring(
        """
        <html>
            <body>
                <nav>Navigation content</nav>
                <main>
                    <h1>Machine Learning</h1>
                    <p>Article introduction.</p>
                </main>
                <footer>Footer content</footer>
            </body>
        </html>
        """
    )

    content = extract_readable_text(document)

    assert "Machine Learning" in content
    assert "Article introduction." in content
    assert "Navigation content" not in content
    assert "Footer content" not in content


def test_extract_readable_text_removes_irrelevant_elements():
    document = html.fromstring(
        """
        <html>
            <body>
                <script>secret_script()</script>
                <style>.hidden { display: none; }</style>
                <header>Header content</header>
                <aside>Sidebar content</aside>
                <form>Form content</form>
                <button>Click here</button>
                <article>
                    <p>Useful article content.</p>
                </article>
            </body>
        </html>
        """
    )

    content = extract_readable_text(document)

    assert "Useful article content." in content
    assert "secret_script" not in content
    assert "Sidebar content" not in content
    assert "Form content" not in content
    assert "Click here" not in content


def test_extract_readable_text_uses_body_when_no_article_exists():
    document = html.fromstring(
        """
        <html>
            <body>
                <h1>General webpage</h1>
                <p>Readable body content.</p>
            </body>
        </html>
        """
    )

    content = extract_readable_text(document)

    assert "General webpage" in content
    assert "Readable body content." in content


def test_extract_readable_text_returns_empty_without_body():
    document = html.fromstring(
        "<html><head><title>Test</title></head></html>"
    )

    assert extract_readable_text(document) == ""


def test_extract_readable_text_respects_maximum_text_length():
    document = html.fromstring(
        f"""
        <html>
            <body>
                <article>
                    {'A' * (MAX_EXTRACTED_TEXT + 1000)}
                </article>
            </body>
        </html>
        """
    )

    content = extract_readable_text(document)

    assert len(content) == MAX_EXTRACTED_TEXT
