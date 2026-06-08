from __future__ import annotations

import argparse
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from app.cli.command_registry import (
    COMMAND_SPECS,
    COMMAND_SPECS_BY_NAME,
    DEV_CLI_ENV_VAR,
    VALID_RISK_LEVELS,
    VALID_ROLES,
    iter_command_specs,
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

    def test_high_risk_command_metadata_marks_non_product_visible(self) -> None:
        high_risk = [
            spec
            for spec in COMMAND_SPECS
            if spec.risk_level
            in {"live_action", "migration_destructive", "secret_sensitive"}
        ]
        self.assertGreater(len(high_risk), 0)
        self.assertTrue(all(not spec.product_visible for spec in high_risk))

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
