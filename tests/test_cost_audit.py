from __future__ import annotations

import csv
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from app.cli.command_registry import DEV_CLI_ENV_VAR
from app.cli.main import main
from app.cost_audit.instrumentation import CostAuditJSONLLogger, CostAuditLLMWrapper
from app.cost_audit.runner import DEFAULT_SCENARIO_PATH, load_scenario_file, run_cost_audit


class CostAuditInstrumentationTests(unittest.TestCase):
    def test_fake_wrapper_logs_required_fields_without_model_call(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            logger = CostAuditJSONLLogger(root / "calls.jsonl")
            wrapper = CostAuditLLMWrapper(logger=logger, run_id="run-1", mode="fake")
            call = wrapper.call(
                "short prompt",
                scenario_id="S_TEST",
                persona_id="P_TEST",
                phase="documents",
                endpoint_or_tool="POST /api/v1/workflow/artifacts/generate-letters",
                prompt_name="application_materials_combined",
                entity_type="application",
                entity_id="app-1",
                batch_size=5,
                dry_run=True,
                skip_llm=False,
                confirm=True,
                confirm_llm_usage=True,
            )
            logger.close()

            row = json.loads((root / "calls.jsonl").read_text(encoding="utf-8"))
            required = {
                "timestamp",
                "run_id",
                "scenario_id",
                "persona_id",
                "phase",
                "endpoint_or_tool",
                "prompt_name",
                "model",
                "input_tokens",
                "output_tokens",
                "total_tokens",
                "cached_input_tokens",
                "reasoning_tokens",
                "latency_ms",
                "retry_count",
                "success",
                "error_type",
                "entity_type",
                "entity_id",
                "batch_size",
                "dry_run",
                "skip_llm",
                "confirm",
                "confirm_llm_usage",
                "estimated_cost_eur",
                "notes",
            }
            self.assertTrue(required.issubset(row))
            self.assertGreater(call.total_tokens, 0)
            self.assertEqual(row["run_id"], "run-1")
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_real_mode_requires_external_allow_flag(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            logger = CostAuditJSONLLogger(root / "calls.jsonl")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(PermissionError):
                    CostAuditLLMWrapper(logger=logger, mode="real")
            logger.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


class CostAuditRunnerTests(unittest.TestCase):
    def test_runner_exports_jsonl_csv_json_and_markdown_reports(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            report = run_cost_audit(output_dir=root, mode="fake")

            jsonl_path = root / "cost_audit_llm_calls.jsonl"
            csv_path = root / "cost_audit_llm_calls.csv"
            json_report_path = root / "cost_audit_report.json"
            md_path = root / "cost_audit_report.md"
            self.assertTrue(jsonl_path.exists())
            self.assertTrue(csv_path.exists())
            self.assertTrue(json_report_path.exists())
            self.assertTrue(md_path.exists())
            self.assertEqual(report["scenario_count"], 16)
            self.assertEqual(report["persona_count"], 32)
            self.assertGreater(report["llm_call_count"], 16)
            self.assertIn("tokens_per_user_run", report["distributions"])
            self.assertIn("light_user", report["business_plan_recommendations"]["by_segment"])
            self.assertIn("heavy_user", report["business_plan_recommendations"]["by_segment"])
            self.assertIn("pathological_user", report["business_plan_recommendations"]["by_segment"])

            rows = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), report["llm_call_count"])
            self.assertTrue(all(row["run_id"] == report["run_id"] for row in rows))

            with csv_path.open("r", encoding="utf-8", newline="") as handle:
                csv_rows = list(csv.DictReader(handle))
            self.assertEqual(len(csv_rows), report["llm_call_count"])

            persisted = json.loads(json_report_path.read_text(encoding="utf-8"))
            self.assertEqual(persisted["run_id"], report["run_id"])
            self.assertIn("FastJobCrawler LLM cost audit", md_path.read_text(encoding="utf-8"))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_cli_cost_audit_run_is_dev_gated_and_outputs_artifacts(self) -> None:
        root = Path(tempfile.mkdtemp())
        buffer = io.StringIO()
        stderr = io.StringIO()
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                blocked = main(["cost-audit", "run", "--output-dir", str(root)])
            self.assertEqual(blocked, 2)
            self.assertIn("dev_cli_disabled", stderr.getvalue())

            with patch.dict(os.environ, {DEV_CLI_ENV_VAR: "1"}), redirect_stdout(buffer):
                exit_code = main(["cost-audit", "run", "--output-dir", str(root)])

            payload = json.loads(buffer.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["status"], "ok")
            self.assertTrue((root / "cost_audit_report.json").exists())
        finally:
            shutil.rmtree(root, ignore_errors=True)


class CostAuditScenarioFixtureTests(unittest.TestCase):
    def test_scenario_file_contains_expected_contract(self) -> None:
        data = load_scenario_file(DEFAULT_SCENARIO_PATH)
        self.assertEqual(data["purpose"], "Audit de consommation LLM pour business plan")
        self.assertEqual(len(data["scenario_runs"]), 16)
        self.assertEqual(len(data["personas"]), 32)
        self.assertTrue(data["measurement_contract"]["log_every_llm_call"])


def _make_scenario_test(scenario_id: str):
    def test(self: unittest.TestCase) -> None:
        data = load_scenario_file(DEFAULT_SCENARIO_PATH)
        scenario = next(s for s in data["scenario_runs"] if s["scenario_id"] == scenario_id)
        persona_ids = {p["persona_id"] for p in data["personas"]}
        self.assertTrue(scenario["persona_ids"])
        self.assertTrue(set(scenario["persona_ids"]).issubset(persona_ids))
        self.assertTrue(scenario["must_include"])
        root = Path(tempfile.mkdtemp())
        try:
            scenario_file = root / "one_scenario.json"
            scenario_file.write_text(
                json.dumps(
                    {
                        **data,
                        "scenario_runs": [scenario],
                        "personas": [
                            p for p in data["personas"] if p["persona_id"] in scenario["persona_ids"]
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            report = run_cost_audit(scenario_path=scenario_file, output_dir=root / "out", mode="fake")
            self.assertEqual(report["scenario_count"], 1)
            self.assertGreaterEqual(report["llm_call_count"], 1)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    return test


for _scenario in load_scenario_file(DEFAULT_SCENARIO_PATH)["scenario_runs"]:
    setattr(
        CostAuditScenarioFixtureTests,
        f"test_{_scenario['scenario_id'].lower()}",
        _make_scenario_test(_scenario["scenario_id"]),
    )


if __name__ == "__main__":
    unittest.main()
