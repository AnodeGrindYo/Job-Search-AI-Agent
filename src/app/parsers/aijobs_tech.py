"""
Source-specific parser for AIJobs.tech job board.
"""
from bs4 import BeautifulSoup
from typing import List, Dict

def parse_aijobs_tech(html: str) -> List[Dict]:
    soup = BeautifulSoup(html, "html.parser")
    jobs = []
    for job_card in soup.select(".job-listing"):
        title = job_card.select_one(".job-title").get_text(strip=True) if job_card.select_one(".job-title") else None
        company = job_card.select_one(".company").get_text(strip=True) if job_card.select_one(".company") else None
        url = job_card.select_one("a")['href'] if job_card.select_one("a") else None
        location = job_card.select_one(".location").get_text(strip=True) if job_card.select_one(".location") else None
        remote = "remote" if "remote" in (location or "").lower() else None
        salary = job_card.select_one(".salary").get_text(strip=True) if job_card.select_one(".salary") else None
        published = job_card.select_one(".date").get_text(strip=True) if job_card.select_one(".date") else None
        snippet = job_card.select_one(".description").get_text(strip=True) if job_card.select_one(".description") else None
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
