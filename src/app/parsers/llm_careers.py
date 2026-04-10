"""LLM-based careers page parser using Ollama.

Extracts job openings from a company's careers page using a local LLM.
Works with HTML or markdown content.  Returns the same ``List[Dict]``
format as the CSS-based parsers so the downstream normalizer/scorer
pipeline is transparent.
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from typing import Any

_SYSTEM_PROMPT = (
    "You are a structured data extraction assistant. You extract job "
    "openings from company careers pages. You ONLY output valid JSON "
    "— no markdown fences, no explanation, no commentary."
)

_EXTRACTION_PROMPT = """\
Extract all job openings from this {company_name} careers page.

Return a JSON array of objects. Each object MUST have these keys:
- "title": job title (string, required)
- "url": direct link to the job posting if available (string or null)
- "location": job location (string or null)
- "remote": remote work info like "remote", "hybrid", "on-site" (string or null)
- "salary": salary info if mentioned (string or null)
- "published": publication date if visible (string or null)
- "snippet": short description or first sentence (string or null)
- "description": best available role description text visible on the page (string or null)

Rules:
- Only include actual job postings, not navigation links or company info.
- If no job openings are found, return an empty array: []
- Output ONLY the JSON array, nothing else.

Page content:
{content}"""


def parse_careers_page(
    content: str,
    company_name: str,
    *,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
) -> list[dict[str, Any]]:
    """Extract job openings from a careers page using a local LLM.

    Args:
        content: Simplified text or markdown of the careers page.
        company_name: Name of the company (used in the prompt).
        model: Ollama model name.
        base_url: Ollama API base URL.

    Returns:
        List of job dicts with keys: title, company, url, location,
        remote, salary, published, snippet, description.
    """
    from app.llm.ollama_client import generate

    if not content or not content.strip():
        return []

    # Truncate very long pages to fit model context comfortably
    max_chars = 12_000
    truncated = content[:max_chars]
    if len(content) > max_chars:
        truncated += "\n[... page truncated ...]"

    prompt = _EXTRACTION_PROMPT.format(
        company_name=company_name,
        content=truncated,
    )

    try:
        raw = generate(
            prompt,
            model=model,
            system=_SYSTEM_PROMPT,
            base_url=base_url,
            temperature=0.1,
        )
    except Exception:
        return []

    jobs = _parse_llm_json(raw)

    # Normalize: add company field, ensure all keys present
    result: list[dict[str, Any]] = []
    for job in jobs:
        title = _safe_str(job.get("title"))
        if not title:
            continue
        result.append({
            "title": title,
            "company": company_name,
            "url": _safe_str(job.get("url")) or None,
            "location": _safe_str(job.get("location")) or None,
            "remote": _safe_str(job.get("remote")) or None,
            "salary": _safe_str(job.get("salary")) or None,
            "published": _safe_str(job.get("published")) or None,
            "snippet": _safe_str(job.get("snippet")) or None,
            "description": _safe_str(job.get("description")) or None,
            "description_source": "careers_page_llm",
        })

    return result


# ---------------------------------------------------------------------------
# HTML simplification
# ---------------------------------------------------------------------------

class _LinkExtractingParser(HTMLParser):
    """Converts HTML to simplified text preserving link URLs."""

    _SKIP_TAGS = frozenset({
        "script", "style", "svg", "noscript", "head",
    })
    _BLOCK_TAGS = frozenset({
        "div", "p", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
        "section", "article", "header", "footer", "nav", "main",
        "table", "thead", "tbody", "ul", "ol", "dl", "dt", "dd",
        "blockquote", "hr", "form", "fieldset",
    })

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._skip_depth = 0
        self._href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        if tag_lower in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag_lower in self._BLOCK_TAGS:
            self._parts.append("\n")
        if tag_lower == "a":
            href = dict(attrs).get("href")
            if href and not href.startswith(("javascript:", "#", "mailto:")):
                self._href = href

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower in self._SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag_lower == "a" and self._href:
            self._parts.append(f" ({self._href})")
            self._href = None
        if tag_lower in self._BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        self._parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        # Collapse blank lines
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        # Collapse horizontal whitespace
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.split("\n")]
        return "\n".join(lines).strip()


def simplify_html_for_llm(html: str) -> str:
    """Convert HTML to simplified text suitable for LLM input.

    Preserves link URLs in ``(url)`` format after anchor text.
    Strips scripts, styles, and other non-content elements.
    """
    parser = _LinkExtractingParser()
    parser.feed(html)
    return parser.get_text()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _safe_str(value: Any) -> str:
    """Coerce a value to a stripped string, returning '' for None/non-str."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return str(value).strip()
    return value.strip()


def _parse_llm_json(text: str) -> list[dict]:
    """Best-effort extraction of a JSON array from LLM output."""
    # Strip qwen3 thinking tags
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = text.strip()

    # Strip markdown code fences
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    text = text.strip()

    # Try direct parse
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            return [parsed]
        return []
    except json.JSONDecodeError:
        pass

    # Try to find a JSON array in the text
    match = re.search(r"\[.*\]", text, flags=re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group())
            if isinstance(parsed, list):
                return [item for item in parsed if isinstance(item, dict)]
        except json.JSONDecodeError:
            pass

    return []
