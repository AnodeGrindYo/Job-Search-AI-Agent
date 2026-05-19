"""Source coverage reporting helpers."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from app.db.persistence.sources_registry import list_sources


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def build_source_coverage_report(
    connection: sqlite3.Connection,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Build a JSON-serializable coverage report for registered sources."""
    current_time = now or datetime.now(timezone.utc)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)
    cutoff = current_time.astimezone(timezone.utc) - timedelta(days=7)

    sources = list_sources(connection)
    active_sources = [source for source in sources if source.status == "active"]
    never_crawled = [source for source in sources if source.last_checked_at is None]
    crawled_last_7_days = [
        source
        for source in sources
        if (checked_at := _parse_datetime(source.last_checked_at)) is not None
        and checked_at >= cutoff
    ]
    top_yield_sources = sorted(
        (source for source in sources if source.yield_score is not None),
        key=lambda source: (-(source.yield_score or 0.0), source.id),
    )[:10]
    auto_inactivated_sources = [
        source
        for source in sources
        if source.status == "inactive" and source.consecutive_empty_crawls >= 3
    ]

    return {
        "total_sources": len(sources),
        "active_sources": len(active_sources),
        "never_crawled_sources": len(never_crawled),
        "crawled_last_7_days_sources": len(crawled_last_7_days),
        "top_10_sources_by_yield_score": [
            {
                "source_id": source.id,
                "source_name": source.source_name,
                "root_url": source.root_url,
                "yield_score": source.yield_score,
                "openings_extracted_count": source.openings_extracted_count,
                "openings_relevant_count": source.openings_relevant_count,
                "last_checked_at": source.last_checked_at,
            }
            for source in top_yield_sources
        ],
        "auto_inactivated_sources": [
            {
                "source_id": source.id,
                "source_name": source.source_name,
                "root_url": source.root_url,
                "consecutive_empty_crawls": source.consecutive_empty_crawls,
                "last_checked_at": source.last_checked_at,
            }
            for source in auto_inactivated_sources
        ],
    }
