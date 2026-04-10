"""
Parser for We Work Remotely job listing pages.

Targets the server-rendered HTML structure used by weworkremotely.com.
Each job entry is an ``<li>`` inside ``<section class="jobs">`` with an
``<a class="listing-link--unlocked">`` containing job details.
"""
from __future__ import annotations

from typing import Dict, List

from bs4 import BeautifulSoup

_BASE_URL = "https://weworkremotely.com"


def parse_weworkremotely(html: str) -> List[Dict]:
    """Parse We Work Remotely listing HTML and return a list of job dicts."""
    soup = BeautifulSoup(html, "html.parser")
    jobs: List[Dict] = []

    for li in soup.select("section.jobs li"):
        link = li.select_one("a.listing-link--unlocked")
        if not link:
            continue

        title_el = link.select_one("span.new-listing__header__title__text")
        title = title_el.get_text(strip=True) if title_el else None
        if not title:
            continue

        company_el = link.select_one("p.new-listing__company-name")
        company = company_el.get_text(strip=True) if company_el else None

        loc_el = link.select_one("p.new-listing__company-headquarters")
        location = loc_el.get_text(strip=True) if loc_el else None

        date_el = link.select_one("p.new-listing__header__icons__date")
        published = date_el.get_text(strip=True) if date_el else None

        # Salary is often in a category pill containing currency symbols
        salary = None
        for cat in link.select("p.new-listing__categories__category"):
            text = cat.get_text(strip=True)
            if any(marker in text for marker in ("$", "USD", "EUR", "£", "GBP")):
                salary = text
                break

        raw_href = link.get("href", "")
        url = raw_href if raw_href.startswith("http") else _BASE_URL + raw_href

        jobs.append(
            {
                "title": title,
                "company": company,
                "url": url,
                "location": location,
                "remote": "remote",
                "salary": salary,
                "published": published,
                "snippet": None,
                "description": None,
                "description_source": None,
            }
        )

    return jobs
