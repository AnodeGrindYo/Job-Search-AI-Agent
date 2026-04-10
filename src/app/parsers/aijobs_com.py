"""
Parser for AIJobs.com job listing pages.

Targets the server-rendered HTML structure used by aijobs.com.
Each job entry is a ``<div class="job-listings-item">`` element containing
child elements for the title, employer, URL, location, and other metadata.
"""
from __future__ import annotations

from typing import Dict, List

from bs4 import BeautifulSoup

_BASE_URL = "https://www.aijobs.com"


def parse_aijobs_com(html: str) -> List[Dict]:
    """Parse AIJobs.com listing HTML and return a list of job dicts."""
    soup = BeautifulSoup(html, "html.parser")
    jobs: List[Dict] = []

    for item in soup.select("div.job-listings-item"):
        # Title from h3 inside job-details-link
        title_link = item.select_one("a.job-details-link")
        title_h3 = title_link.select_one("h3") if title_link else None
        title = title_h3.get_text(strip=True) if title_h3 else None

        # URL from job-details-link href
        raw_url = title_link["href"] if title_link and title_link.get("href") else None
        url = None
        if raw_url:
            url = raw_url if raw_url.startswith("http") else _BASE_URL + raw_url

        # Company from employer logo alt, fallback to first info-link text
        logo_img = item.select_one("div.job-employer-logo img")
        company = logo_img["alt"] if logo_img and logo_img.get("alt") else None

        # Info links contain [company, job-type, location]
        info_links = item.select("a.job-info-link-item")
        if not company and info_links:
            company = info_links[0].get_text(strip=True) or None

        location = None
        if len(info_links) >= 3:
            location = info_links[2].get_text(strip=True) or None

        remote = "remote" if "remote" in (location or "").lower() else None

        salary_el = item.select_one(".job-salary")
        salary = salary_el.get_text(strip=True) if salary_el else None

        date_el = item.select_one(".job-posted-date")
        published = date_el.get_text(strip=True) if date_el else None

        snippet_el = item.select_one(".job-excerpt")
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
