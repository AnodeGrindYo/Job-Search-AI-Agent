"""Tests for generic LLM job extractor — llm_job_extractor.py.

All tests are offline — LLM calls are mocked via *generate_fn* parameter.
"""
from __future__ import annotations

import json
import unittest


# ---------------------------------------------------------------------------
# classify_page tests
# ---------------------------------------------------------------------------

class TestClassifyPage(unittest.TestCase):
    """Tests for classify_page with mocked LLM."""

    def _classify(self, content: str, llm_response: str):
        from app.parsers.llm_job_extractor import classify_page

        def fake_generate(prompt, *, model=None, system=None,
                          base_url=None, temperature=None):
            return llm_response

        return classify_page(content, generate_fn=fake_generate)

    def test_job_listing_classification(self):
        resp = json.dumps({"page_type": "job_listing", "confidence": 0.9})
        result = self._classify("multiple job posts here", resp)
        self.assertEqual(result["page_type"], "job_listing")
        self.assertAlmostEqual(result["confidence"], 0.9)

    def test_single_job_classification(self):
        resp = json.dumps({"page_type": "single_job", "confidence": 0.85})
        result = self._classify("Senior Dev Python role at Airbus", resp)
        self.assertEqual(result["page_type"], "single_job")

    def test_careers_hub_classification(self):
        resp = json.dumps({"page_type": "careers_hub", "confidence": 0.8})
        result = self._classify("Our open positions", resp)
        self.assertEqual(result["page_type"], "careers_hub")

    def test_irrelevant_classification(self):
        resp = json.dumps({"page_type": "irrelevant", "confidence": 0.95})
        result = self._classify("This is a blog post about cooking", resp)
        self.assertEqual(result["page_type"], "irrelevant")

    def test_empty_content_returns_irrelevant(self):
        from app.parsers.llm_job_extractor import classify_page
        result = classify_page("")
        self.assertEqual(result["page_type"], "irrelevant")
        self.assertAlmostEqual(result["confidence"], 1.0)

    def test_whitespace_content_returns_irrelevant(self):
        from app.parsers.llm_job_extractor import classify_page
        result = classify_page("   \n  ")
        self.assertEqual(result["page_type"], "irrelevant")

    def test_llm_error_returns_irrelevant(self):
        from app.parsers.llm_job_extractor import classify_page

        def failing_generate(*args, **kwargs):
            raise ConnectionError("Ollama down")

        result = classify_page("some content", generate_fn=failing_generate)
        self.assertEqual(result["page_type"], "irrelevant")
        self.assertAlmostEqual(result["confidence"], 0.0)

    def test_invalid_page_type_normalized_to_irrelevant(self):
        resp = json.dumps({"page_type": "unknown_type", "confidence": 0.7})
        result = self._classify("some page", resp)
        self.assertEqual(result["page_type"], "irrelevant")

    def test_thinking_tags_stripped(self):
        resp = (
            "<think>Let me analyze...</think>\n"
            + json.dumps({"page_type": "job_listing", "confidence": 0.9})
        )
        result = self._classify("jobs page", resp)
        self.assertEqual(result["page_type"], "job_listing")

    def test_markdown_fences_stripped(self):
        inner = json.dumps({"page_type": "single_job", "confidence": 0.8})
        resp = f"```json\n{inner}\n```"
        result = self._classify("one job", resp)
        self.assertEqual(result["page_type"], "single_job")

    def test_fallback_text_match(self):
        """When JSON parsing fails, try to find page type in raw text."""
        resp = "I think this is a job_listing page with many postings."
        result = self._classify("multiple jobs", resp)
        self.assertEqual(result["page_type"], "job_listing")
        self.assertAlmostEqual(result["confidence"], 0.3)

    def test_fallback_total_garbage(self):
        resp = "I have no idea what this is."
        result = self._classify("???", resp)
        self.assertEqual(result["page_type"], "irrelevant")

    def test_confidence_clamped_to_0_1(self):
        resp = json.dumps({"page_type": "job_listing", "confidence": 1.5})
        result = self._classify("jobs", resp)
        self.assertLessEqual(result["confidence"], 1.0)

        resp2 = json.dumps({"page_type": "job_listing", "confidence": -0.5})
        result2 = self._classify("jobs", resp2)
        self.assertGreaterEqual(result2["confidence"], 0.0)

    def test_non_numeric_confidence_defaults(self):
        resp = json.dumps({"page_type": "single_job", "confidence": "high"})
        result = self._classify("one job", resp)
        self.assertEqual(result["page_type"], "single_job")
        self.assertAlmostEqual(result["confidence"], 0.5)


# ---------------------------------------------------------------------------
# extract_jobs tests
# ---------------------------------------------------------------------------

class TestExtractJobs(unittest.TestCase):
    """Tests for extract_jobs with mocked LLM."""

    def _build_generate_fn(self, classify_response, extract_response):
        """Build a generate_fn that returns classify_response first, then extract_response."""
        calls = {"count": 0}

        def fake_generate(prompt, *, model=None, system=None,
                          base_url=None, temperature=None):
            calls["count"] += 1
            if calls["count"] == 1:
                return classify_response
            return extract_response

        return fake_generate

    def test_basic_listing_extraction(self):
        from app.parsers.llm_job_extractor import extract_jobs

        classify_resp = json.dumps({"page_type": "job_listing", "confidence": 0.9})
        extract_resp = json.dumps([
            {"title": "Dev Python", "company": "Airbus", "location": "Toulouse",
             "url": "https://airbus.com/jobs/1"},
            {"title": "DevOps", "company": "Airbus", "location": "Toulouse",
             "url": "https://airbus.com/jobs/2"},
        ])
        gen = self._build_generate_fn(classify_resp, extract_resp)
        result = extract_jobs("<html><body>jobs</body></html>", "Airbus", generate_fn=gen)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["title"], "Dev Python")
        self.assertEqual(result[0]["company"], "Airbus")
        self.assertEqual(result[1]["title"], "DevOps")

    def test_single_job_extraction(self):
        from app.parsers.llm_job_extractor import extract_jobs

        classify_resp = json.dumps({"page_type": "single_job", "confidence": 0.95})
        extract_resp = json.dumps([
            {"title": "Senior Backend Python", "company": "Capgemini",
             "location": "Toulouse", "remote": "hybrid",
             "salary": "45-55k€", "contract_type": "CDI",
             "stack": "Python, FastAPI, PostgreSQL",
             "url": "https://capgemini.com/jobs/42"},
        ])
        gen = self._build_generate_fn(classify_resp, extract_resp)
        result = extract_jobs("<html>one job</html>", "Capgemini", generate_fn=gen)

        self.assertEqual(len(result), 1)
        job = result[0]
        self.assertEqual(job["title"], "Senior Backend Python")
        self.assertEqual(job["contract_type"], "CDI")
        self.assertEqual(job["stack"], "Python, FastAPI, PostgreSQL")
        self.assertEqual(job["salary"], "45-55k€")

    def test_careers_hub_extraction(self):
        from app.parsers.llm_job_extractor import extract_jobs

        classify_resp = json.dumps({"page_type": "careers_hub", "confidence": 0.85})
        extract_resp = json.dumps([
            {"title": "Ingénieur IA", "url": "/jobs/ia"},
            {"title": "Dev Full Stack", "url": "/jobs/fs"},
        ])
        gen = self._build_generate_fn(classify_resp, extract_resp)
        result = extract_jobs("<html>hub page</html>", "Sopra Steria", generate_fn=gen)

        self.assertEqual(len(result), 2)
        # Company defaults to source_name when not in LLM response
        self.assertEqual(result[0]["company"], "Sopra Steria")

    def test_irrelevant_page_returns_empty(self):
        from app.parsers.llm_job_extractor import extract_jobs

        classify_resp = json.dumps({"page_type": "irrelevant", "confidence": 0.9})
        gen = self._build_generate_fn(classify_resp, "should not be called")
        result = extract_jobs("<html>blog post</html>", "SomeSite", generate_fn=gen)

        self.assertEqual(result, [])

    def test_page_type_override_skips_classification(self):
        """When page_type is provided, classification is skipped."""
        from app.parsers.llm_job_extractor import extract_jobs

        call_count = {"n": 0}

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            call_count["n"] += 1
            return json.dumps([{"title": "Engineer"}])

        result = extract_jobs(
            "<html>jobs</html>", "TestSrc",
            generate_fn=gen, page_type="job_listing",
        )

        # Only 1 call (extraction), not 2 (classify + extract)
        self.assertEqual(call_count["n"], 1)
        self.assertEqual(len(result), 1)

    def test_empty_html_returns_empty(self):
        from app.parsers.llm_job_extractor import extract_jobs
        result = extract_jobs("", "Src")
        self.assertEqual(result, [])

    def test_whitespace_html_returns_empty(self):
        from app.parsers.llm_job_extractor import extract_jobs
        result = extract_jobs("   \n  ", "Src")
        self.assertEqual(result, [])

    def test_extraction_error_returns_empty(self):
        from app.parsers.llm_job_extractor import extract_jobs

        call_count = {"n": 0}

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            call_count["n"] += 1
            if call_count["n"] == 1:
                return json.dumps({"page_type": "job_listing", "confidence": 0.9})
            raise RuntimeError("LLM crashed")

        result = extract_jobs("<html>jobs</html>", "Src", generate_fn=gen)
        self.assertEqual(result, [])

    def test_classification_error_returns_empty(self):
        """If classify fails, page_type = irrelevant → empty result."""
        from app.parsers.llm_job_extractor import extract_jobs

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            raise ConnectionError("no LLM")

        result = extract_jobs("<html>jobs</html>", "Src", generate_fn=gen)
        self.assertEqual(result, [])

    def test_jobs_without_title_filtered(self):
        from app.parsers.llm_job_extractor import extract_jobs

        extract_resp = json.dumps([
            {"title": "", "company": "X"},
            {"title": "Valid", "company": "Y"},
            {"company": "Z"},  # no title key
        ])
        gen = self._build_generate_fn(
            json.dumps({"page_type": "job_listing", "confidence": 0.9}),
            extract_resp,
        )
        result = extract_jobs("<html>jobs</html>", "Src", generate_fn=gen)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Valid")

    def test_company_defaults_to_source_name(self):
        from app.parsers.llm_job_extractor import extract_jobs

        extract_resp = json.dumps([
            {"title": "Dev Python"},  # no company
        ])
        gen = self._build_generate_fn(
            json.dumps({"page_type": "job_listing", "confidence": 0.9}),
            extract_resp,
        )
        result = extract_jobs("<html>j</html>", "MyBoard", generate_fn=gen)
        self.assertEqual(result[0]["company"], "MyBoard")

    def test_all_fields_present_in_output(self):
        from app.parsers.llm_job_extractor import extract_jobs

        extract_resp = json.dumps([{
            "title": "ML Engineer",
            "company": "DeepTech",
            "url": "https://deep.tech/ml",
            "location": "Toulouse",
            "remote": "hybrid",
            "salary": "55-70k€",
            "contract_type": "CDI",
            "stack": "Python, PyTorch, MLflow",
            "published": "2025-06-01",
            "snippet": "Join our ML team",
        }])
        gen = self._build_generate_fn(
            json.dumps({"page_type": "single_job", "confidence": 0.95}),
            extract_resp,
        )
        result = extract_jobs("<html>job</html>", "DeepTech", generate_fn=gen)

        self.assertEqual(len(result), 1)
        job = result[0]
        expected_keys = {
            "title", "company", "url", "location", "remote",
            "salary", "contract_type", "stack", "published", "snippet",
            "description", "description_source",
        }
        self.assertEqual(set(job.keys()), expected_keys)
        self.assertEqual(job["title"], "ML Engineer")
        self.assertEqual(job["stack"], "Python, PyTorch, MLflow")
        self.assertEqual(job["contract_type"], "CDI")

    def test_null_fields_become_none(self):
        from app.parsers.llm_job_extractor import extract_jobs

        extract_resp = json.dumps([{
            "title": "Dev",
            "company": None,
            "url": None,
            "location": None,
        }])
        gen = self._build_generate_fn(
            json.dumps({"page_type": "job_listing", "confidence": 0.9}),
            extract_resp,
        )
        result = extract_jobs("<html>j</html>", "Src", generate_fn=gen)
        self.assertEqual(len(result), 1)
        # company defaults to source_name, url/location are None
        self.assertEqual(result[0]["company"], "Src")
        self.assertIsNone(result[0]["url"])
        self.assertIsNone(result[0]["location"])

    def test_content_truncation(self):
        """Long HTML is truncated before LLM call."""
        from app.parsers.llm_job_extractor import extract_jobs

        long_html = "<html><body>" + "x" * 20_000 + "</body></html>"
        captured = {"prompt": None}

        call_count = {"n": 0}

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            call_count["n"] += 1
            if call_count["n"] == 1:
                return json.dumps({"page_type": "job_listing", "confidence": 0.9})
            captured["prompt"] = prompt
            return "[]"

        extract_jobs(long_html, "Src", generate_fn=gen)
        self.assertIsNotNone(captured["prompt"])
        self.assertIn("[... page truncated ...]", captured["prompt"])
        self.assertLess(len(captured["prompt"]), 15_000)

    def test_llm_returns_thinking_tags_in_extraction(self):
        from app.parsers.llm_job_extractor import extract_jobs

        extract_resp = (
            "<think>Analyzing the job board page...</think>\n"
            + json.dumps([{"title": "Cloud Architect", "company": "OVH"}])
        )
        gen = self._build_generate_fn(
            json.dumps({"page_type": "job_listing", "confidence": 0.9}),
            extract_resp,
        )
        result = extract_jobs("<html>jobs</html>", "OVH", generate_fn=gen)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Cloud Architect")


# ---------------------------------------------------------------------------
# _normalize_jobs tests
# ---------------------------------------------------------------------------

class TestNormalizeJobs(unittest.TestCase):
    """Tests for _normalize_jobs internal helper."""

    def _normalize(self, raw_jobs, source_name="TestSrc"):
        from app.parsers.llm_job_extractor import _normalize_jobs
        return _normalize_jobs(raw_jobs, source_name)

    def test_empty_list(self):
        self.assertEqual(self._normalize([]), [])

    def test_title_required(self):
        result = self._normalize([
            {"title": "Good"},
            {"title": ""},
            {"title": None},
            {"company": "NoTitle"},
        ])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Good")

    def test_company_fallback_to_source_name(self):
        result = self._normalize([{"title": "Dev"}], "MySource")
        self.assertEqual(result[0]["company"], "MySource")

    def test_company_from_data_preferred(self):
        result = self._normalize([{"title": "Dev", "company": "Airbus"}], "MySource")
        self.assertEqual(result[0]["company"], "Airbus")

    def test_all_optional_fields_default_to_none(self):
        result = self._normalize([{"title": "Dev"}])
        job = result[0]
        for key in ("url", "location", "remote", "salary",
                    "contract_type", "stack", "published", "snippet",
                    "description", "description_source"):
            self.assertIsNone(job[key], f"Expected None for {key}")

    def test_whitespace_values_become_none(self):
        result = self._normalize([{
            "title": "Dev",
            "url": "   ",
            "location": "  \t  ",
        }])
        self.assertIsNone(result[0]["url"])
        self.assertIsNone(result[0]["location"])

    def test_non_string_values_coerced(self):
        result = self._normalize([{
            "title": "Dev",
            "salary": 50000,
            "published": 20250601,
        }])
        self.assertEqual(result[0]["salary"], "50000")
        self.assertEqual(result[0]["published"], "20250601")


# ---------------------------------------------------------------------------
# _parse_classification tests
# ---------------------------------------------------------------------------

class TestParseClassification(unittest.TestCase):
    """Tests for _parse_classification internal helper."""

    def _parse(self, text):
        from app.parsers.llm_job_extractor import _parse_classification
        return _parse_classification(text)

    def test_valid_json(self):
        r = self._parse(json.dumps({"page_type": "job_listing", "confidence": 0.9}))
        self.assertEqual(r["page_type"], "job_listing")
        self.assertAlmostEqual(r["confidence"], 0.9)

    def test_unknown_type_normalized(self):
        r = self._parse(json.dumps({"page_type": "blog", "confidence": 0.8}))
        self.assertEqual(r["page_type"], "irrelevant")

    def test_missing_confidence_defaults(self):
        r = self._parse(json.dumps({"page_type": "single_job"}))
        self.assertEqual(r["page_type"], "single_job")
        self.assertAlmostEqual(r["confidence"], 0.5)

    def test_thinking_tags_stripped(self):
        text = "<think>analyzing...</think>" + json.dumps(
            {"page_type": "careers_hub", "confidence": 0.7}
        )
        r = self._parse(text)
        self.assertEqual(r["page_type"], "careers_hub")

    def test_markdown_fences_stripped(self):
        inner = json.dumps({"page_type": "job_listing", "confidence": 0.85})
        r = self._parse(f"```json\n{inner}\n```")
        self.assertEqual(r["page_type"], "job_listing")

    def test_garbage_text_returns_irrelevant(self):
        r = self._parse("absolutely nothing useful")
        self.assertEqual(r["page_type"], "irrelevant")

    def test_fallback_finds_type_in_text(self):
        r = self._parse("This looks like a careers_hub to me")
        self.assertEqual(r["page_type"], "careers_hub")
        self.assertAlmostEqual(r["confidence"], 0.3)


# ---------------------------------------------------------------------------
# Integration: HTML simplification + extraction
# ---------------------------------------------------------------------------

class TestExtractJobsFromHtml(unittest.TestCase):
    """Test extract_jobs with realistic HTML snippets."""

    def test_job_board_html(self):
        from app.parsers.llm_job_extractor import extract_jobs

        html = """
        <html><body>
          <div class="job-card">
            <h3><a href="/j/1">Dev Python</a></h3>
            <span class="company">Airbus</span>
            <span class="location">Toulouse</span>
          </div>
          <div class="job-card">
            <h3><a href="/j/2">Dev Java</a></h3>
            <span class="company">Capgemini</span>
            <span class="location">Paris</span>
          </div>
        </body></html>
        """
        extract_resp = json.dumps([
            {"title": "Dev Python", "company": "Airbus",
             "url": "/j/1", "location": "Toulouse"},
            {"title": "Dev Java", "company": "Capgemini",
             "url": "/j/2", "location": "Paris"},
        ])

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            # Check that the HTML was simplified (no raw HTML tags in prompt)
            if "page_type" in prompt or "Classify" in prompt:
                return json.dumps({"page_type": "job_listing", "confidence": 0.95})
            return extract_resp

        result = extract_jobs(html, "TestBoard", generate_fn=gen)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["title"], "Dev Python")
        self.assertEqual(result[1]["title"], "Dev Java")

    def test_single_job_html(self):
        from app.parsers.llm_job_extractor import extract_jobs

        html = """
        <html><body>
          <h1>Senior ML Engineer</h1>
          <div class="meta">
            <span>Company: DeepMind</span>
            <span>Location: Remote</span>
            <span>Type: CDI</span>
          </div>
          <div class="description">
            <p>We are looking for an experienced ML engineer...</p>
          </div>
        </body></html>
        """

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            if "Classify" in prompt:
                return json.dumps({"page_type": "single_job", "confidence": 0.9})
            return json.dumps([{
                "title": "Senior ML Engineer",
                "company": "DeepMind",
                "location": "Remote",
                "contract_type": "CDI",
            }])

        result = extract_jobs(html, "DeepMind", generate_fn=gen)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Senior ML Engineer")
        self.assertEqual(result[0]["contract_type"], "CDI")

    def test_html_with_scripts_cleaned(self):
        """Scripts and styles should be stripped before sending to LLM."""
        from app.parsers.llm_job_extractor import extract_jobs

        html = """
        <html>
        <head><script>alert('xss')</script><style>.x{color:red}</style></head>
        <body><p>Dev Python - Toulouse</p></body>
        </html>
        """
        captured = {"prompts": []}

        def gen(prompt, *, model=None, system=None, base_url=None, temperature=None):
            captured["prompts"].append(prompt)
            if "Classify" in prompt:
                return json.dumps({"page_type": "job_listing", "confidence": 0.9})
            return json.dumps([{"title": "Dev Python"}])

        extract_jobs(html, "Src", generate_fn=gen)
        # None of the prompts should contain script content
        for p in captured["prompts"]:
            self.assertNotIn("alert", p)
            self.assertNotIn("color:red", p)


if __name__ == "__main__":
    unittest.main()
