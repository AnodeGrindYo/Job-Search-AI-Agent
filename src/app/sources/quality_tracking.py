"""Source quality tracking — compute yield scores from crawl results.

After a source is promoted and crawled, this module measures how productive
the source is: how many openings it yields, how many are relevant, and
computes a yield_score that can feed back into the discovery loop.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class SourceYield:
    """Yield statistics for a single source."""
    source_id: int
    openings_extracted: int
    openings_relevant: int
    yield_score: float


def compute_source_yield(
    connection: sqlite3.Connection,
    source_id: int,
    *,
    relevance_threshold: float = 0.5,
) -> SourceYield:
    """Compute yield statistics for a source from its crawled openings.

    Args:
        connection: Database connection.
        source_id: The source_registry id.
        relevance_threshold: Minimum relevance_score to count an opening
            as "relevant".

    Returns:
        SourceYield with counts and computed score.
    """
    row = connection.execute(
        "SELECT COUNT(*) FROM job_openings WHERE source_id = ?;",
        (source_id,),
    ).fetchone()
    total = row[0] if row else 0

    row = connection.execute(
        "SELECT COUNT(*) FROM job_openings WHERE source_id = ? AND relevance_score >= ?;",
        (source_id, relevance_threshold),
    ).fetchone()
    relevant = row[0] if row else 0

    if total > 0:
        yield_score = round(relevant / total, 4)
    else:
        yield_score = 0.0

    return SourceYield(
        source_id=source_id,
        openings_extracted=total,
        openings_relevant=relevant,
        yield_score=yield_score,
    )


def update_all_source_yields(
    connection: sqlite3.Connection,
    *,
    relevance_threshold: float = 0.5,
) -> list[SourceYield]:
    """Recompute and persist yield scores for all active sources.

    Returns the list of computed yields.
    """
    from app.db.persistence.sources_registry import (
        list_sources,
        update_source_yield,
    )

    sources = list_sources(connection)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    results: list[SourceYield] = []
    for src in sources:
        sy = compute_source_yield(
            connection, src.id, relevance_threshold=relevance_threshold,
        )
        update_source_yield(
            connection,
            src.id,
            openings_extracted_count=sy.openings_extracted,
            openings_relevant_count=sy.openings_relevant,
            yield_score=sy.yield_score,
            last_yield_computed_at=now_iso,
        )
        results.append(sy)

    return results
