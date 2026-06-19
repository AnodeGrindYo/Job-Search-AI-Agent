"""Web research on diplomas and training programs via Crawl4AI.

EVO-0075 — Recherche web diplômes/formations (Crawl4AI).

Given declared education entries (degree + institution) from the local
cv_profile, builds search queries, crawls up to 3 official pages per
diploma, and extracts technical skills/subjects via an LLM.

All I/O is injectable for testing:
  - ``crawl_fn``  : callable(url: str) -> str | None  (returns markdown/HTML)
  - ``search_fn`` : callable(query: str) -> list[SearchResult]
  - ``llm_fn``    : callable(prompt: str) -> str
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable


# ---------------------------------------------------------------------------
# Public data structures
# ---------------------------------------------------------------------------

@dataclass
class SearchResult:
    """A single URL found via web search, plus extracted skills."""

    url: str
    title: str
    skills_found: list[str] = field(default_factory=list)
    confidence: float = 0.0
    source_text: str = ""


@dataclass
class ResearchReport:
    """Summary returned by :func:`research_all_diplomas`."""

    diplomas_processed: int = 0
    skills_added: int = 0
    sources: list[SearchResult] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Query construction
# ---------------------------------------------------------------------------

def build_search_queries(diploma_name: str, school: str) -> list[str]:
    """Return a short list of search queries for a diploma/school pair.

    Returns at most 3 queries.  An empty ``school`` is handled gracefully.
    No personal data is included — only the diploma name and school.
    """
    queries: list[str] = []
    if school:
        queries.append(f"{diploma_name} {school} programme matières")
    queries.append(f"{diploma_name} syllabus compétences")
    if school:
        queries.append(f'site:onisep.fr OR site:gouvernement.fr "{diploma_name}"')
    else:
        queries.append(f'onisep "{diploma_name}" programme')
    return queries[:3]


# ---------------------------------------------------------------------------
# Skill extraction via LLM
# ---------------------------------------------------------------------------

_EXTRACT_PROMPT_TEMPLATE = (
    "Voici le contenu d'une page décrivant le programme de formation {diploma_name}.\n\n"
    "{content}\n\n"
    "Liste uniquement les compétences techniques et les matières enseignées, une par ligne, "
    "sans numérotation, sans explication, sans en-tête. "
    "Si le contenu est insuffisant ou hors sujet, retourne une liste vide (zéro ligne)."
)

_MAX_CONTENT_CHARS = 4000


def extract_skills_from_program(
    page_content: str,
    diploma_name: str,
    llm_fn: Callable[[str], str],
) -> list[str]:
    """Extract skills/subjects from a program page using an LLM.

    Returns a (possibly empty) list of short skill strings.
    Never raises — on any error returns an empty list.
    """
    if not page_content or not page_content.strip():
        return []

    truncated = page_content[:_MAX_CONTENT_CHARS]
    prompt = _EXTRACT_PROMPT_TEMPLATE.format(
        diploma_name=diploma_name,
        content=truncated,
    )

    try:
        raw = llm_fn(prompt)
    except Exception:
        return []

    skills: list[str] = []
    for line in raw.splitlines():
        line = line.strip(" -•*\t")
        if _is_valid_skill_line(line):
            skills.append(line)

    return skills[:50]


def _is_valid_skill_line(value: str) -> bool:
    text = value.strip()
    lowered = text.lower()
    if not text or len(text) > 120:
        return False
    if lowered in {"[]", "{}", "none", "null", "n/a"}:
        return False
    if "let me know" in lowered or "further assistance" in lowered:
        return False
    if text.startswith(("[", "{")) and text.endswith(("]", "}")):
        return False
    return any(char.isalpha() for char in text)


# ---------------------------------------------------------------------------
# Per-diploma research
# ---------------------------------------------------------------------------

_MAX_PAGES_PER_DIPLOMA = 3
_PRIORITY_DOMAINS = (
    "onisep.fr",
    "gouvernement.fr",
    ".edu",
    ".fr",
)


def _priority_score(url: str) -> int:
    """Higher score = higher crawl priority for official sources."""
    for i, domain in enumerate(_PRIORITY_DOMAINS):
        if domain in url:
            return len(_PRIORITY_DOMAINS) - i
    return 0


def search_diploma_program(
    diploma_name: str,
    school: str,
    year: int | None,
    llm_fn: Callable[[str], str],
    *,
    search_fn: Callable[[str], list] | None = None,
    crawl_fn: Callable[[str], str | None] | None = None,
) -> list[SearchResult]:
    """Search the web for a diploma program and extract skills.

    Args:
        diploma_name: e.g. "Licence Informatique"
        school: e.g. "Université Paul Sabatier"
        year: graduation year (unused in queries but kept for context)
        llm_fn: callable(prompt: str) -> str
        search_fn: callable(query: str) -> list[SearchResult-like]
            Must return objects with .url and .title attributes.
            Defaults to a DuckDuckGo search wrapper.
        crawl_fn: callable(url: str) -> str | None
            Returns page text/markdown.  Defaults to Crawl4AI adapter.

    Returns:
        List of SearchResult with skills populated.
    """
    from app.sources.web_search import SearchResult as WS_SearchResult

    if search_fn is None:
        search_fn = _default_search_fn

    if crawl_fn is None:
        crawl_fn = _default_crawl_fn

    queries = build_search_queries(diploma_name, school)

    # Collect candidate URLs from all queries
    candidate_urls: list[tuple[str, str]] = []  # (url, title)
    seen: set[str] = set()
    for query in queries:
        try:
            results = search_fn(query)
        except Exception:
            continue
        for r in results[:5]:
            url = getattr(r, "url", "")
            title = getattr(r, "title", "")
            if url and url not in seen:
                seen.add(url)
                candidate_urls.append((url, title))

    # Sort by priority (official sources first)
    candidate_urls.sort(key=lambda t: _priority_score(t[0]), reverse=True)
    candidate_urls = candidate_urls[:_MAX_PAGES_PER_DIPLOMA]

    results_out: list[SearchResult] = []
    for url, title in candidate_urls:
        try:
            content = crawl_fn(url)
        except Exception:
            content = None

        if not content:
            results_out.append(SearchResult(
                url=url,
                title=title,
                skills_found=[],
                confidence=0.0,
                source_text="",
            ))
            continue

        skills = extract_skills_from_program(content, diploma_name, llm_fn)
        confidence = min(1.0, len(skills) / 10.0) if skills else 0.0
        results_out.append(SearchResult(
            url=url,
            title=title,
            skills_found=skills,
            confidence=confidence,
            source_text=content[:500],
        ))

    return results_out


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def research_all_diplomas(
    connection: sqlite3.Connection,
    llm_fn: Callable[[str], str],
    *,
    user_id: int = 1,
    search_fn: Callable[[str], list] | None = None,
    crawl_fn: Callable[[str], str | None] | None = None,
) -> ResearchReport:
    """Research all diplomas declared in cv_profile and persist findings.

    Reads education entries from ``cv_profile``, calls
    :func:`search_diploma_program` for each, upserts extracted skills
    into ``user_skills`` with source="diploma_research", and logs every
    research session in ``diploma_research_log``.

    Args:
        connection: SQLite connection to the project database.
        llm_fn: callable(prompt: str) -> str
        user_id: owner whose cv_profile is read. Defaults to 1 for legacy callers.
        search_fn: injectable search callable (for tests).
        crawl_fn: injectable crawl callable (for tests).

    Returns:
        ResearchReport summary.
    """
    report = ResearchReport()

    # Load education entries from cv_profile
    row = connection.execute(
        "SELECT education_entries FROM cv_profile WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    if row is None or not row[0]:
        report.warnings.append("cv_profile is empty — no diplomas to research")
        return report

    try:
        entries = json.loads(row[0])
        if not isinstance(entries, list):
            entries = []
    except (json.JSONDecodeError, TypeError):
        entries = []

    if not entries:
        report.warnings.append("No education entries found in cv_profile")
        return report

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        diploma_name = str(entry.get("degree") or "").strip()
        school = str(entry.get("institution") or entry.get("school") or "").strip()
        year_raw = entry.get("year")
        year: int | None = None
        try:
            year = int(year_raw) if year_raw else None
        except (ValueError, TypeError):
            pass

        if not diploma_name:
            report.warnings.append(f"Skipping education entry with empty degree: {entry}")
            continue

        report.diplomas_processed += 1
        searched_at = datetime.now(timezone.utc).isoformat()

        try:
            sr_list = search_diploma_program(
                diploma_name,
                school,
                year,
                llm_fn,
                search_fn=search_fn,
                crawl_fn=crawl_fn,
            )
        except Exception as exc:
            report.warnings.append(
                f"Research failed for '{diploma_name}': {exc}"
            )
            sr_list = []

        urls_crawled: list[str] = []
        all_skills: list[str] = []
        for sr in sr_list:
            urls_crawled.append(sr.url)
            all_skills.extend(sr.skills_found)
            report.sources.append(sr)

        # Deduplicate skills (case-insensitive)
        seen_skills: set[str] = set()
        deduped: list[str] = []
        for s in all_skills:
            key = s.lower()
            if key not in seen_skills:
                seen_skills.add(key)
                deduped.append(s)

        # Find best URL for evidence (highest confidence)
        best_url: str | None = None
        if sr_list:
            best = max(sr_list, key=lambda r: r.confidence)
            if best.confidence > 0.0:
                best_url = best.url

        # Upsert skills
        new_skills = _upsert_skills(
            connection, deduped, source="diploma_research", evidence_url=best_url
        )
        report.skills_added += new_skills

        # Log this research session
        status = "ok" if sr_list else "no_results"
        connection.execute(
            """
            INSERT INTO diploma_research_log
                (diploma_name, school, searched_at, urls_crawled, skills_extracted, status)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                diploma_name,
                school,
                searched_at,
                json.dumps(urls_crawled),
                json.dumps(deduped),
                status,
            ),
        )
        connection.commit()

    return report


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------

def _upsert_skills(
    connection: sqlite3.Connection,
    skills: list[str],
    *,
    source: str = "diploma_research",
    evidence_url: str | None = None,
) -> int:
    """Upsert skills into user_skills.  Returns count of newly inserted rows."""
    now = datetime.now(timezone.utc).isoformat()
    new_count = 0
    for skill in skills:
        skill = skill.strip()
        if not skill:
            continue
        existing = connection.execute(
            "SELECT id FROM user_skills WHERE skill = ?;", (skill,)
        ).fetchone()
        if existing:
            connection.execute(
                """
                UPDATE user_skills
                SET source = ?, evidence_url = ?, updated_at = ?
                WHERE skill = ? AND source != 'manual';
                """,
                (source, evidence_url, now, skill),
            )
        else:
            connection.execute(
                """
                INSERT INTO user_skills (skill, source, confidence, evidence_url, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (skill, source, 0.7, evidence_url, now, now),
            )
            new_count += 1
    return new_count


# ---------------------------------------------------------------------------
# Default I/O backends (used in production, not in tests)
# ---------------------------------------------------------------------------

def _default_search_fn(query: str) -> list:
    """Use DuckDuckGo via the existing web_search module."""
    from app.sources.web_search import execute_web_searches
    report = execute_web_searches([query], delay_seconds=0.0, max_results_per_query=5)
    return list(report.results)


def _default_crawl_fn(url: str) -> str | None:
    """Fetch a URL via Crawl4AI and return markdown text."""
    from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter
    adapter = Crawl4AIAdapter()
    try:
        result = adapter.fetch(url)
        return result.get("markdown") or result.get("html") or None
    except Exception:
        return None
