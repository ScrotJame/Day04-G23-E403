from __future__ import annotations

from collections import Counter
from typing import Any
from urllib.parse import urlsplit, urlunsplit


def _normalize_url(value: str) -> str:
    parsed = urlsplit(value.strip())
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((parsed.scheme.lower() or "https", host, path, parsed.query, ""))


def audit_sources(urls: list[str] | None = None, min_unique_domains: int = 2) -> dict[str, Any]:
    """Audit URL duplication and domain diversity without making network requests."""
    raw_urls = [value.strip() for value in (urls or []) if isinstance(value, str) and value.strip()]
    if not raw_urls:
        return {
            "tool": "audit_sources",
            "error": "missing_urls",
            "message": "Provide at least one HTTP(S) source URL.",
            "items": [],
        }
    if min_unique_domains < 1:
        return {
            "tool": "audit_sources",
            "error": "invalid_min_unique_domains",
            "message": "min_unique_domains must be at least 1.",
            "items": [],
        }

    invalid_urls: list[str] = []
    normalized_urls: list[str] = []
    domains: list[str] = []
    for value in raw_urls:
        parsed = urlsplit(value)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            invalid_urls.append(value)
            continue
        normalized = _normalize_url(value)
        normalized_urls.append(normalized)
        domains.append((urlsplit(normalized).hostname or "").lower())

    if invalid_urls:
        return {
            "tool": "audit_sources",
            "error": "invalid_url",
            "message": "All sources must be absolute HTTP(S) URLs.",
            "invalid_urls": invalid_urls,
            "items": [],
        }

    url_counts = Counter(normalized_urls)
    domain_counts = Counter(domains)
    duplicate_urls = sorted(url for url, count in url_counts.items() if count > 1)
    unique_domains = sorted(domain_counts)
    warnings: list[str] = []
    if duplicate_urls:
        warnings.append("Duplicate URLs are present.")
    if len(unique_domains) < min_unique_domains:
        warnings.append(
            f"Only {len(unique_domains)} unique domain(s); target is {min_unique_domains}."
        )

    return {
        "tool": "audit_sources",
        "error": None,
        "message": "Source audit completed.",
        "source_count": len(raw_urls),
        "unique_url_count": len(url_counts),
        "unique_domain_count": len(unique_domains),
        "min_unique_domains": min_unique_domains,
        "meets_diversity_target": len(unique_domains) >= min_unique_domains,
        "duplicate_urls": duplicate_urls,
        "domains": unique_domains,
        "domain_counts": dict(sorted(domain_counts.items())),
        "warnings": warnings,
        "items": [{"url": url, "domain": (urlsplit(url).hostname or "")} for url in sorted(url_counts)],
    }
