from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class CrawlFetchResult:
    url: str
    html: str
    markdown: str = ""
    success: bool = True
    status_code: int | None = None
    error_message: str = ""


class Crawl4AIAdapter:
    """
    Thin adapter around Crawl4AI's current AsyncWebCrawler API.

    Official docs:
    - use AsyncWebCrawler
    - use `await crawler.arun(url=...)`
    """

    def fetch(self, url: str) -> dict[str, Any]:
        return asyncio.run(self._fetch_async(url))

    def fetch_url(
        self,
        url: str,
        *,
        browser_config: Any = None,
        run_config: Any = None,
    ) -> dict[str, Any]:
        return asyncio.run(self._fetch_async(url))

    async def _fetch_async(self, url: str) -> dict[str, Any]:
        from crawl4ai import AsyncWebCrawler

        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(url=url)

        html = self._extract_html(result)
        markdown = self._extract_markdown(result)

        return {
            "url": url,
            "html": html,
            "markdown": markdown,
            "success": bool(getattr(result, "success", True)),
            "status_code": getattr(result, "status_code", None),
            "error_message": getattr(result, "error_message", "") or "",
        }

    def _extract_html(self, result: Any) -> str:
        for attribute_name in ("html", "cleaned_html", "fit_html"):
            value = getattr(result, attribute_name, None)
            if isinstance(value, str) and value.strip():
                return value
        return ""

    def _extract_markdown(self, result: Any) -> str:
        markdown = getattr(result, "markdown", None)

        if isinstance(markdown, str):
            return markdown

        if markdown is not None:
            for attribute_name in ("raw_markdown", "fit_markdown", "markdown"):
                value = getattr(markdown, attribute_name, None)
                if isinstance(value, str) and value.strip():
                    return value

        return ""