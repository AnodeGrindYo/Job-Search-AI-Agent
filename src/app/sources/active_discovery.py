"""Active discovery orchestrator — LLM-driven autonomous source discovery.

Combines the LLM search query generator, web search, and LLM classifier
into a single pipeline that finds NEW job-related websites not already
in the source registry.

Pipeline:
  1. Load current registry state.
  2. Ask LLM to generate targeted search queries.
  3. Execute web searches (DuckDuckGo HTML).
  4. Run LLM classifier on each discovered URL.
  5. Persist enriched candidates to source_candidates table.
  6. Return a summary report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class DiscoveryCandidate:
    """A single candidate discovered during active discovery."""
    url: str
    title: str
    snippet: str
    llm_site_type: str
    llm_relevance_score: float
    llm_geographic_scope: str
    llm_geographic_focus: str | None
    llm_resource_focus: str
    llm_has_relevant_job_listings: bool
    llm_reasoning: str
    persisted: bool = False


@dataclass(frozen=True, slots=True)
class ActiveDiscoveryReport:
    """Summary of an active discovery run."""
    queries_generated: int
    queries_searched: int
    urls_found: int
    urls_classified: int
    candidates_persisted: int
    candidates_skipped: int
    errors: tuple[str, ...]
    candidates: tuple[DiscoveryCandidate, ...]
    rescue_queries_generated: int = 0
    rescue_urls_found: int = 0
    discovery_session_id: str | None = None


def run_active_discovery(
    sources,
    *,
    model: str = "qwen3:8b",
    generate_fn=None,
    fetch_fn=None,
    classify_fn=None,
    persist_fn=None,
    limit_queries: int | None = None,
    delay_seconds: float = 2.0,
    max_results_per_query: int = 15,
    min_relevance: float = 0.0,
    dry_run: bool = False,
    verbose: bool = False,
    feedback=None,
    query_seeds: list[str] | tuple[str, ...] | None = None,
    discovery_session_id: str | None = None,
) -> ActiveDiscoveryReport:
    """Run the full active discovery pipeline.

    Args:
        sources: Iterable of SourceRecord-like objects (need ``root_url``
            and ``source_type`` attributes).
        model: Ollama model name for query generation and classification.
        generate_fn: Callable(prompt, model=...) -> str for LLM calls.
            Defaults to ``ollama_client.generate``.
        fetch_fn: Callable(url) -> str|None for web fetches.
            Defaults to ``web_search._default_fetch``.
        classify_fn: Callable matching
            ``classify_source_with_llm(url, *, page_content, link_text, model)``
            signature. Defaults to the real classifier.
        persist_fn: Callable(candidate_kwargs) -> bool.
            Receives a dict of keyword arguments suitable for
            ``upsert_source_candidate`` and returns True if a new row was
            created. If None (or ``dry_run``), no persistence occurs.
        limit_queries: Maximum number of queries to generate / search.
        delay_seconds: Pause between web searches for rate limiting.
        max_results_per_query: Maximum results per search query.
        min_relevance: Minimum LLM relevance score to persist a candidate.
        dry_run: If True, skip persistence entirely.
        query_seeds: Optional explicit search queries. When provided, these
            replace LLM query generation and make discovery profile-driven.

    Returns:
        ActiveDiscoveryReport with full pipeline statistics.
    """
    import sys
    from app.sources.query_generator import (
        build_registry_context,
        generate_discovery_queries,
        generate_rescue_queries,
        SearchSessionSummary,
    )
    from app.sources.web_search import execute_web_searches, reformulate_query

    def _log(msg: str) -> None:
        if verbose:
            print(msg, file=sys.stderr, flush=True)

    errors: list[str] = []
    candidates: list[DiscoveryCandidate] = []
    persisted_count = 0
    skipped_count = 0

    # --- Step 1: Build registry context ---
    _log("[1/6] Building registry context...")
    context = build_registry_context(list(sources))
    _log(f"       {context.total_sources} sources, {len(context.known_domains)} known domains")

    # --- Step 2: Generate or inject search queries ---
    if query_seeds is not None:
        _log("[2/6] Loading profile-derived search queries...")
        queries = [str(query).strip() for query in query_seeds if str(query).strip()]
    else:
        _log(f"[2/6] Generating search queries via LLM ({model})...")
        try:
            queries = generate_discovery_queries(
                context, model=model, generate_fn=generate_fn, feedback=feedback,
            )
        except Exception as exc:
            _log(f"       ERROR: {exc}")
            errors.append(f"Query generation failed: {exc}")
            return ActiveDiscoveryReport(
                queries_generated=0,
                queries_searched=0,
                urls_found=0,
                urls_classified=0,
                candidates_persisted=0,
                candidates_skipped=0,
                errors=tuple(errors),
                candidates=(),
                discovery_session_id=discovery_session_id,
            )

    if limit_queries is not None and limit_queries > 0:
        queries = queries[:limit_queries]

    queries_generated = len(queries)
    for i, q in enumerate(queries, 1):
        _log(f"       Query {i}: {q}")

    # --- Step 3: Execute web searches ---
    _log(f"[3/6] Searching DuckDuckGo ({queries_generated} queries, {delay_seconds}s delay)...")

    # Build reformulation closure when LLM is available
    _reformulate_fn = None
    if generate_fn is not None and query_seeds is None:
        def _reformulate_fn(failed_query: str) -> list[str]:
            _log(f"       → Reformulating: {failed_query!r}")
            alts = reformulate_query(
                failed_query, generate_fn=generate_fn, model=model,
            )
            for a in alts:
                _log(f"         alt: {a}")
            return alts

    search_report = execute_web_searches(
        queries,
        fetch_fn=fetch_fn,
        reformulate_fn=_reformulate_fn,
        delay_seconds=delay_seconds,
        max_results_per_query=max_results_per_query,
    )

    urls_found = search_report.unique_urls
    _log(f"       Found {urls_found} unique URLs")
    if search_report.reformulations_attempted:
        _log(
            f"       Reformulations: {search_report.reformulations_successful}"
            f"/{search_report.reformulations_attempted} successful"
        )

    # Filter out known domains
    known_domains = set(context.known_domains)
    novel_results = []
    seen_urls = set()
    for result in search_report.results:
        from urllib.parse import urlparse
        domain = (urlparse(result.url).hostname or "").lower()
        if domain and domain not in known_domains and result.url not in seen_urls:
            novel_results.append(result)
            seen_urls.add(result.url)
    _log(f"       {len(novel_results)} novel URLs after filtering known domains")

    # Track novel domains found so far for rescue summary
    novel_domains = set()
    for r in novel_results:
        from urllib.parse import urlparse as _up
        d = (_up(r.url).hostname or "").lower()
        if d:
            novel_domains.add(d)

    # --- Step 3b: Rescue queries (post-cycle reflection) ---
    rescue_queries_generated = 0
    rescue_urls_found = 0

    if generate_fn is not None and query_seeds is None:
        _log("[4/6] Post-cycle reflection — generating rescue queries...")

        # Build summary of what the initial search found
        queries_with_results: list[str] = []
        queries_without_results: list[str] = []
        for q in queries:
            matching = [r for r in search_report.results
                        if q.lower() in (r.title or "").lower()
                        or q.lower() in (r.snippet or "").lower()]
            if matching:
                queries_with_results.append(q)
            else:
                queries_without_results.append(q)
        # Simple heuristic: if total results are proportional, distribute
        # queries evenly; for precision, use per-query tracking if available.
        # Fallback: if we can't tell, mark all as "with results" when we have
        # results and none as "without" (conservative).
        if not queries_with_results and not queries_without_results:
            if search_report.total_results > 0:
                queries_with_results = list(queries)
            else:
                queries_without_results = list(queries)

        session_summary = SearchSessionSummary(
            queries_with_results=tuple(queries_with_results),
            queries_without_results=tuple(queries_without_results),
            site_types_found={},  # not yet classified at this stage
            total_novel_urls=len(novel_results),
            domains_found=tuple(sorted(novel_domains)),
        )

        try:
            rescue_queries = generate_rescue_queries(
                session_summary, context,
                model=model, generate_fn=generate_fn,
            )
            rescue_queries_generated = len(rescue_queries)
            for i, rq in enumerate(rescue_queries, 1):
                _log(f"       Rescue query {i}: {rq}")

            if rescue_queries:
                rescue_report = execute_web_searches(
                    rescue_queries,
                    fetch_fn=fetch_fn,
                    reformulate_fn=_reformulate_fn,
                    delay_seconds=delay_seconds,
                    max_results_per_query=max_results_per_query,
                )
                # Merge rescue results into novel_results
                for result in rescue_report.results:
                    rd = (urlparse(result.url).hostname or "").lower()
                    if (rd and rd not in known_domains
                            and result.url not in seen_urls):
                        novel_results.append(result)
                        seen_urls.add(result.url)
                        rescue_urls_found += 1

                _log(f"       Rescue: {rescue_urls_found} new novel URLs from {rescue_queries_generated} rescue queries")
        except Exception as exc:
            _log(f"       Rescue query generation failed: {exc}")
            errors.append(f"Rescue query generation failed: {exc}")

    # --- Step 4: Classify each novel URL via LLM ---
    if classify_fn is None:
        from app.sources.llm_classifier import classify_source_with_llm
        classify_fn = classify_source_with_llm

    urls_classified = 0
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _log(f"[5/6] Classifying {len(novel_results)} URLs via LLM...")

    for idx, result in enumerate(novel_results, 1):
        _log(f"       [{idx}/{len(novel_results)}] {result.url}")
        try:
            classification = classify_fn(
                result.url,
                page_content=result.snippet,
                link_text=result.title,
                model=model,
            )
            urls_classified += 1
            _log(f"         → {classification.site_type} | relevance={classification.relevance_score:.2f} | {classification.geographic_scope}")
        except Exception as exc:
            _log(f"         → ERROR: {exc}")
            errors.append(f"Classification failed for {result.url}: {exc}")
            continue

        # Apply relevance filter
        if classification.relevance_score < min_relevance:
            skipped_count += 1
            candidate = DiscoveryCandidate(
                url=result.url,
                title=result.title,
                snippet=result.snippet,
                llm_site_type=classification.site_type,
                llm_relevance_score=classification.relevance_score,
                llm_geographic_scope=classification.geographic_scope,
                llm_geographic_focus=classification.geographic_focus,
                llm_resource_focus=classification.resource_focus,
                llm_has_relevant_job_listings=classification.has_relevant_job_listings,
                llm_reasoning=classification.reasoning,
                persisted=False,
            )
            candidates.append(candidate)
            continue

        # --- Step 5: Persist if not dry-run ---
        was_persisted = False
        if not dry_run and persist_fn is not None:
            _log(f"         → Persisting...")
            try:
                was_persisted = persist_fn(
                    discovered_url=result.url,
                    source_name=result.title[:200] if result.title else None,
                    source_type_candidate=classification.site_type,
                    access_mode_candidate="html",
                    discovery_method="llm_web_search",
                    discovery_query=result.snippet[:500] if result.snippet else None,
                    domain=None,
                    title_hint=result.title[:500] if result.title else None,
                    description_hint=classification.reasoning[:500] if classification.reasoning else None,
                    confidence_score=classification.relevance_score,
                    is_promotable=classification.relevance_score >= 0.5,
                    promotion_reason=classification.reasoning[:500] if classification.relevance_score >= 0.5 else None,
                    rejection_reason=classification.reasoning[:500] if classification.relevance_score < 0.5 else None,
                    discovery_session_id=discovery_session_id,
                    llm_score=classification.relevance_score,
                    llm_reasoning=classification.reasoning,
                    llm_site_type=classification.site_type,
                    llm_geographic_scope=classification.geographic_scope,
                    llm_geographic_focus=classification.geographic_focus,
                    llm_resource_focus=classification.resource_focus,
                    llm_assessed_at=now_iso,
                )
                if was_persisted:
                    persisted_count += 1
                    _log(f"         → PERSISTED (new)")
                else:
                    _log(f"         → already known")
            except Exception as exc:
                _log(f"         → PERSIST ERROR: {exc}")
                errors.append(f"Persist failed for {result.url}: {exc}")

        candidate = DiscoveryCandidate(
            url=result.url,
            title=result.title,
            snippet=result.snippet,
            llm_site_type=classification.site_type,
            llm_relevance_score=classification.relevance_score,
            llm_geographic_scope=classification.geographic_scope,
            llm_geographic_focus=classification.geographic_focus,
            llm_resource_focus=classification.resource_focus,
            llm_has_relevant_job_listings=classification.has_relevant_job_listings,
            llm_reasoning=classification.reasoning,
            persisted=was_persisted,
        )
        candidates.append(candidate)

    _log(f"[6/6] Done. {persisted_count} persisted, {skipped_count} skipped, {len(errors)} errors.")

    return ActiveDiscoveryReport(
        queries_generated=queries_generated,
        queries_searched=search_report.queries_executed,
        urls_found=urls_found,
        urls_classified=urls_classified,
        candidates_persisted=persisted_count,
        candidates_skipped=skipped_count,
        errors=tuple(errors),
        candidates=tuple(candidates),
        rescue_queries_generated=rescue_queries_generated,
        rescue_urls_found=rescue_urls_found,
        discovery_session_id=discovery_session_id,
    )
