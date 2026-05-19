"""Ashby public job posting API parser."""
from __future__ import annotations

import html
import json
import re
from typing import Any


_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = html.unescape(str(value))
    text = _TAG_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip()
    return text or None


def parse_ashby_api(payload: str) -> list[dict[str, Any]]:
    """Parse Ashby job board JSON into normalized job dicts."""
    if not payload or not payload.strip():
        return []
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    raw_jobs = data.get("jobs") or data.get("jobPostings")
    if not isinstance(raw_jobs, list):
        return []

    jobs: list[dict[str, Any]] = []
    for item in raw_jobs:
        if not isinstance(item, dict):
            continue
        title = _clean_text(item.get("title"))
        url = _clean_text(item.get("jobUrl") or item.get("applyUrl"))
        if not title or not url:
            continue

        location = _clean_text(item.get("location"))
        company = _clean_text(item.get("team") or item.get("department"))
        description = _clean_text(
            item.get("descriptionPlain")
            or item.get("description")
            or item.get("jobDescription")
        )
        remote_flag = item.get("isRemote")

        jobs.append(
            {
                "title": title,
                "company": company,
                "location": location,
                "url": url,
                "remote": "remote" if remote_flag is True or (location and "remote" in location.lower()) else None,
                "description": description,
                "description_source": "ashby_api_description" if description else None,
            }
        )

    return jobs
