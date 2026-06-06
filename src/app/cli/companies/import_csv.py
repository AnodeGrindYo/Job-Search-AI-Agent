"""CLI handler: companies import-csv

Bulk-import companies from a CSV file.  For each row the handler
upserts a company record and, when a careers URL is present, also
registers a ``company_careers`` source in the source registry.

The CSV is expected to contain *at least* a column whose header
matches the company-name column (default ``Entreprise``).  Optional
columns for city, type, and careers URL are mapped via CLI flags.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Sequence


# ── helpers ────────────────────────────────────────────────────────────
def _canonical(name: str) -> str:
    """Deterministic canonical key from a display name."""
    return re.sub(r"\s+", " ", name.strip()).lower()


def _extract_domain(url: str | None) -> str | None:
    """Best-effort domain extraction from a URL."""
    if not url:
        return None
    m = re.search(r"https?://(?:www\.)?([^/?#]+)", url)
    return m.group(1) if m else None


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read a CSV file with auto-detected delimiter."""
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")  # handle BOM
    dialect = csv.Sniffer().sniff(text[:4096])
    reader = csv.DictReader(text.splitlines(), dialect=dialect)
    return list(reader)


def _deduplicate(
    rows: Sequence[dict[str, str]],
    name_col: str,
    url_col: str | None,
) -> list[dict[str, str]]:
    """Keep only the first occurrence per canonical name, preferring rows with a URL."""
    seen: dict[str, dict[str, str]] = {}
    for row in rows:
        raw_name = (row.get(name_col) or "").strip()
        if not raw_name:
            continue
        key = _canonical(raw_name)
        if key not in seen:
            seen[key] = row
        elif url_col and not (seen[key].get(url_col) or "").strip() and (row.get(url_col) or "").strip():
            seen[key] = row
    return list(seen.values())


# ── core logic (testable without CLI) ─────────────────────────────────
def import_companies_from_rows(
    connection: sqlite3.Connection,
    rows: Sequence[dict[str, str]],
    *,
    name_col: str = "Entreprise",
    city_col: str | None = "Commune (à préciser)",
    type_col: str | None = "Type",
    url_col: str | None = "Lien candidature / carrière",
    default_city: str | None = None,
    default_type: str = "ESN",
    register_sources: bool = True,
) -> dict:
    """Import rows into companies + optionally source_registry.

    Returns a summary dict.
    """
    from app.db.persistence.companies import upsert_company
    from app.db.persistence.sources_registry import upsert_source

    companies_created = 0
    companies_updated = 0
    sources_created = 0
    skipped = 0
    errors: list[dict] = []

    for row in rows:
        raw_name = (row.get(name_col) or "").strip()
        if not raw_name:
            skipped += 1
            continue

        canonical = _canonical(raw_name)
        city_raw = (row.get(city_col) or "").strip() if city_col else ""
        type_raw = (row.get(type_col) or "").strip() if type_col else ""
        url_raw = (row.get(url_col) or "").strip() if url_col else ""

        hq_city = default_city or ""
        if city_raw:
            first_city = city_raw.split("/")[0].strip()
            if first_city:
                hq_city = first_city

        company_type = default_type
        if type_raw:
            first_type = type_raw.split("/")[0].strip()
            if first_type:
                company_type = first_type

        careers_url = url_raw if url_raw else None
        domain = _extract_domain(careers_url)

        try:
            existing = connection.execute(
                "SELECT id FROM companies WHERE canonical_name = ?",
                (canonical,),
            ).fetchone()

            upsert_company(
                connection,
                name=raw_name,
                canonical_name=canonical,
                domain=domain,
                headquarters_city=hq_city or None,
                has_toulouse_presence=False,
                company_type=company_type,
                sector="IT",
                careers_url=careers_url,
                inclusion_reason="csv_import",
            )
            connection.commit()

            if existing:
                companies_updated += 1
            else:
                companies_created += 1

            if register_sources and careers_url:
                src = upsert_source(
                    connection,
                    source_name=raw_name,
                    source_type="company_careers",
                    root_url=careers_url,
                    access_mode="html",
                    status="pending",
                    notes=f"Auto-registered from CSV import for {raw_name}",
                )
                connection.commit()
                sources_created += 1

        except Exception as exc:
            errors.append({"name": raw_name, "error": str(exc)})

    return {
        "companies_created": companies_created,
        "companies_updated": companies_updated,
        "sources_created": sources_created,
        "skipped": skipped,
        "errors": errors,
        "total_rows": len(rows),
    }


# ── CLI entry point ───────────────────────────────────────────────────
def handle_companies_import_csv(args: argparse.Namespace) -> int:
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    csv_path = Path(args.csv_file)
    if not csv_path.is_file():
        print(json.dumps({"error": f"File not found: {csv_path}"}))
        return 1

    rows = _read_csv(csv_path)
    deduped = _deduplicate(
        rows,
        name_col=args.name_column,
        url_col=args.url_column,
    )

    config = load_config(getattr(args, "root_dir", None))
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = import_companies_from_rows(
            connection,
            deduped,
            name_col=args.name_column,
            city_col=args.city_column,
            type_col=args.type_column,
            url_col=args.url_column,
            default_city=args.default_city,
            default_type=args.default_type,
            register_sources=not args.skip_sources,
        )
        print(json.dumps(result, ensure_ascii=False))
        return 0
    finally:
        connection.close()
