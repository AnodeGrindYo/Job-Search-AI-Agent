"""
Parser for Remote Rocketship job listing pages.

Targets the server-rendered HTML structure used by remoterocketship.com.
Each job card is a ``<div class="job-card">`` element with child elements
for the title, company, URL, location, and other metadata.
"""
from __future__ import annotations

from typing import Dict, List

from bs4 import BeautifulSoup


def parse_remoterocketship(html: str) -> List[Dict]:
    """Parse Remote Rocketship listing HTML and return a list of job dicts."""
    soup = BeautifulSoup(html, "html.parser")
    jobs: List[Dict] = []

    for card in soup.select(".job-card"):
        title_el = card.select_one(".job-title")
        company_el = card.select_one(".company-name")
        link_el = card.select_one("a[href]")
        location_el = card.select_one(".job-location")
        salary_el = card.select_one(".job-salary")
        date_el = card.select_one(".job-date")
        snippet_el = card.select_one(".job-description")

        title = title_el.get_text(strip=True) if title_el else None
        company = company_el.get_text(strip=True) if company_el else None
        url = link_el["href"] if link_el else None
        location = location_el.get_text(strip=True) if location_el else None
        remote = "remote" if "remote" in (location or "").lower() else None
        salary = salary_el.get_text(strip=True) if salary_el else None
        published = date_el.get_text(strip=True) if date_el else None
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
            }
        )

    return jobs
