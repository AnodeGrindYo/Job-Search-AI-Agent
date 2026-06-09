from __future__ import annotations

import argparse
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from unittest.mock import Mock

from app.cli.command_registry import (
    COMMAND_SPECS,
    COMMAND_SPECS_BY_NAME,
    CONFIRMATION_FLAGS,
    DEV_CLI_ENV_VAR,
    HIGH_RISK_LEVELS,
    VALID_RISK_LEVELS,
    VALID_ROLES,
    CliCommandSpec,
    enforce_command_guard,
    iter_command_specs,
    required_confirmation_flag,
)
from app.cli.main import build_parser, main


def _parser_command_paths() -> set[str]:
    parser = build_parser()
    paths: set[str] = set()

    def walk(current: argparse.ArgumentParser, prefix: tuple[str, ...]) -> None:
        for action in current._actions:
            if isinstance(action, argparse._SubParsersAction):
                for name, subparser in action.choices.items():
                    path = (*prefix, name)
                    paths.add(" ".join(path))
                    walk(subparser, path)

    walk(parser, ())
    return paths


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        exit_code = main(argv)
    return exit_code, stdout.getvalue(), stderr.getvalue()


def _guard_args(command: str, **overrides: object) -> argparse.Namespace:
    parts = command.split()
    values: dict[str, object] = {
        "command": parts[0],
        "applications_command": None,
        "companies_command": None,
        "config_command": None,
        "crawl_command": None,
        "db_command": None,
        "github_skills_command": None,
        "openings_command": None,
        "profile_command": None,
        "reporting_command": None,
        "sources_command": None,
        "planning_override_command": None,
        "workflow_command": None,
        "confirm_live_action": False,
        "confirm_external_write": False,
        "confirm_destructive": False,
        "confirm_secret_sensitive": False,
        "confirm_legacy": False,
        "handler": Mock(return_value=0),
    }
    if len(parts) > 1:
        values[f"{parts[0].replace('-', '_')}_command"] = parts[1]
    if len(parts) > 2 and parts[0] == "sources" and parts[1] == "planning-override":
        values["planning_override_command"] = parts[2]
    values.update(overrides)
    return argparse.Namespace(**values)


class CliCommandRegistryTests(unittest.TestCase):
    def test_every_parser_command_has_registry_classification(self) -> None:
        self.assertEqual(_parser_command_paths(), set(COMMAND_SPECS_BY_NAME))

    def test_commands_listing_groups_commands_by_role(self) -> None:
        exit_code, stdout, stderr = _run_cli(["commands"])
        payload = json.loads(stdout)

        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        self.assertIn("USER / PRODUCT", payload["groups"])
        self.assertIn("ADMIN", payload["groups"])
        self.assertIn("OPERATOR", payload["groups"])
        self.assertIn("DEV / TEST", payload["groups"])
        self.assertIn("LEGACY", payload["groups"])

    def test_commands_product_view_only_shows_product_visible_user_commands(self) -> None:
        exit_code, stdout, _stderr = _run_cli(["commands", "--product"])
        payload = json.loads(stdout)
        commands = payload["groups"]["USER / PRODUCT"]

        self.assertEqual(exit_code, 0)
        self.assertGreater(len(commands), 0)
        self.assertTrue(all(command["role"] == "user" for command in commands))
        self.assertTrue(all(command["product_visible"] for command in commands))
        self.assertNotIn("ADMIN", payload["groups"])
        self.assertIn("openings list", {command["name"] for command in commands})
        high_risk_names = {
            spec.name
            for spec in COMMAND_SPECS
            if spec.risk_level in HIGH_RISK_LEVELS or spec.role == "legacy"
        }
        self.assertTrue(
            high_risk_names.isdisjoint({command["name"] for command in commands})
        )

    def test_dev_command_blocked_without_explicit_dev_mode(self) -> None:
        exit_code, _stdout, stderr = _run_cli(["crawl", "dispatch-stub"])
        payload = json.loads(stderr)

        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["error"], "dev_cli_disabled")
        self.assertEqual(payload["command"], "crawl dispatch-stub")

    def test_dev_command_allowed_with_explicit_dev_mode(self) -> None:
        with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}):
            exit_code, stdout, stderr = _run_cli(["crawl", "dispatch-stub"])

        payload = json.loads(stdout)
        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        self.assertIsInstance(payload, list)

    def test_product_command_not_blocked(self) -> None:
        exit_code, stdout, stderr = _run_cli(["commands", "--product"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        self.assertIn("openings list", stdout)

    def test_external_write_command_blocked_without_confirmation(self) -> None:
        args = _guard_args("applications sync-sheet")
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = enforce_command_guard(args)

        payload = json.loads(stderr.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["command"], "applications sync-sheet")
        self.assertEqual(payload["role"], "operator")
        self.assertEqual(payload["risk_level"], "external_write")
        self.assertEqual(
            payload["required_confirmation_flag"], "--confirm-external-write"
        )

    def test_external_write_command_allowed_with_confirmation(self) -> None:
        args = _guard_args("applications sync-sheet", confirm_external_write=True)

        self.assertIsNone(enforce_command_guard(args))

    def test_live_action_command_blocked_without_confirmation(self) -> None:
        args = _guard_args("workflow run-continuously")
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = enforce_command_guard(args)

        payload = json.loads(stderr.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["command"], "workflow run-continuously")
        self.assertEqual(payload["role"], "operator")
        self.assertEqual(payload["risk_level"], "live_action")
        self.assertEqual(payload["required_confirmation_flag"], "--confirm-live-action")

    def test_live_action_command_allowed_with_confirmation(self) -> None:
        args = _guard_args("workflow run-continuously", confirm_live_action=True)

        self.assertIsNone(enforce_command_guard(args))

    def test_migration_destructive_command_blocked_without_confirmation(self) -> None:
        spec = CliCommandSpec(
            name="synthetic-migration",
            module="tests",
            role="operator",
            risk_level="migration_destructive",
            product_visible=False,
        )
        args = _guard_args("synthetic-migration")
        stderr = io.StringIO()

        with patch.dict(COMMAND_SPECS_BY_NAME, {spec.name: spec}), redirect_stderr(stderr):
            exit_code = enforce_command_guard(args)

        payload = json.loads(stderr.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["risk_level"], "migration_destructive")
        self.assertEqual(payload["required_confirmation_flag"], "--confirm-destructive")

    def test_secret_sensitive_command_blocked_without_confirmation(self) -> None:
        spec = CliCommandSpec(
            name="synthetic-secret",
            module="tests",
            role="operator",
            risk_level="secret_sensitive",
            product_visible=False,
        )
        args = _guard_args("synthetic-secret")
        stderr = io.StringIO()

        with patch.dict(COMMAND_SPECS_BY_NAME, {spec.name: spec}), redirect_stderr(stderr):
            exit_code = enforce_command_guard(args)

        payload = json.loads(stderr.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["risk_level"], "secret_sensitive")
        self.assertEqual(
            payload["required_confirmation_flag"], "--confirm-secret-sensitive"
        )

    def test_legacy_high_risk_command_blocked_without_confirmation(self) -> None:
        args = _guard_args("reporting init-sheet")
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = enforce_command_guard(args)

        payload = json.loads(stderr.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["role"], "legacy")
        self.assertEqual(payload["required_confirmation_flag"], "--confirm-legacy")

    def test_blocked_command_does_not_call_handler(self) -> None:
        handler = Mock(return_value=0)
        args = _guard_args("workflow stop-worker", handler=handler)

        with redirect_stderr(io.StringIO()):
            if enforce_command_guard(args) is None:
                handler(args)

        handler.assert_not_called()

    def test_confirmation_error_message_includes_command_role_risk_and_flag(self) -> None:
        args = _guard_args("workflow stop-worker")
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            enforce_command_guard(args)

        payload = json.loads(stderr.getvalue())
        self.assertIn("workflow stop-worker", payload["message"])
        self.assertIn("role=operator", payload["message"])
        self.assertIn("risk=live_action", payload["message"])
        self.assertIn("--confirm-live-action", payload["message"])

    def test_global_confirmation_flag_works_after_subcommand(self) -> None:
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_cli_confirm_")).resolve()
        try:
            exit_code, stdout, stderr = _run_cli(
                [
                    "workflow",
                    "stop-worker",
                    "--confirm-live-action",
                    "--root-dir",
                    str(root_dir),
                ]
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

        self.assertEqual(exit_code, 1)
        self.assertEqual(stderr, "")
        self.assertIn("no_worker", stdout)

    def test_high_risk_command_metadata_marks_non_product_visible(self) -> None:
        high_risk = [
            spec
            for spec in COMMAND_SPECS
            if spec.risk_level
            in {"live_action", "migration_destructive", "secret_sensitive"}
        ]
        self.assertGreater(len(high_risk), 0)
        self.assertTrue(all(not spec.product_visible for spec in high_risk))

    def test_product_visible_commands_are_not_high_risk(self) -> None:
        self.assertFalse(
            [
                spec.name
                for spec in COMMAND_SPECS
                if spec.product_visible
                and (spec.risk_level in HIGH_RISK_LEVELS or spec.role == "legacy")
            ]
        )

    def test_config_doctor_is_product_visible(self) -> None:
        spec = COMMAND_SPECS_BY_NAME["config doctor"]
        self.assertEqual(spec.role, "user")
        self.assertTrue(spec.product_visible)

    def test_config_doctor_runs_and_reports_hygiene(self) -> None:
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_cli_doctor_")).resolve()
        try:
            exit_code, stdout, stderr = _run_cli(
                ["config", "doctor", "--root-dir", str(root_dir)]
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        payload = json.loads(stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertIn("checks", payload)
        self.assertIn("limitations", payload)

    def test_admin_commands_are_not_product_visible(self) -> None:
        self.assertTrue(
            all(not spec.product_visible for spec in COMMAND_SPECS if spec.role == "admin")
        )

    def test_operator_commands_are_not_product_visible(self) -> None:
        self.assertTrue(
            all(not spec.product_visible for spec in COMMAND_SPECS if spec.role == "operator")
        )

    def test_legacy_commands_are_clearly_marked(self) -> None:
        legacy = [spec for spec in COMMAND_SPECS if spec.role == "legacy"]

        self.assertGreater(len(legacy), 0)
        self.assertTrue(all(not spec.product_visible for spec in legacy))
        self.assertTrue(all(spec.replacement for spec in legacy))

    def test_no_command_has_unknown_role(self) -> None:
        self.assertTrue(all(spec.role in VALID_ROLES for spec in COMMAND_SPECS))

    def test_no_command_has_unknown_risk_level(self) -> None:
        self.assertTrue(
            all(spec.risk_level in VALID_RISK_LEVELS for spec in COMMAND_SPECS)
        )

    def test_product_visible_commands_do_not_have_forbidden_risk(self) -> None:
        forbidden = {"live_action", "migration_destructive", "secret_sensitive"}

        self.assertFalse(
            [
                spec.name
                for spec in COMMAND_SPECS
                if spec.product_visible and spec.risk_level in forbidden
            ]
        )

    def test_required_confirmation_flags_are_defined_for_all_high_risk_commands(
        self,
    ) -> None:
        high_risk = [
            spec
            for spec in COMMAND_SPECS
            if spec.risk_level in HIGH_RISK_LEVELS
            or (spec.role == "legacy" and spec.requires_confirmation)
        ]

        self.assertGreater(len(high_risk), 0)
        self.assertTrue(all(required_confirmation_flag(spec) for spec in high_risk))

    def test_dev_high_risk_command_requires_dev_mode_and_confirmation(self) -> None:
        spec = CliCommandSpec(
            name="synthetic-dev-live",
            module="tests",
            role="dev",
            risk_level="live_action",
            product_visible=False,
            requires_dev_mode=True,
        )
        args = _guard_args("synthetic-dev-live")

        with patch.dict(COMMAND_SPECS_BY_NAME, {spec.name: spec}):
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                self.assertEqual(enforce_command_guard(args), 2)
            self.assertEqual(json.loads(stderr.getvalue())["error"], "dev_cli_disabled")

            with patch.dict("os.environ", {DEV_CLI_ENV_VAR: "1"}):
                stderr = io.StringIO()
                with redirect_stderr(stderr):
                    self.assertEqual(enforce_command_guard(args), 2)
                self.assertEqual(
                    json.loads(stderr.getvalue())["error"],
                    "high_risk_cli_confirmation_required",
                )

                confirmed_args = _guard_args(
                    "synthetic-dev-live",
                    confirm_live_action=True,
                )
                self.assertIsNone(enforce_command_guard(confirmed_args))

    def test_command_registry_is_deterministic_and_has_stable_listing_order(self) -> None:
        names = [spec.name for spec in COMMAND_SPECS]
        listed = list(iter_command_specs())
        listed_keys = [(spec.role, spec.name) for spec in listed]
        role_order = {role: index for index, role in enumerate(VALID_ROLES)}

        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(
            listed_keys,
            sorted(listed_keys, key=lambda item: (role_order[item[0]], item[1])),
        )


if __name__ == "__main__":
    unittest.main()
