"""Tests for the LLM token-usage ledger and the Ollama usage observer.

Covers the business-model accounting: per-user / per-model aggregation,
synthetic-vs-human separation, transparent cost profiles, and the decoupled observer
that the Ollama client emits to.
"""
import sqlite3
import unittest

from app.db.bootstrap import _migrate_add_columns, load_schema_sql
from app.db.persistence.users import create_user
from app.llm import ollama_client
from app.usage.ledger import (
    list_usage_events,
    record_llm_usage,
    summarize_usage,
    summarize_usage_for_user,
)
from app.usage.business_plan import summarize_business_plan_usage
from app.usage.pricing import estimate_cost, estimate_cost_usd


def _fresh_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(load_schema_sql())
    _migrate_add_columns(conn)
    return conn


class LedgerRecordTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _fresh_db()
        self.human = create_user(self.conn, "tester@beta.io", "Beta Tester")
        self.synth = create_user(
            self.conn, "synthetic@harness", "Harness", account_kind="synthetic"
        )

    def tearDown(self) -> None:
        self.conn.close()

    def test_record_returns_row_id_and_total(self) -> None:
        row_id = record_llm_usage(
            self.conn,
            user_id=self.human.id,
            model="qwen3:8b",
            prompt_tokens=120,
            completion_tokens=40,
        )
        self.assertIsInstance(row_id, int)
        row = self.conn.execute(
            "SELECT total_tokens, is_synthetic FROM llm_usage WHERE id = ?;",
            (row_id,),
        ).fetchone()
        self.assertEqual(row[0], 160)
        self.assertEqual(row[1], 0)

    def test_record_persists_workflow_attribution(self) -> None:
        row_id = record_llm_usage(
            self.conn,
            user_id=self.human.id,
            model="qwen3:8b",
            prompt_tokens=120,
            completion_tokens=40,
            operation="letter_generation",
            workflow_run_id=42,
            workflow_step_id=7,
            workflow_step_name="candidate_generation",
            feature_name="workflow",
            prompt_name="letter_writer",
            prompt_version="v1",
            provider="ollama",
        )
        row = self.conn.execute(
            """
            SELECT workflow_run_id, workflow_step_id, workflow_step_name,
                   feature_name, prompt_name, prompt_version, provider
            FROM llm_usage WHERE id = ?;
            """,
            (row_id,),
        ).fetchone()
        self.assertEqual(row[0], 42)
        self.assertEqual(row[1], 7)
        self.assertEqual(row[2], "candidate_generation")
        self.assertEqual(row[3], "workflow")
        self.assertEqual(row[4], "letter_writer")
        self.assertEqual(row[5], "v1")
        self.assertEqual(row[6], "ollama")

    def test_synthetic_flag_persisted(self) -> None:
        record_llm_usage(
            self.conn,
            user_id=self.synth.id,
            model="qwen3:8b",
            prompt_tokens=10,
            completion_tokens=5,
            is_synthetic=True,
        )
        row = self.conn.execute(
            "SELECT is_synthetic FROM llm_usage;"
        ).fetchone()
        self.assertEqual(row[0], 1)


class SummaryScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _fresh_db()
        self.human = create_user(self.conn, "tester@beta.io", "Beta Tester")
        self.synth = create_user(
            self.conn, "synthetic@harness", "Harness", account_kind="synthetic"
        )
        record_llm_usage(
            self.conn, user_id=self.human.id, model="qwen3:8b",
            prompt_tokens=1000, completion_tokens=200,
        )
        record_llm_usage(
            self.conn, user_id=self.synth.id, model="qwen3:8b",
            prompt_tokens=5000, completion_tokens=500, is_synthetic=True,
        )
        record_llm_usage(
            self.conn, user_id=self.synth.id, model="qwen3.5",
            prompt_tokens=2000, completion_tokens=300, is_synthetic=True,
        )

    def tearDown(self) -> None:
        self.conn.close()

    def test_all_scope_totals(self) -> None:
        summary = summarize_usage(self.conn, scope="all")
        self.assertEqual(summary["totals"]["events"], 3)
        self.assertEqual(summary["totals"]["total_tokens"], 1200 + 5500 + 2300)
        self.assertEqual(summary["totals"]["distinct_users"], 2)

    def test_human_scope_excludes_synthetic(self) -> None:
        summary = summarize_usage(self.conn, scope="human")
        self.assertEqual(summary["totals"]["events"], 1)
        self.assertEqual(summary["totals"]["total_tokens"], 1200)

    def test_synthetic_scope_only(self) -> None:
        summary = summarize_usage(self.conn, scope="synthetic")
        self.assertEqual(summary["totals"]["events"], 2)
        self.assertEqual(summary["totals"]["total_tokens"], 5500 + 2300)

    def test_per_user_breakdown_has_account_kind(self) -> None:
        summary = summarize_usage(self.conn, scope="all")
        by_user = {row["user_id"]: row for row in summary["by_user"]}
        self.assertEqual(by_user[self.synth.id]["account_kind"], "synthetic")
        self.assertEqual(by_user[self.human.id]["account_kind"], "tester")

    def test_per_model_breakdown(self) -> None:
        summary = summarize_usage(self.conn, scope="all")
        models = {row["model"] for row in summary["by_model"]}
        self.assertEqual(models, {"qwen3:8b", "qwen3.5"})

    def test_single_user_summary_excludes_other_users(self) -> None:
        summary = summarize_usage_for_user(self.conn, user_id=self.human.id)
        self.assertEqual(summary["user_id"], self.human.id)
        self.assertEqual(summary["totals"]["total_tokens"], 1200)
        self.assertEqual(summary["totals"]["events"], 1)
        self.assertEqual(len(summary["by_model"]), 1)

    def test_cost_not_calculated_without_profile(self) -> None:
        summary = summarize_usage(self.conn, scope="all")
        self.assertIsNone(summary["totals"]["estimated_cost_usd"])
        self.assertEqual(summary["totals"]["cost"]["status"], "not_configured")

    def test_events_pagination(self) -> None:
        page = list_usage_events(self.conn, scope="all", limit=2, offset=0)
        self.assertEqual(page["total"], 3)
        self.assertEqual(len(page["data"]), 2)
        self.assertIn("workflow_run_id", page["data"][0])

    def test_summary_since_filters_old_usage(self) -> None:
        self.conn.execute(
            "UPDATE llm_usage SET created_at = '2020-01-01T00:00:00+00:00' WHERE user_id = ?;",
            (self.synth.id,),
        )
        summary = summarize_usage(
            self.conn,
            scope="all",
            since="2026-01-01T00:00:00+00:00",
        )
        self.assertEqual(summary["totals"]["events"], 1)
        self.assertEqual(summary["totals"]["total_tokens"], 1200)


class PricingTests(unittest.TestCase):
    def test_cost_is_none_without_selected_profile(self) -> None:
        cost = estimate_cost_usd("qwen3:8b", 1_000_000, 0)
        self.assertIsNone(cost)

    def test_mistral_profile_uses_official_input_output_split(self) -> None:
        cost = estimate_cost_usd(
            "any-model",
            1_000_000,
            1_000_000,
            profile_id="mistral_large_official_2026_06_24",
        )
        self.assertAlmostEqual(cost, 8.0, places=4)

    def test_cost_result_exposes_source_profile(self) -> None:
        result = estimate_cost(
            1_000_000,
            0,
            profile_id="mistral_large_official_2026_06_24",
        )
        self.assertEqual(result["status"], "calculated")
        self.assertEqual(result["currency"], "USD")
        self.assertEqual(result["cost"], 2.0)
        self.assertEqual(result["profile"]["source_url"], "https://mistral.ai/pricing/")


class BusinessPlanUsageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _fresh_db()
        self.user1 = create_user(self.conn, "u1@beta.io", "User One")
        self.user2 = create_user(self.conn, "u2@beta.io", "User Two")
        self.conn.execute(
            """
            INSERT INTO workflow_runs (id, user_id, workflow_name, status, mode, triggered_by, started_at, finished_at)
            VALUES (10, ?, 'job_search_campaign', 'ok', 'once', 'test', '2026-06-01T00:00:00+00:00', '2026-06-01T01:00:00+00:00');
            """,
            (self.user1.id,),
        )
        record_llm_usage(
            self.conn,
            user_id=self.user1.id,
            model="qwen3.5",
            operation="profile_import",
            prompt_tokens=100,
            completion_tokens=50,
        )
        record_llm_usage(
            self.conn,
            user_id=self.user1.id,
            model="qwen3.5",
            operation="letter_generation",
            prompt_tokens=300,
            completion_tokens=200,
        )
        record_llm_usage(
            self.conn,
            user_id=self.user2.id,
            model="qwen3.5",
            operation="profile_import",
            prompt_tokens=50,
            completion_tokens=25,
        )
        self.conn.execute(
            "UPDATE llm_usage SET created_at = '2026-06-01T00:30:00+00:00' WHERE user_id = ?;",
            (self.user1.id,),
        )
        self.conn.execute(
            "UPDATE llm_usage SET created_at = '2026-06-02T00:30:00+00:00' WHERE user_id = ?;",
            (self.user2.id,),
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()

    def test_business_plan_returns_real_distributions(self) -> None:
        summary = summarize_business_plan_usage(self.conn, scope="human")

        self.assertEqual(summary["totals"]["users"], 2)
        self.assertEqual(summary["totals"]["total_tokens"], 725)
        self.assertEqual(summary["distributions"]["tokens_per_user"]["min"], 75)
        self.assertEqual(summary["distributions"]["tokens_per_user"]["max"], 650)
        self.assertEqual(summary["distributions"]["tokens_per_llm_call"]["max"], 500)
        by_operation = {row["operation"]: row for row in summary["by_operation"]}
        self.assertEqual(by_operation["letter_generation"]["total_tokens"], 500)

    def test_business_plan_campaign_attribution_uses_workflow_window(self) -> None:
        summary = summarize_business_plan_usage(self.conn, scope="human")

        self.assertEqual(len(summary["by_campaign"]), 1)
        self.assertEqual(summary["by_campaign"][0]["workflow_run_id"], 10)
        self.assertEqual(summary["by_campaign"][0]["total_tokens"], 650)
        self.assertEqual(
            summary["by_campaign"][0]["attribution_method"],
            "user_id_and_workflow_time_window",
        )

    def test_business_plan_campaign_attribution_prefers_exact_workflow_run_id(self) -> None:
        self.conn.execute(
            "UPDATE llm_usage SET workflow_run_id = 10, workflow_step_name = 'letter_generation' WHERE user_id = ?;",
            (self.user1.id,),
        )
        self.conn.commit()

        summary = summarize_business_plan_usage(self.conn, scope="human")

        self.assertEqual(summary["by_campaign"][0]["workflow_run_id"], 10)
        self.assertEqual(summary["by_campaign"][0]["attribution_method"], "workflow_run_id")
        self.assertEqual(summary["by_workflow_step"][0]["workflow_step_name"], "letter_generation")

    def test_business_plan_cost_requires_profile(self) -> None:
        no_profile = summarize_business_plan_usage(self.conn, scope="human")
        self.assertEqual(no_profile["totals"]["cost"]["status"], "not_configured")

        with_profile = summarize_business_plan_usage(
            self.conn,
            scope="human",
            cost_profile_id="mistral_large_official_2026_06_24",
        )
        self.assertEqual(with_profile["totals"]["cost"]["status"], "calculated")
        self.assertGreater(with_profile["totals"]["cost"]["cost"], 0)


class OllamaObserverTests(unittest.TestCase):
    def tearDown(self) -> None:
        ollama_client.set_usage_observer(None)

    def test_emit_invokes_observer_with_token_counts(self) -> None:
        captured = {}

        def observer(*, model, prompt_tokens, completion_tokens):
            captured.update(
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )

        ollama_client.set_usage_observer(observer)
        ollama_client._emit_usage(
            "qwen3:8b", {"prompt_eval_count": 321, "eval_count": 99}
        )
        self.assertEqual(captured["model"], "qwen3:8b")
        self.assertEqual(captured["prompt_tokens"], 321)
        self.assertEqual(captured["completion_tokens"], 99)

    def test_observer_failure_does_not_propagate(self) -> None:
        def boom(*, model, prompt_tokens, completion_tokens):
            raise RuntimeError("accounting down")

        ollama_client.set_usage_observer(boom)
        # Must not raise.
        ollama_client._emit_usage("qwen3:8b", {"prompt_eval_count": 1, "eval_count": 1})

    def test_no_observer_is_noop(self) -> None:
        ollama_client.set_usage_observer(None)
        ollama_client._emit_usage("qwen3:8b", {"prompt_eval_count": 1, "eval_count": 1})


class RecorderTests(unittest.TestCase):
    def test_recorder_attributes_synthetic_from_account_kind(self) -> None:
        import tempfile
        from pathlib import Path
        from app.usage.context import (
            llm_usage_attribution,
            reset_current_user_id,
            set_current_user_id,
        )
        from app.usage.recorder import install_db_usage_recorder

        tmp = Path(tempfile.mkdtemp()) / "usage.db"
        conn = sqlite3.connect(tmp)
        conn.executescript(load_schema_sql())
        _migrate_add_columns(conn)
        synth = create_user(conn, "s@harness", "S", account_kind="synthetic")
        conn.commit()
        conn.close()

        install_db_usage_recorder(tmp)
        try:
            set_current_user_id(synth.id)
            with llm_usage_attribution(
                workflow_run_id=99,
                workflow_step_id=12,
                workflow_step_name="profile_import",
                feature_name="workflow",
                operation="profile_import",
                prompt_name="profile_extract",
                prompt_version="v1",
            ):
                ollama_client._emit_usage(
                    "qwen3:8b", {"prompt_eval_count": 50, "eval_count": 10}
                )
        finally:
            reset_current_user_id()
            ollama_client.set_usage_observer(None)

        check = sqlite3.connect(tmp)
        row = check.execute(
            """
            SELECT user_id, total_tokens, is_synthetic, workflow_run_id,
                   workflow_step_id, workflow_step_name, feature_name,
                   operation, prompt_name, prompt_version, provider
            FROM llm_usage;
            """
        ).fetchone()
        check.close()
        self.assertEqual(row[0], synth.id)
        self.assertEqual(row[1], 60)
        self.assertEqual(row[2], 1)
        self.assertEqual(row[3], 99)
        self.assertEqual(row[4], 12)
        self.assertEqual(row[5], "profile_import")
        self.assertEqual(row[6], "workflow")
        self.assertEqual(row[7], "profile_import")
        self.assertEqual(row[8], "profile_extract")
        self.assertEqual(row[9], "v1")
        self.assertEqual(row[10], "ollama")


if __name__ == "__main__":
    unittest.main()
