"""
Parser for AIJobs.com job listing pages.

Targets the server-rendered HTML structure used by aijobs.com.
Each job entry is a ``<div class="job-listing-item">`` element containing
child elements for the title, employer, URL, location, and other metadata.
"""
from __future__ import annotations

from typing import Dict, List

from bs4 import BeautifulSoup


def parse_aijobs_com(html: str) -> List[Dict]:
    """Parse AIJobs.com listing HTML and return a list of job dicts."""
    soup = BeautifulSoup(html, "html.parser")
    jobs: List[Dict] = []

    for item in soup.select(".job-listing-item"):
        title_el = item.select_one(".job-title")
        company_el = item.select_one(".employer-name")
        link_el = item.select_one("a[href]")
        location_el = item.select_one(".job-location")
        salary_el = item.select_one(".job-salary")
        date_el = item.select_one(".job-posted-date")
        snippet_el = item.select_one(".job-excerpt")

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
