from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DockerDeploymentTests(unittest.TestCase):
    def test_dockerfile_uses_package_cli_without_legacy_ui_build(self) -> None:
        dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")

        self.assertNotIn("ui_builder", dockerfile)
        self.assertNotIn("npm run build", dockerfile)
        self.assertNotIn("COPY ui/", dockerfile)
        self.assertIn("fastjobcrawler", dockerfile)
        self.assertIn("--confirm-live-action", dockerfile)
        self.assertIn("/api/v1/health", dockerfile)

    def test_dockerignore_excludes_private_runtime_artifacts(self) -> None:
        dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")

        for pattern in (".env", "var/", "user_data/", "data/", "*.sqlite3"):
            self.assertIn(pattern, dockerignore)

    def test_fastjob_compose_persists_runtime_state(self) -> None:
        compose = (ROOT / "docker-compose.fastjob.yml").read_text(encoding="utf-8")

        self.assertIn("fastjob_var:/app/var", compose)
        self.assertIn("fastjob_user_data:/app/user_data", compose)
        self.assertIn("FASTJOBCRAWLER_DB_PATH: /app/var/fastjobcrawler.sqlite3", compose)
        self.assertIn("127.0.0.1:8420:8420", compose)

    def test_package_includes_database_schema(self) -> None:
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")

        self.assertIn("[tool.setuptools.package-data]", pyproject)
        self.assertIn('"app.db" = ["schema.sql"]', pyproject)


if __name__ == "__main__":
    unittest.main()
