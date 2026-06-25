from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

from app.llm_observability.evaluation import evaluate_answer_locally
from app.llm_observability.gateway import LLMObservabilityGateway, record_observed_call
from app.llm_observability.integrations import list_integration_statuses
from app.llm_observability.persistence import (
    list_prompt_evaluations,
    list_recent_llm_events,
    summarize_llm_observability,
)
from app.llm_observability.prompt_registry import get_prompt_versions, register_prompt_version


class LLMObservabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self) -> None:
        self.connection.close()

    def test_records_sanitized_llm_event_and_summary(self) -> None:
        row_id = record_observed_call(
            self.connection,
            user_id=7,
            model="qwen3.5",
            provider="ollama",
            prompt_tokens=120,
            completion_tokens=40,
            latency_ms=1234,
            time_to_first_token_ms=321,
            prompt_name="profile_extract",
            prompt_version="v1",
            error_summary="contact alice@example.test",
        )

        self.assertGreater(row_id, 0)
        events = list_recent_llm_events(self.connection)
        self.assertEqual(events[0]["total_tokens"], 160)
        self.assertEqual(events[0]["error_summary"], "contact [EMAIL]")
        summary = summarize_llm_observability(self.connection)
        self.assertEqual(summary["totals"]["events"], 1)
        self.assertEqual(summary["totals"]["total_tokens"], 160)
        self.assertEqual(summary["totals"]["avg_latency_ms"], 1234.0)

    def test_prompt_registry_stores_fingerprint_not_raw_prompt(self) -> None:
        register_prompt_version(
            self.connection,
            name="letter",
            version="v2",
            prompt_text="Write to alice@example.test about private CV content.",
        )

        row = self.connection.execute(
            "SELECT metadata_json FROM prompt_versions WHERE name = 'letter';"
        ).fetchone()
        metadata_json = row[0]
        self.assertIn("prompt_fingerprint", metadata_json)
        self.assertIn("prompt_length", metadata_json)
        self.assertNotIn("alice@example.test", metadata_json)
        self.assertNotIn("Write to", metadata_json)

    def test_prompt_registry_exposes_builtin_application_prompts(self) -> None:
        prompts = get_prompt_versions(self.connection)
        by_name = {prompt["name"]: prompt for prompt in prompts}

        self.assertIn("cv_import_system", by_name)
        self.assertIn("job_page_classifier", by_name)
        self.assertEqual(by_name["cv_import_system"]["metadata"]["source_type"], "builtin")
        self.assertGreater(by_name["cv_import_system"]["metadata"]["prompt_length"], 20)
        self.assertTrue(by_name["cv_import_system"]["prompt_text"])

    def test_local_evaluation_persists_without_raw_answer(self) -> None:
        evaluate_answer_locally(
            self.connection,
            prompt_name="rag_answer",
            prompt_version="v1",
            answer="The answer mentions FastJob and keeps the user in control.",
            expected_terms=["FastJob", "control"],
        )

        evaluations = list_prompt_evaluations(self.connection)
        self.assertEqual(evaluations[0]["prompt_name"], "rag_answer")
        self.assertGreaterEqual(evaluations[0]["score"], 0.7)
        self.assertNotIn("The answer mentions", str(evaluations[0]))
        self.assertIn("answer_length", evaluations[0]["metadata"])

    def test_integrations_degrade_to_local_defaults_when_env_missing(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            with patch("app.llm_observability.integrations._is_http_reachable", return_value=False):
                with patch("app.llm_observability.langfuse_client._is_reachable", return_value=False):
                    with patch("app.llm_observability.litellm_client._is_reachable", return_value=False):
                        statuses = {item.key: item.status for item in list_integration_statuses()}

        self.assertEqual(statuses["litellm"], "degraded")
        self.assertEqual(statuses["langfuse"], "degraded")
        self.assertEqual(statuses["metabase"], "degraded")

    def test_integrations_include_local_default_urls(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            with patch("app.llm_observability.integrations._is_http_reachable", return_value=False):
                with patch("app.llm_observability.langfuse_client._is_reachable", return_value=False):
                    with patch("app.llm_observability.litellm_client._is_reachable", return_value=False):
                        statuses = {item.key: item for item in list_integration_statuses()}

        self.assertEqual(statuses["litellm"].url, "http://127.0.0.1:4000")
        self.assertEqual(statuses["langfuse"].url, "http://127.0.0.1:3000")
        self.assertEqual(statuses["metabase"].url, "http://127.0.0.1:3003")
        self.assertFalse(any(item.status == "disabled" for item in statuses.values()))

    def test_glitchtip_service_status_does_not_require_project_dsn(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            with patch("app.llm_observability.integrations._is_http_reachable", return_value=True):
                statuses = {item.key: item for item in list_integration_statuses()}

        self.assertEqual(statuses["glitchtip"].status, "configured")
        self.assertEqual(statuses["glitchtip"].url, "http://127.0.0.1:8001")

    def test_gateway_records_litellm_call_when_configured(self) -> None:
        gateway = LLMObservabilityGateway(connection=self.connection)
        with patch("app.llm_observability.gateway.get_litellm_status") as status:
            status.return_value.status = "configured"
            with patch("app.llm_observability.gateway.chat_completion") as chat:
                chat.return_value = {
                    "choices": [{"message": {"content": "ok"}}],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 3},
                }
                text = gateway.generate(
                    "hello",
                    model="qwen3.5",
                    user_id=4,
                    operation="unit-test",
                    prompt_name="test_prompt",
                    prompt_version="v1",
                )

        self.assertEqual(text, "ok")
        events = list_recent_llm_events(self.connection)
        self.assertEqual(events[0]["provider"], "litellm")
        self.assertEqual(events[0]["total_tokens"], 8)


if __name__ == "__main__":
    unittest.main()
