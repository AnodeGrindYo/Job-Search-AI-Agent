"""
Parser for Remote Rocketship job listing pages.

Targets the server-rendered HTML structure used by remoterocketship.com.
Each job card is a ``<div class="relative cursor-pointer">`` element with
child elements for the title, company, URL, location, and other metadata.
"""
from __future__ import annotations

import re
from typing import Dict, List

from bs4 import BeautifulSoup

_BASE_URL = "https://www.remoterocketship.com"

# Navigation link texts to exclude when searching for company name links.
_NAV_TEXTS = frozenset({
    "linkedin", "tous les emplois", "voir l'emploi", "all jobs", "view job",
})


def _extract_company(card) -> str | None:
    """Extract company name from the entreprise/company link with visible text."""
    for a in card.select("a[href*=entreprise], a[href*=company]"):
        href = a.get("href", "")
        # Skip job-detail links (contain /emplois/ or /jobs/ after company slug)
        if "/emplois/" in href or re.search(r"/company/[^/]+/jobs/", href):
            continue
        text = a.get_text(strip=True)
        if text and text.lower() not in _NAV_TEXTS:
            return text
    return None


def parse_remoterocketship(html: str) -> List[Dict]:
    """Parse Remote Rocketship listing HTML and return a list of job dicts."""
    soup = BeautifulSoup(html, "html.parser")
    jobs: List[Dict] = []

    for card in soup.select("div.relative.cursor-pointer"):
        # Title and URL from h3 > a
        h3 = card.select_one("h3")
        title_link = h3.select_one("a") if h3 else None
        title = title_link.get_text(strip=True) if title_link else (
            h3.get_text(strip=True) if h3 else None
        )
        raw_url = title_link["href"] if title_link and title_link.get("href") else None
        url = None
        if raw_url:
            url = raw_url if raw_url.startswith("http") else _BASE_URL + raw_url

        company = _extract_company(card)

        # Location and salary from pill-like spans/divs
        location = None
        salary = None
        for el in card.select("div, span"):
            text = el.get_text(strip=True)
            if not text or len(text) > 80:
                continue
            if "\U0001f4b5" in text or (("$" in text or "€" in text) and ("/" in text or "k" in text.lower())):  # 💵
                if salary is None:
                    salary = text.lstrip("\U0001f4b5").strip()
            if any(flag in text for flag in ("\U0001f1ea\U0001f1fa", "\U0001f30f", "\U0001f30d")):  # 🇪🇺 🌏 🌍
                if location is None:
                    location = text

        remote = "remote" if "remote" in (location or "").lower() or "télétravail" in (location or "").lower() else None

        date_el = card.select_one(".job-date")
        published = date_el.get_text(strip=True) if date_el else None

        snippet_el = card.select_one(".job-description")
        snippet = snippet_el.get_text(strip=True) if snippet_el else None

        jobs.append(
            {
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
            }
        )

    return jobs
