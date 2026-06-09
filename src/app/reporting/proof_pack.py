"""Proof-pack export pipeline.

Assembles a truthful, evidence-oriented dossier from existing DB data.
Reuses master tracker projection as the single source of truth.
Produces deterministic multi-file exports suitable for job-search proof
and operational follow-up.
"""

from __future__ import annotations

import csv
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    TrackerRow,
    build_master_tracker_projection,
    count_row_types,
    filter_tracker_rows,
)
from app.security.artifact_hygiene import should_exclude_from_distribution
from app.security.redaction import redact_value


# ---------------------------------------------------------------------------
# Evidence columns added on top of master tracker
# ---------------------------------------------------------------------------

EVIDENCE_COLUMNS: tuple[str, ...] = (
    "evidence_source_count",
    "evidence_opening_count",
    "evidence_application_count",
    "evidence_company_intelligence_present",
    "proof_strength",
)

PROOF_PACK_COLUMNS: tuple[str, ...] = MASTER_TRACKER_COLUMNS + EVIDENCE_COLUMNS


# ---------------------------------------------------------------------------
# Evidence enrichment
# ---------------------------------------------------------------------------

def _compute_proof_strength(row: TrackerRow) -> str:
    """Deterministic proof strength based on actual stored evidence.

    - strong: has an application with status sent/interview/offer
    - medium: has an opening or a draft application, or intelligence data
    - light: company-only or watchlist with no concrete evidence
    """
    if row.application_status in ("sent", "interview", "offer"):
        return "strong"
    if row.application_status == "draft":
        return "medium"
    if row.opening_id is not None:
        return "medium"
    if row.intelligence_targeting_bucket and row.intelligence_targeting_bucket != "watchlist":
        return "medium"
    return "light"


def enrich_row_with_evidence(
    row: TrackerRow,
    company_source_counts: dict[int, int],
    company_opening_counts: dict[int, int],
    company_application_counts: dict[int, int],
    company_intelligence_flags: dict[int, bool],
) -> dict[str, object]:
    """Build an enriched dict from a TrackerRow adding evidence columns."""
    d = row.to_dict()
    cid = row.company_id or 0
    d["evidence_source_count"] = company_source_counts.get(cid, 0)
    d["evidence_opening_count"] = company_opening_counts.get(cid, 0)
    d["evidence_application_count"] = company_application_counts.get(cid, 0)
    d["evidence_company_intelligence_present"] = company_intelligence_flags.get(cid, False)
    d["proof_strength"] = _compute_proof_strength(row)
    return d


# ---------------------------------------------------------------------------
# DB count helpers
# ---------------------------------------------------------------------------

def _count_sources_per_company(connection: sqlite3.Connection) -> dict[int, int]:
    """Count distinct sources per company based on job_openings."""
    rows = connection.execute(
        "SELECT company_id, COUNT(DISTINCT source_id) "
        "FROM job_openings WHERE source_id IS NOT NULL GROUP BY company_id"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def _count_openings_per_company(connection: sqlite3.Connection) -> dict[int, int]:
    rows = connection.execute(
        "SELECT company_id, COUNT(*) FROM job_openings GROUP BY company_id"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def _count_applications_per_company(connection: sqlite3.Connection) -> dict[int, int]:
    rows = connection.execute(
        "SELECT company_id, COUNT(*) FROM applications GROUP BY company_id"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def _company_intelligence_flags(connection: sqlite3.Connection) -> dict[int, bool]:
    rows = connection.execute(
        "SELECT company_id FROM company_intelligence"
    ).fetchall()
    return {r[0]: True for r in rows}


def _count_total_sources(connection: sqlite3.Connection) -> int:
    row = connection.execute("SELECT COUNT(*) FROM sources_registry").fetchone()
    return row[0] if row else 0


def _count_total_companies(connection: sqlite3.Connection) -> int:
    row = connection.execute("SELECT COUNT(*) FROM companies").fetchone()
    return row[0] if row else 0


def _count_total_openings(connection: sqlite3.Connection) -> int:
    row = connection.execute("SELECT COUNT(*) FROM job_openings").fetchone()
    return row[0] if row else 0


# ---------------------------------------------------------------------------
# Proof summary builder
# ---------------------------------------------------------------------------

def build_proof_summary(
    rows: list[TrackerRow],
    enriched: list[dict[str, object]],
    connection: sqlite3.Connection,
) -> dict[str, object]:
    """Build proof_summary.json content from enriched rows and DB counts."""
    row_type_counts = count_row_types(rows)

    applications_count = sum(
        1 for r in rows if r.application_id is not None
    )
    opening_only_count = row_type_counts.get("opening_only", 0)
    company_only_count = row_type_counts.get("company_only", 0)
    actionable_now_count = sum(1 for r in rows if r.actionable_now)
    needs_manual_review_count = sum(1 for r in rows if r.needs_manual_review)

    # Application status distribution
    status_dist: dict[str, int] = {}
    for r in rows:
        if r.application_status:
            status_dist[r.application_status] = status_dist.get(r.application_status, 0) + 1

    # Company intelligence counts
    intel_flags = _company_intelligence_flags(connection)
    all_company_ids = {r.company_id for r in rows if r.company_id is not None}
    companies_with_intel = sum(1 for cid in all_company_ids if intel_flags.get(cid, False))
    companies_without_intel = len(all_company_ids) - companies_with_intel

    # Companies with/without openings (from DB)
    opening_counts = _count_openings_per_company(connection)
    companies_with_openings = sum(1 for cid in all_company_ids if opening_counts.get(cid, 0) > 0)
    companies_without_openings = len(all_company_ids) - companies_with_openings

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_rows": len(rows),
        "applications_count": applications_count,
        "opening_only_count": opening_only_count,
        "company_only_count": company_only_count,
        "actionable_now_count": actionable_now_count,
        "needs_manual_review_count": needs_manual_review_count,
        "companies_count": _count_total_companies(connection),
        "openings_count": _count_total_openings(connection),
        "sources_count": _count_total_sources(connection),
        "applications_by_status": status_dist,
        "rows_by_type": row_type_counts,
        "companies_with_intelligence_count": companies_with_intel,
        "companies_without_intelligence_count": companies_without_intel,
        "companies_with_openings_count": companies_with_openings,
        "companies_without_openings_count": companies_without_openings,
    }


# ---------------------------------------------------------------------------
# File writers
# ---------------------------------------------------------------------------

def _write_csv(path: str, records: list[dict], columns: Sequence[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns))
        writer.writeheader()
        for rec in records:
            writer.writerow({k: rec.get(k) for k in columns})


def _write_json(path: str, data: object) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=False)


def _resolve_safe_output_dir(output_dir: str) -> str:
    target = Path(output_dir)
    if should_exclude_from_distribution(target.name):
        raise ValueError(
            "proof-pack output_dir must not target excluded/private bundle paths"
        )
    return str(target)


# ---------------------------------------------------------------------------
# Proof-pack builder
# ---------------------------------------------------------------------------

def build_proof_pack(
    connection: sqlite3.Connection,
    output_dir: str,
    *,
    company_id: int | None = None,
    canonical_name: str | None = None,
    status: str | None = None,
    row_type: str | None = None,
    only_actionable: bool = False,
    only_needs_review: bool = False,
    limit: int | None = None,
    include_json: bool = True,
    include_csv: bool = True,
) -> dict[str, object]:
    """Build and write the full proof-pack export.

    Returns a summary dict suitable for JSON stdout output.
    """
    output_dir = _resolve_safe_output_dir(output_dir)
    # Build projection
    all_rows = build_master_tracker_projection(connection)

    # Apply filters
    filtered = filter_tracker_rows(
        all_rows,
        company_id=company_id,
        canonical_name=canonical_name,
        status=status,
        row_type=row_type,
        only_actionable=only_actionable,
        only_needs_review=only_needs_review,
        limit=limit,
    )

    # Evidence enrichment data
    source_counts = _count_sources_per_company(connection)
    opening_counts = _count_openings_per_company(connection)
    app_counts = _count_applications_per_company(connection)
    intel_flags = _company_intelligence_flags(connection)

    enriched = [
        redact_value(
            enrich_row_with_evidence(
                r, source_counts, opening_counts, app_counts, intel_flags
            )
        )
        for r in filtered
    ]

    # Applications-only subset
    applications_only = [
        rec for rec in enriched
        if rec.get("application_id") is not None
    ]

    # Prospects ready-to-apply subset
    prospects_ready = [
        rec for rec in enriched
        if rec.get("application_id") is None
        and rec.get("actionable_now") is True
        and rec.get("proof_bucket") in ("ready_to_apply", "company_research_target")
    ]

    # Build proof summary
    proof_summary = redact_value(build_proof_summary(filtered, enriched, connection))

    # Ensure output directory
    os.makedirs(output_dir, exist_ok=True)

    files_written: list[str] = []

    # Write outputs
    if include_csv:
        master_csv = os.path.join(output_dir, "master_tracker.csv")
        _write_csv(master_csv, enriched, PROOF_PACK_COLUMNS)
        files_written.append("master_tracker.csv")

        apps_csv = os.path.join(output_dir, "applications_only.csv")
        _write_csv(apps_csv, applications_only, PROOF_PACK_COLUMNS)
        files_written.append("applications_only.csv")

        prospects_csv = os.path.join(output_dir, "prospects_ready_to_apply.csv")
        _write_csv(prospects_csv, prospects_ready, PROOF_PACK_COLUMNS)
        files_written.append("prospects_ready_to_apply.csv")

    if include_json:
        master_json = os.path.join(output_dir, "master_tracker.json")
        _write_json(master_json, enriched)
        files_written.append("master_tracker.json")

        summary_json = os.path.join(output_dir, "proof_summary.json")
        _write_json(summary_json, proof_summary)
        files_written.append("proof_summary.json")

    # Collect filter info
    filters_applied: dict[str, object] = {}
    for name, val in [
        ("company_id", company_id), ("canonical_name", canonical_name),
        ("status", status), ("row_type", row_type), ("limit", limit),
    ]:
        if val is not None:
            filters_applied[name] = val
    if only_actionable:
        filters_applied["only_actionable"] = True
    if only_needs_review:
        filters_applied["only_needs_review"] = True

    return {
        "status": "ok",
        "output_dir": os.path.abspath(output_dir),
        "files_written": files_written,
        "row_counts": {
            "master_tracker": len(enriched),
            "applications_only": len(applications_only),
            "prospects_ready_to_apply": len(prospects_ready),
        },
        "proof_summary": proof_summary,
        "filters_applied": filters_applied,
    }
