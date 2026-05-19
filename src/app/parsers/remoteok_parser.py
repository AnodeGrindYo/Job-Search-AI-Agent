"""Parser for RemoteOK listing pages."""

from __future__ import annotations

from typing import Dict, List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

_BASE_URL = "https://remoteok.com"


def _text(node) -> str | None:
    if node is None:
        return None
    value = node.get_text(" ", strip=True)
    return value or None


def parse_remoteok(html: str) -> List[Dict]:
    """Parse RemoteOK HTML and return normalized job dictionaries."""
    soup = BeautifulSoup(html or "", "html.parser")
    jobs: List[Dict] = []

    for row in soup.select("tr.job"):
        title_el = (
            row.select_one("td.position h2")
            or row.select_one("td.position h3")
            or row.select_one("td.position")
        )
        title = _text(title_el)
        if not title:
            continue

        company_el = (
            row.select_one("td.company h3")
            or row.select_one("td.company h2")
            or row.select_one("td.company")
        )
        company = _text(company_el)

        link = row.select_one("a[href]")
        raw_url = link.get("href") if link else None
        if not raw_url and row.get("data-slug"):
            raw_url = f"/remote-jobs/{row.get('data-slug')}"
        url = urljoin(_BASE_URL, raw_url) if raw_url else None

        location = _text(row.select_one(".location"))
        salary = _text(row.select_one(".salary"))
        published = row.get("data-date") or row.get("data-epoch")
        snippet = _text(row.select_one(".description, .tags"))

        jobs.append({
            "title": title,
            "company": company,
            "url": url,
            "location": location or "Remote",
            "remote": "remote",
            "salary": salary,
            "published": str(published) if published else None,
            "snippet": snippet,
            "description": snippet,
            "description_source": "listing_snippet" if snippet else None,
        })

    return jobs
