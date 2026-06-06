"""Tests for INIT-0061d: LLM Search Query Generator.

All tests use mocked LLM — no live Ollama required.
"""

from __future__ import annotations

import json
import unittest
from dataclasses import dataclass

from app.sources.query_generator import (
    RegistryContext,
    build_registry_context,
    generate_discovery_queries,
    parse_query_response,
    _build_query_generation_prompt,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_JSON_RESPONSE = json.dumps([
    "toulouse emploi développeur",
    "site recrutement IA France",
    "remote developer jobs europe board",
    "ESN recrutement Occitanie",
    "startup hiring toulouse tech",
    "offres emploi python machine learning france",
    "job board intelligence artificielle",
    "freelance développeur toulouse",
    "carrieres ingenieur logiciel occitanie",
    "plateforme recrutement tech remote",
])


SAMPLE_MARKDOWN_RESPONSE = """```json
["query one", "query two", "query three"]
```"""


SAMPLE_NUMBERED_RESPONSE = """Here are 10 queries:
1. toulouse emploi développeur
2. site recrutement IA France
3. remote developer jobs europe
4. ESN recrutement Occitanie
5. startup hiring toulouse
"""


@dataclass(frozen=True)
class FakeSource:
    root_url: str | None
    source_type: str


# ---------------------------------------------------------------------------
# RegistryContext tests
# ---------------------------------------------------------------------------


class TestBuildRegistryContext(unittest.TestCase):
    def test_empty_registry(self) -> None:
        ctx = build_registry_context([])
        self.assertEqual(ctx.total_sources, 0)
        self.assertEqual(ctx.known_domains, ())
        self.assertEqual(ctx.source_types, {})

    def test_with_sources(self) -> None:
        sources = [
            FakeSource(root_url="https://example.com/jobs", source_type="job_board"),
            FakeSource(root_url="https://remote.io/careers", source_type="job_board"),
            FakeSource(root_url=None, source_type="careers_site"),
        ]
        ctx = build_registry_context(sources)
        self.assertEqual(ctx.total_sources, 3)
        self.assertEqual(len(ctx.known_domains), 2)
        self.assertIn("example.com", ctx.known_domains)
        self.assertIn("remote.io", ctx.known_domains)
        self.assertEqual(ctx.source_types["job_board"], 2)
        self.assertEqual(ctx.source_types["careers_site"], 1)

    def test_deduplicates_domains(self) -> None:
        sources = [
            FakeSource(root_url="https://example.com/a", source_type="job_board"),
            FakeSource(root_url="https://example.com/b", source_type="job_board"),
        ]
        ctx = build_registry_context(sources)
        self.assertEqual(len(ctx.known_domains), 1)


# ---------------------------------------------------------------------------
# Prompt building tests
# ---------------------------------------------------------------------------


class TestBuildPrompt(unittest.TestCase):
    def test_prompt_includes_known_domains(self) -> None:
        ctx = RegistryContext(
            known_domains=("example.com", "remote.io"),
            source_types={"job_board": 2},
            total_sources=2,
        )
        prompt = _build_query_generation_prompt(ctx)
        self.assertIn("example.com", prompt)
        self.assertIn("remote.io", prompt)
        self.assertIn("2 total", prompt)

    def test_prompt_handles_empty_registry(self) -> None:
        ctx = RegistryContext(
            known_domains=(),
            source_types={},
            total_sources=0,
        )
        prompt = _build_query_generation_prompt(ctx)
        self.assertIn("(none)", prompt)
        self.assertIn("0 total", prompt)

    def test_prompt_mentions_focus_areas(self) -> None:
        ctx = RegistryContext(
            known_domains=(),
            source_types={},
            total_sources=0,
        )
        prompt = _build_query_generation_prompt(ctx)
        # Prompt must be generic — no hardcoded Toulouse or tech-only bias.
        self.assertNotIn("Toulouse", prompt)
        self.assertIn("ESN", prompt)
        self.assertIn("JSON array", prompt)
        self.assertIn("job boards", prompt)


# ---------------------------------------------------------------------------
# Response parsing tests
# ---------------------------------------------------------------------------


class TestParseQueryResponse(unittest.TestCase):
    def test_valid_json_array(self) -> None:
        queries = parse_query_response(SAMPLE_JSON_RESPONSE)
        self.assertEqual(len(queries), 10)
        self.assertEqual(queries[0], "toulouse emploi développeur")

    def test_markdown_code_fence(self) -> None:
        queries = parse_query_response(SAMPLE_MARKDOWN_RESPONSE)
        self.assertEqual(len(queries), 3)
        self.assertEqual(queries[0], "query one")

    def test_numbered_list_fallback(self) -> None:
        queries = parse_query_response(SAMPLE_NUMBERED_RESPONSE)
        self.assertGreaterEqual(len(queries), 5)
        self.assertIn("toulouse emploi développeur", queries)

    def test_empty_response(self) -> None:
        queries = parse_query_response("")
        self.assertEqual(queries, [])

    def test_quoted_items_stripped(self) -> None:
        resp = '"hello query"\n"another one"'
        queries = parse_query_response(resp)
        self.assertIn("hello query", queries)

    def test_short_lines_filtered_in_fallback(self) -> None:
        # Short lines are only filtered in the line-by-line fallback path
        resp = "1. ok\n2. ab\n3. a real query here\n4. another good query"
        queries = parse_query_response(resp)
        # "ok" (2 chars) and "ab" (2 chars) are <= 5, should be filtered
        self.assertNotIn("ab", queries)
        self.assertNotIn("ok", queries)
        self.assertIn("a real query here", queries)


# ---------------------------------------------------------------------------
# Full pipeline test (mocked LLM)
# ---------------------------------------------------------------------------


class TestGenerateDiscoveryQueries(unittest.TestCase):
    def test_with_mocked_llm(self) -> None:
        def mock_generate(prompt, *, model="qwen3:8b"):
            return SAMPLE_JSON_RESPONSE

        ctx = RegistryContext(
            known_domains=("example.com",),
            source_types={"job_board": 1},
            total_sources=1,
        )
        queries = generate_discovery_queries(ctx, generate_fn=mock_generate)
        self.assertEqual(len(queries), 10)
        self.assertIsInstance(queries[0], str)

    def test_model_param_forwarded(self) -> None:
        captured = {}

        def mock_generate(prompt, *, model="qwen3:8b"):
            captured["model"] = model
            return "[]"

        ctx = RegistryContext(known_domains=(), source_types={}, total_sources=0)
        generate_discovery_queries(
            ctx, model="custom-model", generate_fn=mock_generate,
        )
        self.assertEqual(captured["model"], "custom-model")

    def test_empty_llm_response(self) -> None:
        def mock_generate(prompt, *, model="qwen3:8b"):
            return ""

        ctx = RegistryContext(known_domains=(), source_types={}, total_sources=0)
        queries = generate_discovery_queries(ctx, generate_fn=mock_generate)
        self.assertEqual(queries, [])

    def test_malformed_json_uses_fallback(self) -> None:
        def mock_generate(prompt, *, model="qwen3:8b"):
            return SAMPLE_NUMBERED_RESPONSE

        ctx = RegistryContext(known_domains=(), source_types={}, total_sources=0)
        queries = generate_discovery_queries(ctx, generate_fn=mock_generate)
        self.assertGreaterEqual(len(queries), 3)


if __name__ == "__main__":
    unittest.main()
