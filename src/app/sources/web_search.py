"""Web search integration for autonomous source discovery.

Fetches search engine results pages (DuckDuckGo HTML) to find new
job-related websites.  No API key required.

All network I/O is abstracted behind a ``fetch_fn`` callable so that
tests can inject mocked responses without hitting the network.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from urllib.parse import quote_plus, urljoin, urlparse


@dataclass(frozen=True, slots=True)
class SearchResult:
    """A single result extracted from a search engine results page."""
    url: str
    title: str
    snippet: str


def build_duckduckgo_url(query: str) -> str:
    """Build a DuckDuckGo HTML search URL for the given query."""
    return f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"


def parse_duckduckgo_html(html: str) -> list[SearchResult]:
    """Extract search results from DuckDuckGo HTML response.

    Uses simple regex parsing to avoid requiring an HTML parser dependency.
    """
    results: list[SearchResult] = []
    seen_urls: set[str] = set()

    # DuckDuckGo HTML results are in <a class="result__a" href="...">
    for match in re.finditer(
        r'<a\s+[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        html,
        re.IGNORECASE | re.DOTALL,
    ):
        raw_url = match.group(1).strip()
        title = re.sub(r"<[^>]+>", "", match.group(2)).strip()

        # DuckDuckGo sometimes wraps URLs in a redirect
        url = _extract_real_url(raw_url)
        if not url:
            continue

        # Deduplicate
        parsed = urlparse(url)
        domain = (parsed.hostname or "").lower()
        if not domain or url in seen_urls:
            continue
        seen_urls.add(url)

        # Skip DuckDuckGo's own pages
        if "duckduckgo.com" in domain:
            continue

        results.append(SearchResult(url=url, title=title, snippet=""))

    # Also try to extract snippets from result__snippet spans
    snippet_map: dict[str, str] = {}
    for match in re.finditer(
        r'<a\s+[^>]*class="result__snippet"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        html,
        re.IGNORECASE | re.DOTALL,
    ):
        raw_url = _extract_real_url(match.group(1).strip())
        if raw_url:
            snippet_text = re.sub(r"<[^>]+>", "", match.group(2)).strip()
            snippet_map[raw_url] = snippet_text

    # Merge snippets into results
    if snippet_map:
        results = [
            SearchResult(
                url=r.url,
                title=r.title,
                snippet=snippet_map.get(r.url, r.snippet),
            )
            for r in results
        ]

    return results


def _extract_real_url(ddg_url: str) -> str | None:
    """Extract the real URL from a DuckDuckGo redirect URL.

    DuckDuckGo sometimes wraps results in:
    //duckduckgo.com/l/?uddg=<encoded_url>&...
    """
    if "uddg=" in ddg_url:
        from urllib.parse import parse_qs, urlparse as _urlparse
        parsed = _urlparse(ddg_url)
        params = parse_qs(parsed.query)
        uddg = params.get("uddg", [None])[0]
        if uddg:
            return uddg
    # Direct URL
    if ddg_url.startswith("http"):
        return ddg_url
    if ddg_url.startswith("//"):
        return f"https:{ddg_url}"
    return None


@dataclass(frozen=True, slots=True)
class WebSearchReport:
    """Summary of a web search run."""
    queries_executed: int
    total_results: int
    unique_urls: int
    results: tuple[SearchResult, ...]
    reformulations_attempted: int = 0
    reformulations_successful: int = 0


def reformulate_query(
    failed_query: str,
    *,
    generate_fn=None,
    model: str = "qwen3:8b",
) -> list[str]:
    """Ask the LLM to reformulate a search query that returned no results.

    Returns up to 3 alternative queries. Returns an empty list on error.
    """
    if generate_fn is None:
        return []

    prompt = (
        "The following web search query returned zero results:\n"
        f"  \"{failed_query}\"\n\n"
        "Generate 3 alternative search queries that are likely to find "
        "relevant results. Try different keywords, synonyms, broader or "
        "narrower scope, and different phrasings.\n\n"
        "Return ONLY a JSON array of 3 strings, nothing else.\n"
        "Example: [\"query one\", \"query two\", \"query three\"]"
    )

    try:
        import json
        raw = generate_fn(prompt, model=model)
        # Strip markdown code fences and thinking tags if present
        text = raw.strip()
        if "<think>" in text:
            idx = text.rfind("</think>")
            if idx != -1:
                text = text[idx + len("</think>"):].strip()
        text = text.strip("`").strip()
        if text.startswith("json"):
            text = text[4:].strip()

        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(q).strip() for q in parsed if str(q).strip()][:3]
    except Exception:
        pass
    return []


def execute_web_searches(
    queries: list[str],
    *,
    fetch_fn=None,
    search_fn=None,
    reformulate_fn=None,
    delay_seconds: float = 2.0,
    max_results_per_query: int = 15,
) -> WebSearchReport:
    """Execute web searches for a list of queries and collect results.

    Args:
        queries: Search query strings.
        fetch_fn: Callable(url) -> str|None for HTML fetch+parse path.
            Used by tests to inject mocked HTML responses.
        search_fn: Callable(query) -> list[SearchResult].  Takes
            precedence over *fetch_fn*.  When neither is supplied the
            default implementation tries the ``duckduckgo_search``
            library, falling back to raw HTML fetch.
        reformulate_fn: Callable(failed_query) -> list[str].  When a
            query returns zero results and this is provided, it is called
            to get alternative queries which are then retried.
        delay_seconds: Pause between queries for rate limiting.
        max_results_per_query: Max results to keep per query.

    Returns:
        WebSearchReport with deduplicated results.
    """
    if search_fn is None and fetch_fn is None:
        search_fn = _default_ddgs_search

    all_results: list[SearchResult] = []
    seen_urls: set[str] = set()
    queries_executed = 0
    reformulations_attempted = 0
    reformulations_successful = 0

    def _run_query(query: str) -> list[SearchResult] | None:
        """Run a single search query. Returns None if the fetch failed."""
        if search_fn is not None:
            return search_fn(query)
        search_url = build_duckduckgo_url(query)
        html = fetch_fn(search_url)
        if html is None:
            return None
        return parse_duckduckgo_html(html)

    for i, query in enumerate(queries):
        if i > 0 and delay_seconds > 0:
            time.sleep(delay_seconds)

        results = _run_query(query)
        if results is None:
            continue
        queries_executed += 1

        # --- LLM reformulation on zero results ---
        if not results and reformulate_fn is not None:
            reformulations_attempted += 1
            alt_queries = reformulate_fn(query)
            for alt_q in alt_queries:
                if delay_seconds > 0:
                    time.sleep(delay_seconds)
                alt_results = _run_query(alt_q)
                if alt_results is None:
                    continue
                queries_executed += 1
                if alt_results:
                    results = alt_results
                    reformulations_successful += 1
                    break

        for result in results[:max_results_per_query]:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                all_results.append(result)

    return WebSearchReport(
        queries_executed=queries_executed,
        total_results=len(all_results),
        unique_urls=len(seen_urls),
        results=tuple(all_results),
        reformulations_attempted=reformulations_attempted,
        reformulations_successful=reformulations_successful,
    )


def _default_ddgs_search(query: str) -> list[SearchResult]:
    """Default search using the maintained DDGS client.

    Falls back to the legacy package name and then to raw HTML fetch if the
    client library is unavailable.
    """
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            # Fallback: build URL, fetch HTML, parse
            html = _default_fetch(build_duckduckgo_url(query))
            if html is None:
                return []
            return parse_duckduckgo_html(html)

    results: list[SearchResult] = []
    try:
        ddgs = DDGS()
        for r in ddgs.text(query, max_results=20):
            url = r.get("href", "")
            if not url:
                continue
            results.append(SearchResult(
                url=url,
                title=r.get("title", ""),
                snippet=r.get("body", ""),
            ))
    except Exception:
        return []
    return results


def _default_fetch(url: str) -> str | None:
    """Default HTTP fetch using urllib (standard library only)."""
    import urllib.request

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None
