"""Tests for EVO-0084 Bug 4: --root-dir must be propagated to load_config in letter CLI."""

from __future__ import annotations

import argparse
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

_SILENT_STDERR = io.StringIO()


class TestGenerateLettersRootDir(unittest.TestCase):
    def test_root_dir_passed_to_load_config(self) -> None:
        """handle_workflow_generate_letters passes args.root_dir to load_config."""
        test_root = Path("/tmp/test_root_letters")
        args = argparse.Namespace(
            root_dir=test_root,
            limit=None,
            dry_run=True,
            model=None,
        )
        mock_config = MagicMock()
        mock_config.paths.root_dir = test_root
        mock_config.paths.data_dir = test_root / "var"

        with (
            patch("app.config.load_config", return_value=mock_config) as mock_load,
            patch("app.db.bootstrap_from_config", return_value=str(test_root / "var" / "db.sqlite")),
            patch("app.db.connect_database", return_value=MagicMock()),
            patch(
                "app.llm.motivation_writer.run_motivation_pipeline",
                return_value={"status": "ok", "generated": 0},
            ),
            patch.object(sys, "stdout", io.StringIO()),
            patch.object(sys, "stderr", io.StringIO()),
        ):
            from app.cli.workflow_generate_letters import handle_workflow_generate_letters  # noqa: PLC0415

            handle_workflow_generate_letters(args)

        mock_load.assert_called_once_with(test_root)

    def test_root_dir_none_passed_through(self) -> None:
        """handle_workflow_generate_letters passes None root_dir through unchanged."""
        args = argparse.Namespace(
            root_dir=None,
            limit=None,
            dry_run=True,
            model=None,
        )
        mock_config = MagicMock()
        mock_config.paths.root_dir = Path(".")
        mock_config.paths.data_dir = Path("./var")

        with (
            patch("app.config.load_config", return_value=mock_config) as mock_load,
            patch("app.db.bootstrap_from_config", return_value="./var/db.sqlite"),
            patch("app.db.connect_database", return_value=MagicMock()),
            patch(
                "app.llm.motivation_writer.run_motivation_pipeline",
                return_value={"status": "ok", "generated": 0},
            ),
            patch.object(sys, "stdout", io.StringIO()),
            patch.object(sys, "stderr", io.StringIO()),
        ):
            from app.cli.workflow_generate_letters import handle_workflow_generate_letters  # noqa: PLC0415

            handle_workflow_generate_letters(args)

        mock_load.assert_called_once_with(None)


class TestConvertLettersPdfRootDir(unittest.TestCase):
    def test_root_dir_passed_to_load_config(self) -> None:
        """handle_workflow_convert_letters_pdf passes args.root_dir to load_config."""
        test_root = Path("/tmp/test_root_pdf")
        args = argparse.Namespace(root_dir=test_root)

        mock_config = MagicMock()
        # letters_dir.exists() must return False so the function exits early
        mock_letters_dir = MagicMock()
        mock_letters_dir.exists.return_value = False
        mock_config.paths.data_dir.__truediv__.return_value = mock_letters_dir

        with (
            patch("app.config.load_config", return_value=mock_config) as mock_load,
            patch("builtins.print"),
        ):
            from app.cli.workflow_convert_letters_pdf import handle_workflow_convert_letters_pdf  # noqa: PLC0415

            handle_workflow_convert_letters_pdf(args)

        mock_load.assert_called_once_with(test_root)

    def test_root_dir_none_passed_through(self) -> None:
        """handle_workflow_convert_letters_pdf passes None root_dir through unchanged."""
        args = argparse.Namespace(root_dir=None)

        mock_config = MagicMock()
        mock_letters_dir = MagicMock()
        mock_letters_dir.exists.return_value = False
        mock_config.paths.data_dir.__truediv__.return_value = mock_letters_dir

        with (
            patch("app.config.load_config", return_value=mock_config) as mock_load,
            patch("builtins.print"),
        ):
            from app.cli.workflow_convert_letters_pdf import handle_workflow_convert_letters_pdf  # noqa: PLC0415

            handle_workflow_convert_letters_pdf(args)

        mock_load.assert_called_once_with(None)


if __name__ == "__main__":
    unittest.main()
