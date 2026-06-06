"""LLM-driven search query generator for autonomous source discovery.

Given the current state of the source registry (known sites, types, gaps),
asks the local LLM to generate targeted web search queries to find NEW
job boards, career sites, and hiring pages not already in the registry.
"""

from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RegistryContext:
    """Summarised state of the source registry for prompt context."""
    known_domains: tuple[str, ...]
    source_types: dict[str, int]
    total_sources: int


@dataclass(frozen=True, slots=True)
class YieldFeedback:
    """Performance feedback from previously crawled sources."""
    top_sources: tuple[tuple[str, float], ...]  # (domain, yield_score)
    low_sources: tuple[tuple[str, float], ...]  # (domain, yield_score)
    gaps: tuple[str, ...]  # identified coverage gaps


def build_registry_context(
    sources: list | tuple,
) -> RegistryContext:
    """Build a RegistryContext from a list of SourceRecord-like objects."""
    domains: list[str] = []
    type_counts: dict[str, int] = {}
    for src in sources:
        if getattr(src, "root_url", None):
            from urllib.parse import urlparse
            host = urlparse(src.root_url).hostname or ""
            if host:
                domains.append(host.lower())
        st = getattr(src, "source_type", "unknown")
        type_counts[st] = type_counts.get(st, 0) + 1
    return RegistryContext(
        known_domains=tuple(sorted(set(domains))),
        source_types=type_counts,
        total_sources=len(sources),
    )


def _build_feedback_section(feedback: YieldFeedback | None) -> str:
    """Build the optional feedback section of the prompt."""
    if feedback is None:
        return ""

    parts: list[str] = []

    if feedback.top_sources:
        lines = [f"  - {domain} (yield: {score:.0%})" for domain, score in feedback.top_sources]
        parts.append("Top-performing sources (find MORE sites like these):\n" + "\n".join(lines))

    if feedback.low_sources:
        lines = [f"  - {domain} (yield: {score:.0%})" for domain, score in feedback.low_sources]
        parts.append("Low-performing sources (AVOID similar sites):\n" + "\n".join(lines))

    if feedback.gaps:
        parts.append("Coverage gaps to fill:\n" + "\n".join(f"  - {g}" for g in feedback.gaps))

    if not parts:
        return ""
    return "\n\n" + "\n\n".join(parts) + "\n"


def _build_query_generation_prompt(
    context: RegistryContext,
    feedback: YieldFeedback | None = None,
) -> str:
    """Build the prompt sent to the LLM for query generation."""
    known_list = ", ".join(context.known_domains[:50]) if context.known_domains else "(none)"
    type_summary = ", ".join(
        f"{k}: {v}" for k, v in sorted(context.source_types.items())
    ) if context.source_types else "(none)"

    feedback_section = _build_feedback_section(feedback)

    return f"""You are helping expand a job search source registry.

Currently known sites ({context.total_sources} total):
{known_list}

Source type distribution: {type_summary}
{feedback_section}
Generate exactly 10 search queries to find NEW job boards, career sites,
or company hiring pages that we don't already know about.

Focus on:
- Any professional role category (tech, data, business, creative, etc.)
- Any geography or remote-first companies
- Generalist and specialist job boards not yet known
- ESN and consulting companies
- Startup ecosystems and company career pages
- French and international job markets (emploi, recrutement)

Each query should be specific enough to find actual job-listing sites,
not generic informational pages.

Return a JSON array of exactly 10 query strings. Example format:
["job board emploi France", "remote jobs board developer", ...]

Return ONLY the JSON array, no other text."""


def parse_query_response(response: str) -> list[str]:
    """Parse the LLM response into a list of query strings.

    Tries JSON parsing first, then falls back to line-by-line extraction.
    """
    text = response.strip()

    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    # Try JSON parse
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(q).strip() for q in parsed if str(q).strip()]
    except (json.JSONDecodeError, ValueError):
        pass

    # Fallback: extract lines that look like queries
    queries: list[str] = []
    for line in text.split("\n"):
        line = line.strip().strip("-").strip("*").strip()
        # Remove numbering like "1. " or "1) "
        if line and line[0].isdigit():
            for sep in (". ", ") ", "- "):
                idx = line.find(sep)
                if idx != -1 and idx < 4:
                    line = line[idx + len(sep):].strip()
                    break
        # Remove surrounding quotes
        if len(line) >= 2 and line[0] in ('"', "'") and line[-1] == line[0]:
            line = line[1:-1].strip()
        if line and len(line) > 5:
            queries.append(line)
    return queries


def generate_discovery_queries(
    context: RegistryContext,
    *,
    model: str = "qwen3:8b",
    generate_fn=None,
    feedback: YieldFeedback | None = None,
) -> list[str]:
    """Ask the LLM to generate search queries for discovering new sources.

    Args:
        context: Current registry state summary.
        model: Ollama model name.
        generate_fn: Optional callable(prompt, model=...) -> str.
            Defaults to ``ollama_client.generate``.
        feedback: Optional yield feedback from previously crawled sources.

    Returns:
        A list of search query strings (typically 10).
    """
    if generate_fn is None:
        from app.llm.ollama_client import generate
        generate_fn = generate

    prompt = _build_query_generation_prompt(context, feedback=feedback)
    response = generate_fn(prompt, model=model)
    return parse_query_response(response)


# ------------------------------------------------------------------
# Rescue query generation (post-cycle reflection)
# ------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class SearchSessionSummary:
    """Summary of a completed search session for LLM reflection."""
    queries_with_results: tuple[str, ...]
    queries_without_results: tuple[str, ...]
    site_types_found: dict[str, int]
    total_novel_urls: int
    domains_found: tuple[str, ...]


def _build_rescue_prompt(
    summary: SearchSessionSummary,
    context: RegistryContext,
) -> str:
    """Build the prompt for rescue query generation."""
    worked = "\n".join(f"  - {q}" for q in summary.queries_with_results) or "  (none)"
    failed = "\n".join(f"  - {q}" for q in summary.queries_without_results) or "  (none)"
    types = ", ".join(
        f"{k}: {v}" for k, v in sorted(summary.site_types_found.items())
    ) if summary.site_types_found else "(none yet)"
    domains = ", ".join(summary.domains_found[:30]) if summary.domains_found else "(none)"
    known = ", ".join(context.known_domains[:30]) if context.known_domains else "(none)"

    return f"""You are helping expand a job search source registry.

A search session just completed with these results:

Queries that found results:
{worked}

Queries that found NO results:
{failed}

Total novel URLs found: {summary.total_novel_urls}
Site types discovered so far: {types}
New domains found this session: {domains}
Already known domains: {known}

Analyze the gaps:
- What types of sites are MISSING? (e.g. freelance platforms, ESN career pages, startup job boards, regional boards)
- What geographies or specialties were underserved?
- What reformulations of failed queries might work?

Generate exactly 5 "rescue" search queries to fill the identified gaps.
Each query should target a specific gap and be different from the queries already tried.

Return ONLY a JSON array of 5 query strings, no other text.
Example: ["rescue query 1", "rescue query 2", ...]"""


def generate_rescue_queries(
    summary: SearchSessionSummary,
    context: RegistryContext,
    *,
    model: str = "qwen3:8b",
    generate_fn=None,
) -> list[str]:
    """Ask the LLM to generate rescue queries based on search session results.

    Args:
        summary: Summary of the completed search session.
        context: Current registry state summary.
        model: Ollama model name.
        generate_fn: Optional callable(prompt, model=...) -> str.

    Returns:
        A list of rescue query strings (typically 5).
    """
    if generate_fn is None:
        from app.llm.ollama_client import generate
        generate_fn = generate

    prompt = _build_rescue_prompt(summary, context)
    response = generate_fn(prompt, model=model)
    return parse_query_response(response)


def build_yield_feedback(
    sources,
    *,
    top_n: int = 5,
    low_n: int = 5,
    gaps: tuple[str, ...] = (),
) -> YieldFeedback:
    """Build a ``YieldFeedback`` from a list of source records.

    *sources* can be any iterable of objects with ``root_url`` (str) and
    ``yield_score`` (float | None) attributes (e.g. ``SourceRecord``).

    Args:
        sources: Iterable of source records with yield data.
        top_n: Number of top-performing sources to include.
        low_n: Number of low-performing sources to include.
        gaps: Manually specified coverage gaps.

    Returns:
        A ``YieldFeedback`` instance ready to pass to
        ``generate_discovery_queries``.
    """
    from urllib.parse import urlparse

    scored = []
    for src in sources:
        ys = getattr(src, "yield_score", None)
        url = getattr(src, "root_url", None) or ""
        if ys is not None and url:
            domain = urlparse(url).netloc or url
            scored.append((domain, float(ys)))

    scored.sort(key=lambda t: t[1], reverse=True)

    top = tuple(scored[:top_n]) if scored else ()
    low = tuple(scored[-low_n:]) if scored else ()

    return YieldFeedback(top_sources=top, low_sources=low, gaps=gaps)
