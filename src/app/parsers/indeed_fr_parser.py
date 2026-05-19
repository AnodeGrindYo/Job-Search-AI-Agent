"""Parser for Indeed France search result pages."""

from __future__ import annotations

from typing import Dict, List
from urllib.parse import urljoin

from bs4 import BeautifulSoup

_BASE_URL = "https://fr.indeed.com"


def _text(node) -> str | None:
    if node is None:
        return None
    value = node.get_text(" ", strip=True)
    return value or None


def parse_indeed_fr(html: str) -> List[Dict]:
    """Parse Indeed.fr HTML and return an empty list when blocked or unknown."""
    soup = BeautifulSoup(html or "", "html.parser")
    jobs: List[Dict] = []

    for card in soup.select("div.job_seen_beacon"):
        title_el = (
            card.select_one("span.jobTitle")
            or card.select_one("[data-testid='jobTitle']")
            or card.select_one("h2")
        )
        title = _text(title_el)
        if not title:
            continue

        company = _text(card.select_one("span.companyName, [data-testid='company-name']"))
        location = _text(card.select_one("div.companyLocation, [data-testid='text-location']"))
        salary = _text(card.select_one(".salary-snippet-container, .metadata.salary-snippet-container"))
        snippet = _text(card.select_one(".job-snippet, [data-testid='job-snippet']"))
        published = _text(card.select_one(".date, [data-testid='myJobsStateDate']"))

        link = card.select_one("h2 a[href], a[href*='/rc/clk'], a[href*='/viewjob']")
        raw_url = link.get("href") if link else None
        url = urljoin(_BASE_URL, raw_url) if raw_url else None
        loc_lower = (location or "").lower()
        remote = "remote" if "remote" in loc_lower or "teletravail" in loc_lower else None

        jobs.append({
            "title": title,
            "company": company,
            "url": url,
            "location": location,
            "remote": remote,
            "salary": salary,
            "published": published,
            "snippet": snippet,
            "description": snippet,
            "description_source": "listing_snippet" if snippet else None,
        })

    return jobs
