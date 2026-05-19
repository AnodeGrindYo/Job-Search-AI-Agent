"""Parser for Remotive remote job listing pages."""

from __future__ import annotations

from typing import Dict, List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

_BASE_URL = "https://remotive.com"


def _text(node) -> str | None:
    if node is None:
        return None
    value = node.get_text(" ", strip=True)
    return value or None


def parse_remotive(html: str) -> List[Dict]:
    """Parse Remotive HTML and return normalized job dictionaries."""
    soup = BeautifulSoup(html or "", "html.parser")
    jobs: List[Dict] = []

    for article in soup.select("article"):
        title_el = article.select_one("h2") or article.select_one("h3")
        title = _text(title_el)
        if not title:
            continue

        company = _text(article.select_one(".company, span.company"))
        location = _text(article.select_one(".location, span.location"))
        salary = _text(article.select_one(".salary"))
        published = _text(article.select_one("time, .date"))
        snippet = _text(article.select_one(".description, .job-description, p"))

        link = article.select_one("a[href]")
        raw_url = link.get("href") if link else None
        url = urljoin(_BASE_URL, raw_url) if raw_url else None

        jobs.append({
            "title": title,
            "company": company,
            "url": url,
            "location": location,
            "remote": "remote",
            "salary": salary,
            "published": published,
            "snippet": snippet,
            "description": snippet,
            "description_source": "listing_snippet" if snippet else None,
        })

    return jobs
