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
from app.cost_audit.instrumentation import JSONLWriter, TokenAuditLLMWrapper
from app.cost_audit.run import main as module_main
from app.cost_audit.runner import DEFAULT_SCENARIO_PATH, load_scenario_file, run_token_audit


class TokenAuditInstrumentationTests(unittest.TestCase):
    def test_tokenizer_only_wrapper_logs_prompt_derived_fields(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            logger = JSONLWriter(root / "calls.jsonl")
            wrapper = TokenAuditLLMWrapper(logger=logger, run_id="run-1", mode="tokenizer_only")
            wrapper.generate(
                "Final prompt built by product code.",
                scenario_id="S_TEST",
                persona_id="P_TEST",
                phase="documents",
                surface="mcp_tool",
                endpoint_or_tool="POST /api/v1/applications",
                mcp_operation_id="create_application_api_v1_applications_post",
                prompt_name="application_materials_combined",
                entity_type="application",
                entity_id="app-1",
                batch_size=5,
                dry_run=True,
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
                "surface",
                "endpoint_or_tool",
                "mcp_operation_id",
                "prompt_name",
                "model",
                "input_tokens",
                "output_tokens",
                "total_tokens",
                "cached_input_tokens",
                "reasoning_tokens",
                "tokenizer",
                "token_count_source",
                "output_token_source",
                "prompt_hash",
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
            }
            self.assertTrue(required.issubset(row))
            self.assertGreater(row["input_tokens"], 0)
            self.assertGreater(row["output_tokens"], 0)
            self.assertNotIn("estimated_cost_eur", row)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_real_llm_mode_requires_explicit_external_flag(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            logger = JSONLWriter(root / "calls.jsonl")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(PermissionError):
                    TokenAuditLLMWrapper(logger=logger, mode="real_llm")
            logger.close()
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TokenAuditRunnerTests(unittest.TestCase):
    def test_runner_exports_required_token_audit_artifacts(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            scenario_path = _scenario_subset(root, "S09_DOCUMENT_GENERATION_VOLUME")
            report = run_token_audit(scenario_path=scenario_path, output_dir=root / "out")

            out = root / "out"
            self.assertTrue((out / "token_audit_llm_calls.jsonl").exists())
            self.assertTrue((out / "token_audit_runs.jsonl").exists())
            self.assertTrue((out / "token_audit_coverage_matrix.csv").exists())
            self.assertTrue((out / "token_audit_report.json").exists())
            self.assertTrue((out / "token_audit_report.md").exists())
            self.assertTrue((out / "token_audit_business_plan_summary.md").exists())
            self.assertTrue(report["valid"])
            self.assertGreater(report["llm_call_count"], 0)
            self.assertIn("mcp_tool", report["by_surface"])
            self.assertIn("fastapi_rest", report["by_surface"])
            self.assertNotIn("total_estimated_cost_eur", report)

            calls = _read_jsonl(out / "token_audit_llm_calls.jsonl")
            runs = _read_jsonl(out / "token_audit_runs.jsonl")
            self.assertEqual(len(calls), report["llm_call_count"])
            self.assertEqual(len(runs), report["scenario_persona_run_count"])
            self.assertTrue(all(row["token_count_source"] == "final_product_prompt" for row in calls))
            self.assertTrue(any(row["surface"] == "mcp_tool" for row in calls))

            with (out / "token_audit_coverage_matrix.csv").open("r", encoding="utf-8", newline="") as handle:
                coverage = list(csv.DictReader(handle))
            self.assertEqual(len(coverage), report["coverage_row_count"])
            self.assertFalse([row for row in coverage if row["executed"] != "True"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_batch_scenario_traces_each_declared_batch_size(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            scenario_path = _scenario_subset(root, "S09_DOCUMENT_GENERATION_VOLUME")
            run_token_audit(scenario_path=scenario_path, output_dir=root / "out")
            calls = _read_jsonl(root / "out" / "token_audit_llm_calls.jsonl")
            batch_sizes = {int(row["batch_size"]) for row in calls}
            self.assertTrue({1, 5, 10, 25, 50, 100, 250}.issubset(batch_sizes))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_module_command_accepts_requested_shape(self) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            scenario_path = _scenario_subset(root, "S01_COST_FLOOR")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = module_main(
                    [
                        "--scenarios",
                        str(scenario_path),
                        "--mode",
                        "tokenizer_only",
                        "--output",
                        str(root / "out"),
                    ]
                )
            payload = json.loads(buffer.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["status"], "ok")
            self.assertTrue((root / "out" / "token_audit_report.json").exists())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_cli_cost_audit_run_remains_dev_gated(self) -> None:
        root = Path(tempfile.mkdtemp())
        stderr = io.StringIO()
        stdout = io.StringIO()
        try:
            scenario_path = _scenario_subset(root, "S01_COST_FLOOR")
            with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                blocked = main(
                    ["cost-audit", "run", "--scenario-file", str(scenario_path), "--output-dir", str(root / "out")]
                )
            self.assertEqual(blocked, 2)
            self.assertIn("dev_cli_disabled", stderr.getvalue())

            with patch.dict(os.environ, {DEV_CLI_ENV_VAR: "1"}), redirect_stdout(stdout):
                exit_code = main(
                    ["cost-audit", "run", "--scenario-file", str(scenario_path), "--output-dir", str(root / "out")]
                )
            payload = json.loads(stdout.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["status"], "ok")
            self.assertTrue((root / "out" / "token_audit_report.json").exists())
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TokenAuditScenarioFixtureTests(unittest.TestCase):
    def test_scenario_file_contains_expected_contract(self) -> None:
        data = load_scenario_file(DEFAULT_SCENARIO_PATH)
        self.assertEqual(data["purpose"], "Audit de consommation LLM pour business plan")
        self.assertEqual(len(data["scenario_runs"]), 16)
        self.assertEqual(len(data["personas"]), 32)
        self.assertTrue(data["measurement_contract"]["log_every_llm_call"])


def _make_scenario_test(scenario_id: str):
    def test(self: unittest.TestCase) -> None:
        root = Path(tempfile.mkdtemp())
        try:
            scenario_path = _scenario_subset(root, scenario_id)
            report = run_token_audit(scenario_path=scenario_path, output_dir=root / "out")
            self.assertTrue(report["valid"])
            self.assertEqual(report["scenario_count"], 1)
            self.assertGreater(report["llm_call_count"], 0)
            calls = _read_jsonl(root / "out" / "token_audit_llm_calls.jsonl")
            self.assertTrue(all(row["scenario_id"] == scenario_id for row in calls))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    return test


for _scenario in load_scenario_file(DEFAULT_SCENARIO_PATH)["scenario_runs"]:
    setattr(
        TokenAuditScenarioFixtureTests,
        f"test_{_scenario['scenario_id'].lower()}",
        _make_scenario_test(_scenario["scenario_id"]),
    )


def _scenario_subset(root: Path, scenario_id: str) -> Path:
    data = load_scenario_file(DEFAULT_SCENARIO_PATH)
    scenario = next(scenario for scenario in data["scenario_runs"] if scenario["scenario_id"] == scenario_id)
    persona_ids = set(scenario["persona_ids"])
    payload = {
        **data,
        "scenario_runs": [scenario],
        "personas": [persona for persona in data["personas"] if persona["persona_id"] in persona_ids],
    }
    path = root / f"{scenario_id}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


if __name__ == "__main__":
    unittest.main()
