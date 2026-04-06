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


def execute_web_searches(
    queries: list[str],
    *,
    fetch_fn=None,
    delay_seconds: float = 2.0,
    max_results_per_query: int = 15,
) -> WebSearchReport:
    """Execute web searches for a list of queries and collect results.

    Args:
        queries: Search query strings.
        fetch_fn: Callable(url) -> str|None. Defaults to a real HTTP fetch.
        delay_seconds: Pause between queries for rate limiting.
        max_results_per_query: Max results to keep per query.

    Returns:
        WebSearchReport with deduplicated results.
    """
    if fetch_fn is None:
        fetch_fn = _default_fetch

    all_results: list[SearchResult] = []
    seen_urls: set[str] = set()
    queries_executed = 0

    for i, query in enumerate(queries):
        if i > 0 and delay_seconds > 0:
            time.sleep(delay_seconds)

        search_url = build_duckduckgo_url(query)
        html = fetch_fn(search_url)
        if html is None:
            continue

        queries_executed += 1
        results = parse_duckduckgo_html(html)

        for result in results[:max_results_per_query]:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                all_results.append(result)

    return WebSearchReport(
        queries_executed=queries_executed,
        total_results=len(all_results),
        unique_urls=len(seen_urls),
        results=tuple(all_results),
    )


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
