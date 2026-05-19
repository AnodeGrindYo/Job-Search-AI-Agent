"""Greenhouse Job Board API parser.

Parses raw JSON returned by the public Greenhouse Job Board API.
"""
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


def parse_greenhouse_api(payload: str) -> list[dict[str, Any]]:
    """Parse Greenhouse jobs JSON into normalized job dicts."""
    if not payload or not payload.strip():
        return []
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    raw_jobs = data.get("jobs")
    if not isinstance(raw_jobs, list):
        return []

    jobs: list[dict[str, Any]] = []
    for item in raw_jobs:
        if not isinstance(item, dict):
            continue
        title = _clean_text(item.get("title"))
        url = _clean_text(item.get("absolute_url"))
        if not title or not url:
            continue

        location = None
        raw_location = item.get("location")
        if isinstance(raw_location, dict):
            location = _clean_text(raw_location.get("name"))
        elif raw_location is not None:
            location = _clean_text(raw_location)

        description = _clean_text(item.get("content"))
        departments = item.get("departments")
        company = None
        if isinstance(departments, list) and departments:
            first_department = departments[0]
            if isinstance(first_department, dict):
                company = _clean_text(first_department.get("name"))

        jobs.append(
            {
                "title": title,
                "company": company,
                "location": location,
                "url": url,
                "remote": "remote" if location and "remote" in location.lower() else None,
                "description": description,
                "description_source": "greenhouse_api_content" if description else None,
            }
        )

    return jobs
