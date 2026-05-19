"""Lever Postings API parser."""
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


def parse_lever_api(payload: str) -> list[dict[str, Any]]:
    """Parse Lever postings JSON into normalized job dicts."""
    if not payload or not payload.strip():
        return []
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []

    jobs: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        title = _clean_text(item.get("text"))
        url = _clean_text(item.get("hostedUrl") or item.get("applyUrl"))
        if not title or not url:
            continue

        categories = item.get("categories")
        location = None
        company = None
        if isinstance(categories, dict):
            location = _clean_text(categories.get("location"))
            company = _clean_text(categories.get("team") or categories.get("department"))

        description = _clean_text(
            item.get("descriptionPlain")
            or item.get("openingPlain")
            or item.get("description")
            or item.get("opening")
        )

        jobs.append(
            {
                "title": title,
                "company": company,
                "location": location,
                "url": url,
                "remote": "remote" if location and "remote" in location.lower() else None,
                "description": description,
                "description_source": "lever_api_description" if description else None,
            }
        )

    return jobs
