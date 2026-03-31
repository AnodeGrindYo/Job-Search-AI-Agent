from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter


def _stderr(message: str) -> None:
    print(message, file=sys.stderr)


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _slugify(value: str) -> str:
    normalized = _normalize_text(value).lower()
    for character in (" ", ".", "-", "/", ":"):
        normalized = normalized.replace(character, "_")
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    return normalized.strip("_")


def _database_path_from_root(root_dir: Path) -> Path:
    return root_dir / "var" / "fastjobcrawler.sqlite3"


def _connect_database(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def _fetch_one(
    connection: sqlite3.Connection,
    query: str,
    parameters: tuple[object, ...] = (),
) -> sqlite3.Row | None:
    return connection.execute(query, parameters).fetchone()


def _resolve_source_record(
    connection: sqlite3.Connection,
    *,
    source_ids: list[int],
    lookup_keys: list[str],
) -> sqlite3.Row | None:
    if source_ids:
        placeholders = ", ".join("?" for _ in source_ids)
        query = (
            "SELECT * FROM sources_registry "
            f"WHERE id IN ({placeholders}) "
            "ORDER BY id ASC "
            "LIMIT 1;"
        )
        row = _fetch_one(connection, query, tuple(source_ids))
        if row is not None:
            return row

    if not lookup_keys:
        return None

    candidate_rows = connection.execute(
        "SELECT * FROM sources_registry ORDER BY id ASC;"
    ).fetchall()
    normalized_lookup_keys = {_slugify(value) for value in lookup_keys if _normalize_text(value)}

    for row in candidate_rows:
        source_name = _normalize_text(row["source_name"])
        parser_name = _normalize_text(row["parser_name"])
        root_url = _normalize_text(row["root_url"])

        aliases = {
            _slugify(source_name),
            _slugify(parser_name),
            _slugify(root_url),
        }

        if source_name.lower() == "aijobs.tech":
            aliases.update({"aijobs_tech", "aijobs_tech_fr", "aijobs_tech_fr_search"})

        if normalized_lookup_keys.intersection(aliases):
            return row

    return None


def _resolve_source_url(source_row: sqlite3.Row) -> str:
    root_url = _normalize_text(source_row["root_url"])
    if not root_url:
        raise RuntimeError("Selected source has no root_url.")
    return root_url


def _parse_jobs_from_html(html: str) -> list[dict[str, str]]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    jobs: list[dict[str, str]] = []

    cards = soup.select("article.job-card, .job-listing")
    for card in cards:
        title_node = card.select_one(".job-title") or card.select_one("h1") or card.select_one("h2") or card.select_one("h3")
        company_node = card.select_one(".company")
        location_node = card.select_one(".location")
        link_node = card.select_one("a[href]")

        title = _normalize_text(title_node.get_text(" ", strip=True) if title_node else "")
        company = _normalize_text(company_node.get_text(" ", strip=True) if company_node else "")
        location = _normalize_text(location_node.get_text(" ", strip=True) if location_node else "")
        url = _normalize_text(link_node.get("href") if link_node else "")

        if not title or not company or not url:
            continue

        jobs.append(
            {
                "title": title,
                "company": company,
                "location": location,
                "url": url,
            }
        )

    deduplicated: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for job in jobs:
        if job["url"] in seen_urls:
            continue
        seen_urls.add(job["url"])
        deduplicated.append(job)

    return deduplicated


def _get_or_create_company_id(connection: sqlite3.Connection, company_name: str) -> int:
    canonical_name = _normalize_text(company_name).lower()

    existing = _fetch_one(
        connection,
        "SELECT id FROM companies WHERE canonical_name = ?;",
        (canonical_name,),
    )
    if existing is not None:
        return int(existing["id"])

    cursor = connection.execute(
        """
        INSERT INTO companies (
            name,
            canonical_name,
            has_toulouse_presence,
            spontaneous_application_possible
        )
        VALUES (?, ?, 0, 0);
        """,
        (company_name, canonical_name),
    )
    return int(cursor.lastrowid)


def _job_exists(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    posting_url: str,
    canonical_url: str,
) -> bool:
    existing = _fetch_one(
        connection,
        """
        SELECT id
        FROM job_openings
        WHERE company_id = ?
          AND (
            canonical_url = ?
            OR posting_url = ?
          );
        """,
        (company_id, canonical_url, posting_url),
    )
    return existing is not None


def _insert_job_opening(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    source_id: int,
    title: str,
    location: str,
    url: str,
) -> None:
    if _job_exists(
        connection,
        company_id=company_id,
        posting_url=url,
        canonical_url=url,
    ):
        return

    remote_type = "remote" if "remote" in location.lower() else None

    connection.execute(
        """
        INSERT INTO job_openings (
            company_id,
            source_id,
            raw_title,
            normalized_title,
            raw_location,
            normalized_location,
            remote_type,
            posting_url,
            canonical_url,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'discovered');
        """,
        (
            company_id,
            source_id,
            title,
            title,
            location or None,
            location or None,
            remote_type,
            url,
            url,
        ),
    )


def _insert_execution_log(
    connection: sqlite3.Connection,
    *,
    job_count: int,
    status: str,
    summary: str,
) -> None:
    connection.execute(
        """
        INSERT INTO execution_logs (
            run_type,
            finished_at,
            sources_checked,
            companies_added,
            jobs_added,
            companies_updated,
            errors_count,
            summary,
            status
        )
        VALUES (
            'crawl4ai',
            CURRENT_TIMESTAMP,
            1,
            0,
            ?,
            0,
            0,
            ?,
            ?
        );
        """,
        (job_count, summary, status),
    )


def handle_crawl_execute_crawl4ai(args: argparse.Namespace) -> int:
    root_dir = Path(args.root_dir).resolve()
    database_path = _database_path_from_root(root_dir)

    if not database_path.exists():
        _stderr(f"Crawl execution failed: database not found at {database_path}")
        return 1

    _source_id_arg = getattr(args, "source_id", None)
    source_ids = [int(_source_id_arg)] if _source_id_arg is not None else []
    _source_name_arg = getattr(args, "source_name", None)
    _lookup_keys_arg = getattr(args, "lookup_keys", None)
    lookup_keys = (
        [str(v) for v in (_lookup_keys_arg or [])]
        if _lookup_keys_arg is not None
        else ([str(_source_name_arg)] if _source_name_arg else [])
    )

    connection: sqlite3.Connection | None = None
    try:
        connection = _connect_database(database_path)

        source_row = _resolve_source_record(
            connection,
            source_ids=source_ids,
            lookup_keys=lookup_keys,
        )
        if source_row is None:
            print("No matching source found for crawl execution.")
            return 1

        source_id = int(source_row["id"])
        source_url = _resolve_source_url(source_row)

        adapter = Crawl4AIAdapter()
        crawl_result = adapter.fetch_url(source_url)
        html = _normalize_text(crawl_result.get("html") if isinstance(crawl_result, dict) else "")
        if not html:
            _stderr("Crawl execution failed: empty HTML payload returned by Crawl4AI.")
            return 1

        jobs = _parse_jobs_from_html(html)
        for job in jobs:
            company_id = _get_or_create_company_id(connection, job["company"])
            _insert_job_opening(
                connection,
                company_id=company_id,
                source_id=source_id,
                title=job["title"],
                location=job["location"],
                url=job["url"],
            )

        _insert_execution_log(
            connection,
            job_count=len(jobs),
            status="success",
            summary=f"crawl4ai completed for source_id={source_id} with {len(jobs)} jobs",
        )
        connection.commit()
        print(json.dumps({"status": "ok", "job_count": len(jobs)}, ensure_ascii=False))
        return 0
    except Exception as exc:
        if connection is not None:
            connection.rollback()
        _stderr(f"Crawl execution failed: {exc}")
        return 1
    finally:
        if connection is not None:
            connection.close()