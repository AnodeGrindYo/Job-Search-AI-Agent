"""Parser for Welcome to the Jungle listing pages."""

from __future__ import annotations

from typing import Dict, List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

_BASE_URL = "https://www.welcometothejungle.com"


def _text(node) -> str | None:
    if node is None:
        return None
    value = node.get_text(" ", strip=True)
    return value or None


def parse_wttj(html: str) -> List[Dict]:
    """Parse Welcome to the Jungle HTML and return normalized job dictionaries."""
    soup = BeautifulSoup(html or "", "html.parser")
    jobs: List[Dict] = []

    cards = []
    for selector in (
        "article[data-testid='job-list-item-wrapper']",
        "[data-testid='job-list-item-wrapper']",
        "article",
    ):
        cards = soup.select(selector)
        if cards:
            break

    for card in cards:
        title = _text(card.select_one("h4, h3, [data-testid='job-title']"))
        if not title:
            continue

        link = card.select_one("a[href]")
        raw_url = link.get("href") if link else None
        url = urljoin(_BASE_URL, raw_url) if raw_url else None

        company = _text(card.select_one("[data-testid='company-name'], span.company, .company"))
        if not company:
            for span in card.select("span"):
                value = _text(span)
                if value and value != title:
                    company = value
                    break

        location = _text(card.select_one("[data-testid='job-location'], .location"))
        snippet = _text(card.select_one("p"))
        published = _text(card.select_one("time"))
        all_text = card.get_text(" ", strip=True).lower()
        remote = "remote" if "remote" in all_text else None

        jobs.append({
            "title": title,
            "company": company,
            "url": url,
            "location": location,
            "remote": remote,
            "salary": None,
            "published": published,
            "snippet": snippet,
            "description": snippet,
            "description_source": "listing_snippet" if snippet else None,
        })

    return jobs
