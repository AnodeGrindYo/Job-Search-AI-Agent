"""Tests for careers URL auto-discovery module (INIT-0062i)."""

from __future__ import annotations

import json
import sqlite3
import unittest
import unittest.mock

from app.enrichment.careers_discovery import (
    CareersDiscoveryResult,
    _extract_links,
    _parse_llm_json,
    _regex_find_careers_url,
    _simplify_for_discovery,
    discover_careers_url,
    run_careers_discovery,
)


# ---------------------------------------------------------------------------
# HTML fixtures
# ---------------------------------------------------------------------------

_HOMEPAGE_WITH_CAREERS = """\
<html><body>
<nav>
  <a href="/">Home</a>
  <a href="/about">About</a>
  <a href="/careers">Careers</a>
  <a href="/contact">Contact</a>
</nav>
<h1>Welcome to Acme Corp</h1>
</body></html>"""

_HOMEPAGE_WITH_JOBS_FR = """\
<html><body>
<nav>
  <a href="/">Accueil</a>
  <a href="/qui-sommes-nous">Qui sommes-nous</a>
  <a href="/recrutement">Recrutement</a>
  <a href="/contact">Contact</a>
</nav>
<h1>Bienvenue chez SociétéTech</h1>
</body></html>"""

_HOMEPAGE_WITH_ATS_LINK = """\
<html><body>
<nav>
  <a href="/">Home</a>
  <a href="/products">Products</a>
  <a href="https://boards.greenhouse.io/acme">Open Positions</a>
</nav>
</body></html>"""

_HOMEPAGE_WITH_UNUSUAL_LINK = """\
<html><body>
<nav>
  <a href="/">Home</a>
  <a href="/team">Our Team</a>
  <a href="/opportunities">Join our adventure</a>
</nav>
</body></html>"""

_HOMEPAGE_NO_CAREERS = """\
<html><body>
<nav>
  <a href="/">Home</a>
  <a href="/products">Products</a>
  <a href="/blog">Blog</a>
  <a href="/contact">Contact</a>
</nav>
<h1>Welcome</h1>
</body></html>"""

_HOMEPAGE_JOIN_US = """\
<html><body>
<a href="/join-us">Join Us</a>
</body></html>"""

_HOMEPAGE_ANCHOR_SIGNAL = """\
<html><body>
<a href="/team-openings">We're hiring</a>
</body></html>"""

_BASE_URL = "https://acme.com"


# ---------------------------------------------------------------------------
# DB helper
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("""\
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT,
            domain TEXT,
            careers_url TEXT,
            updated_at TEXT
        );
    """)
    return conn


def _insert_company(conn, name, domain, careers_url=None):
    conn.execute(
        "INSERT INTO companies (canonical_name, domain, careers_url) VALUES (?, ?, ?);",
        (name, domain, careers_url),
    )
    return conn.execute("SELECT last_insert_rowid();").fetchone()[0]


# ---------------------------------------------------------------------------
# TestExtractLinks
# ---------------------------------------------------------------------------

class TestExtractLinks(unittest.TestCase):
    def test_extracts_absolute_urls(self):
        html = '<a href="https://acme.com/careers">Careers</a>'
        links = _extract_links(html, _BASE_URL)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0], ("https://acme.com/careers", "Careers"))

    def test_resolves_relative_urls(self):
        html = '<a href="/jobs">Jobs</a>'
        links = _extract_links(html, _BASE_URL)
        self.assertEqual(links[0][0], "https://acme.com/jobs")

    def test_skips_javascript_and_mailto(self):
        html = (
            '<a href="javascript:void(0)">JS</a>'
            '<a href="mailto:x@y.com">Email</a>'
            '<a href="#top">Top</a>'
            '<a href="/real">Real</a>'
        )
        links = _extract_links(html, _BASE_URL)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0][0], "https://acme.com/real")

    def test_deduplicates(self):
        html = '<a href="/a">A</a><a href="/a">A again</a>'
        links = _extract_links(html, _BASE_URL)
        self.assertEqual(len(links), 1)

    def test_limit(self):
        html = "".join(f'<a href="/p{i}">L{i}</a>' for i in range(50))
        links = _extract_links(html, _BASE_URL, limit=5)
        self.assertEqual(len(links), 5)


# ---------------------------------------------------------------------------
# TestRegexFindCareersUrl
# ---------------------------------------------------------------------------

class TestRegexFindCareersUrl(unittest.TestCase):
    def test_finds_careers_path(self):
        url = _regex_find_careers_url(_HOMEPAGE_WITH_CAREERS, _BASE_URL)
        self.assertEqual(url, "https://acme.com/careers")

    def test_finds_french_recrutement(self):
        url = _regex_find_careers_url(
            _HOMEPAGE_WITH_JOBS_FR, "https://societetech.fr",
        )
        self.assertEqual(url, "https://societetech.fr/recrutement")

    def test_finds_join_us_path(self):
        url = _regex_find_careers_url(_HOMEPAGE_JOIN_US, _BASE_URL)
        self.assertEqual(url, "https://acme.com/join-us")

    def test_finds_anchor_signal(self):
        url = _regex_find_careers_url(_HOMEPAGE_ANCHOR_SIGNAL, _BASE_URL)
        self.assertEqual(url, "https://acme.com/team-openings")

    def test_returns_none_when_no_careers(self):
        url = _regex_find_careers_url(_HOMEPAGE_NO_CAREERS, _BASE_URL)
        self.assertIsNone(url)

    def test_returns_none_for_empty_html(self):
        self.assertIsNone(_regex_find_careers_url("", _BASE_URL))


# ---------------------------------------------------------------------------
# TestSimplifyForDiscovery
# ---------------------------------------------------------------------------

class TestSimplifyForDiscovery(unittest.TestCase):
    def test_produces_link_list(self):
        text = _simplify_for_discovery(_HOMEPAGE_WITH_CAREERS, _BASE_URL)
        self.assertIn("Careers", text)
        self.assertIn("https://acme.com/careers", text)
        self.assertIn("Links found", text)

    def test_truncation(self):
        html = "".join(f'<a href="/p{i}">Link {i}</a>' for i in range(500))
        text = _simplify_for_discovery(html, _BASE_URL, max_chars=200)
        self.assertLessEqual(len(text), 220)  # small overhead for "[... truncated ...]"
        self.assertIn("[... truncated ...]", text)


# ---------------------------------------------------------------------------
# TestParseLlmJson
# ---------------------------------------------------------------------------

class TestParseLlmJson(unittest.TestCase):
    def test_clean_json(self):
        raw = '{"careers_url": "https://acme.com/careers", "confidence": "high"}'
        result = _parse_llm_json(raw)
        self.assertEqual(result["careers_url"], "https://acme.com/careers")

    def test_strips_thinking_tags(self):
        raw = '<think>hmm</think>{"careers_url": "https://acme.com/jobs"}'
        result = _parse_llm_json(raw)
        self.assertEqual(result["careers_url"], "https://acme.com/jobs")

    def test_strips_markdown_fences(self):
        raw = '```json\n{"careers_url": "https://acme.com/jobs"}\n```'
        result = _parse_llm_json(raw)
        self.assertEqual(result["careers_url"], "https://acme.com/jobs")

    def test_finds_json_in_text(self):
        raw = 'Here is the result: {"careers_url": null, "confidence": "low"}'
        result = _parse_llm_json(raw)
        self.assertIsNone(result["careers_url"])

    def test_returns_empty_on_garbage(self):
        self.assertEqual(_parse_llm_json("not json at all"), {})


# ---------------------------------------------------------------------------
# TestDiscoverCareersUrl
# ---------------------------------------------------------------------------

class TestDiscoverCareersUrl(unittest.TestCase):
    def test_regex_first_no_llm_needed(self):
        url, method = discover_careers_url(
            _HOMEPAGE_WITH_CAREERS, _BASE_URL, "Acme",
        )
        self.assertEqual(url, "https://acme.com/careers")
        self.assertEqual(method, "regex")

    def test_regex_finds_ats_path(self):
        # greenhouse link doesn't match path regex but /jobs does
        html = '<html><body><a href="/jobs/apply">Apply</a></body></html>'
        url, method = discover_careers_url(html, _BASE_URL, "Acme")
        self.assertIsNotNone(url)
        self.assertEqual(method, "regex")

    def test_llm_fallback_when_regex_fails(self):
        """When regex can't find it, the LLM is called and returns a URL."""
        llm_response = json.dumps({
            "careers_url": "https://acme.com/opportunities",
            "confidence": "high",
            "reasoning": "Link text says join our adventure",
        })

        def fake_generate(prompt, **kwargs):
            return llm_response

        url, method = discover_careers_url(
            _HOMEPAGE_WITH_UNUSUAL_LINK, _BASE_URL, "Acme",
            generate_fn=fake_generate,
        )
        self.assertEqual(url, "https://acme.com/opportunities")
        self.assertEqual(method, "llm")

    def test_no_generate_fn_returns_none(self):
        """Without a generate_fn, returns None if regex fails."""
        url, method = discover_careers_url(
            _HOMEPAGE_WITH_UNUSUAL_LINK, _BASE_URL, "Acme",
        )
        self.assertIsNone(url)
        self.assertEqual(method, "")

    def test_empty_html(self):
        url, method = discover_careers_url("", _BASE_URL, "Acme")
        self.assertIsNone(url)
        self.assertEqual(method, "")

    def test_llm_returns_null_url(self):
        def fake_generate(prompt, **kwargs):
            return '{"careers_url": null, "confidence": "low"}'

        url, method = discover_careers_url(
            _HOMEPAGE_NO_CAREERS, _BASE_URL, "Acme",
            generate_fn=fake_generate,
        )
        self.assertIsNone(url)

    def test_llm_returns_homepage_rejected(self):
        """LLM returning the homepage URL itself is rejected."""
        def fake_generate(prompt, **kwargs):
            return json.dumps({
                "careers_url": "https://acme.com/",
                "confidence": "medium",
            })

        url, method = discover_careers_url(
            _HOMEPAGE_NO_CAREERS, _BASE_URL, "Acme",
            generate_fn=fake_generate,
        )
        self.assertIsNone(url)

    def test_llm_returns_relative_url_resolved(self):
        def fake_generate(prompt, **kwargs):
            return '{"careers_url": "/our-team/positions", "confidence": "high"}'

        url, method = discover_careers_url(
            _HOMEPAGE_WITH_UNUSUAL_LINK, _BASE_URL, "Acme",
            generate_fn=fake_generate,
        )
        self.assertEqual(url, "https://acme.com/our-team/positions")
        self.assertEqual(method, "llm")

    @unittest.mock.patch("app.enrichment.careers_discovery.log")
    def test_llm_exception_graceful(self, _mock_log):
        def exploding_generate(prompt, **kwargs):
            raise ConnectionError("Ollama down")

        url, method = discover_careers_url(
            _HOMEPAGE_WITH_UNUSUAL_LINK, _BASE_URL, "Acme",
            generate_fn=exploding_generate,
        )
        self.assertIsNone(url)
        self.assertEqual(method, "")


# ---------------------------------------------------------------------------
# TestRunCareersDiscovery (batch pipeline)
# ---------------------------------------------------------------------------

class TestRunCareersDiscovery(unittest.TestCase):
    def test_discovers_and_persists(self):
        conn = _make_db()
        cid = _insert_company(conn, "Acme", "acme.com")
        conn.commit()

        def fetcher(url):
            return _HOMEPAGE_WITH_CAREERS

        summary = run_careers_discovery(
            conn, fetcher=fetcher, limit=10,
        )
        self.assertEqual(summary["companies_checked"], 1)
        self.assertEqual(summary["careers_discovered"], 1)
        self.assertEqual(summary["results"][0]["method"], "regex")

        # Verify persisted
        row = conn.execute(
            "SELECT careers_url FROM companies WHERE id = ?;", (cid,),
        ).fetchone()
        self.assertEqual(row[0], "https://acme.com/careers")

    def test_skips_companies_with_existing_careers_url(self):
        conn = _make_db()
        _insert_company(conn, "HasCareers", "has.com", "https://has.com/jobs")
        _insert_company(conn, "NoCareers", "no.com")
        conn.commit()

        def fetcher(url):
            return _HOMEPAGE_WITH_CAREERS

        summary = run_careers_discovery(conn, fetcher=fetcher)
        self.assertEqual(summary["companies_checked"], 1)  # only NoCareers

    def test_skips_companies_without_domain(self):
        conn = _make_db()
        _insert_company(conn, "NoDomain", None)
        conn.commit()

        summary = run_careers_discovery(conn)
        self.assertEqual(summary["companies_checked"], 0)

    def test_dry_run_does_not_persist(self):
        conn = _make_db()
        cid = _insert_company(conn, "Acme", "acme.com")
        conn.commit()

        def fetcher(url):
            return _HOMEPAGE_WITH_CAREERS

        summary = run_careers_discovery(
            conn, fetcher=fetcher, dry_run=True,
        )
        self.assertEqual(summary["careers_discovered"], 1)

        row = conn.execute(
            "SELECT careers_url FROM companies WHERE id = ?;", (cid,),
        ).fetchone()
        self.assertIsNone(row[0])  # not persisted

    def test_fetch_failure_recorded(self):
        conn = _make_db()
        _insert_company(conn, "Acme", "acme.com")
        conn.commit()

        def failing_fetcher(url):
            raise ConnectionError("timeout")

        summary = run_careers_discovery(conn, fetcher=failing_fetcher)
        self.assertEqual(summary["companies_checked"], 1)
        self.assertEqual(summary["careers_discovered"], 0)
        self.assertIn("fetch_failed", summary["results"][0]["error"])

    def test_no_html_recorded(self):
        conn = _make_db()
        _insert_company(conn, "Acme", "acme.com")
        conn.commit()

        def null_fetcher(url):
            return None

        summary = run_careers_discovery(conn, fetcher=null_fetcher)
        self.assertEqual(summary["careers_discovered"], 0)
        self.assertEqual(summary["results"][0]["error"], "no_html")

    def test_llm_fallback_in_batch(self):
        conn = _make_db()
        _insert_company(conn, "Acme", "acme.com")
        conn.commit()

        def fetcher(url):
            return _HOMEPAGE_WITH_UNUSUAL_LINK

        def fake_generate(prompt, **kwargs):
            return json.dumps({
                "careers_url": "https://acme.com/opportunities",
                "confidence": "high",
            })

        summary = run_careers_discovery(
            conn, fetcher=fetcher, generate_fn=fake_generate,
        )
        self.assertEqual(summary["careers_discovered"], 1)
        self.assertEqual(summary["results"][0]["method"], "llm")

    def test_limit_respected(self):
        conn = _make_db()
        for i in range(5):
            _insert_company(conn, f"Co{i}", f"co{i}.com")
        conn.commit()

        calls = []

        def fetcher(url):
            calls.append(url)
            return _HOMEPAGE_WITH_CAREERS

        run_careers_discovery(conn, fetcher=fetcher, limit=2)
        self.assertEqual(len(calls), 2)

    def test_empty_careers_url_treated_as_missing(self):
        """Companies with careers_url='' are included in discovery."""
        conn = _make_db()
        cid = _insert_company(conn, "Empty", "empty.com", "")
        conn.commit()

        def fetcher(url):
            return _HOMEPAGE_WITH_CAREERS

        summary = run_careers_discovery(conn, fetcher=fetcher)
        self.assertEqual(summary["companies_checked"], 1)
        self.assertEqual(summary["careers_discovered"], 1)


# ---------------------------------------------------------------------------
# TestCareersDiscoveryResult
# ---------------------------------------------------------------------------

class TestCareersDiscoveryResult(unittest.TestCase):
    def test_defaults(self):
        r = CareersDiscoveryResult(company_id=1, domain="acme.com")
        self.assertIsNone(r.discovered_url)
        self.assertEqual(r.method, "")
        self.assertIsNone(r.error)


if __name__ == "__main__":
    unittest.main()
