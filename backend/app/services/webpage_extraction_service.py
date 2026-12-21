
import ipaddress
import socket
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import httpx
from lxml import html


# Configuration
REQUEST_TIMEOUT = 12
MAX_RESPONSE_SIZE = 1_000_000  # 1 MB
MAX_REDIRECTS = 5
MAX_EXTRACTED_TEXT = 12_000

USER_AGENT = (
    "Mozilla/5.0 (compatible; EnterpriseAIWorkspace/1.0)"
)

REDIRECT_CODES = {301, 302, 303, 307, 308}

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
}


def validate_url(url: str) -> str:
    """Validate a URL and reject unsafe destinations."""

    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty.")

    parsed = urlparse(url.strip())

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise ValueError("URL must contain a hostname.")

    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")

    hostname = parsed.hostname.lower().rstrip(".")

    if hostname in BLOCKED_HOSTNAMES:
        raise ValueError("Local and metadata hosts are blocked.")

    # Reject local and private IP addresses.
    try:
        ip = ipaddress.ip_address(hostname)

        if not ip.is_global:
            raise ValueError("Private or non-public IP addresses are blocked.")

    except ValueError as error:
        if "blocked" in str(error).lower():
            raise

        # Hostname is not an IP address. Resolve it below.
        try:
            addresses = socket.getaddrinfo(
                hostname,
                parsed.port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )

            if not addresses:
                raise ValueError("Hostname could not be resolved.")

            for address in addresses:
                resolved_ip = ipaddress.ip_address(
                    address[4][0]
                )

                if not resolved_ip.is_global:
                    raise ValueError(
                        "Hostname resolves to a private or non-public IP."
                    )

        except socket.gaierror as dns_error:
            raise ValueError(
                "Unable to resolve the destination hostname."
            ) from dns_error

    return url.strip()


def extract_page_metadata(document) -> dict:
    """Extract title and publication date metadata."""

    title = ""

    title_nodes = document.xpath("//title/text()")

    if title_nodes:
        title = title_nodes[0].strip()

    publication_date = None

    date_selectors = [
        "//meta[@property='article:published_time']/@content",
        "//meta[@name='article:published_time']/@content",
        "//meta[@name='date']/@content",
        "//meta[@name='pubdate']/@content",
        "//meta[@itemprop='datePublished']/@content",
        "//time[@datetime]/@datetime",
    ]

    for selector in date_selectors:
        values = document.xpath(selector)

        if values:
            publication_date = values[0].strip()
            break

    return {
        "title": title,
        "published_date": publication_date,
    }


def extract_readable_text(document) -> str:
    """Remove irrelevant HTML elements and extract readable text."""

    for element in document.xpath(
        "//script | //style | //noscript | //svg | "
        "//nav | //footer | //header | //aside | "
        "//form | //iframe | //button"
    ):
        parent = element.getparent()

        if parent is not None:
            parent.remove(element)

    # Prefer the main article content.
    article_nodes = document.xpath(
        "//article | //main | //*[@role='main']"
    )

    if article_nodes:
        text_parts = []

        for node in article_nodes:
            text = " ".join(
                part.strip()
                for part in node.xpath(".//text()")
                if part.strip()
            )

            if text:
                text_parts.append(text)

        content = "\n\n".join(text_parts)

    else:
        body_nodes = document.xpath("//body")

        if not body_nodes:
            return ""

        content = " ".join(
            part.strip()
            for part in body_nodes[0].xpath(".//text()")
            if part.strip()
        )

    return content[:MAX_EXTRACTED_TEXT]


def extract_webpage(url: str) -> dict:
    """
    Safely download a webpage and extract readable content.

    Returns article metadata and extracted text.
    """

    current_url = validate_url(url)

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
    }

    try:
        with httpx.Client(
            timeout=REQUEST_TIMEOUT,
            follow_redirects=False,
            trust_env=False,
        ) as client:

            response = None

            for _ in range(MAX_REDIRECTS + 1):

                # Validate every redirect destination.
                current_url = validate_url(current_url)

                with client.stream(
                    "GET",
                    current_url,
                    headers=headers,
                ) as streamed_response:

                    if streamed_response.status_code in REDIRECT_CODES:

                        location = streamed_response.headers.get(
                            "location"
                        )

                        if not location:
                            raise ValueError(
                                "Redirect response has no location."
                            )

                        current_url = urljoin(
                            current_url,
                            location,
                        )

                        continue

                    streamed_response.raise_for_status()

                    content_type = (
                        streamed_response.headers.get(
                            "content-type", ""
                        ).lower()
                    )

                    if (
                        "text/html" not in content_type
                        and "application/xhtml+xml" not in content_type
                    ):
                        raise ValueError(
                            "The destination is not an HTML webpage."
                        )

                    content_length = streamed_response.headers.get(
                        "content-length"
                    )

                    if (
                        content_length
                        and int(content_length) > MAX_RESPONSE_SIZE
                    ):
                        raise ValueError(
                            "Webpage exceeds the maximum allowed size."
                        )

                    chunks = []
                    total_size = 0

                    for chunk in streamed_response.iter_bytes():

                        total_size += len(chunk)

                        if total_size > MAX_RESPONSE_SIZE:
                            raise ValueError(
                                "Webpage exceeds the maximum allowed size."
                            )

                        chunks.append(chunk)

                    response = b"".join(chunks)

                    final_url = str(streamed_response.url)

                    break

            if response is None:
                raise ValueError(
                    "Too many redirects or no webpage received."
                )

        document = html.fromstring(
            response,
            base_url=final_url,
        )

        metadata = extract_page_metadata(document)

        content = extract_readable_text(document)

        return {
            "url": final_url,
            "title": metadata["title"],
            "published_date": metadata["published_date"],
            "content": content,
            "extracted_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": (
                "success" if content else "empty"
            ),
        }

    except (
        httpx.HTTPError,
        ValueError,
        OSError,
        TypeError,
    ) as error:

        return {
            "url": url,
            "title": "",
            "published_date": None,
            "content": "",
            "status": "failed",
            "error": str(error),
        }
