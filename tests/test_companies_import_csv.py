"""Tests for the companies import-csv CLI handler."""
from __future__ import annotations

import csv
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path


class TestImportCsvHelpers(unittest.TestCase):
    """Unit tests for pure helpers (no DB)."""

    def test_canonical_basic(self):
        from app.cli.companies.import_csv import _canonical
        self.assertEqual(_canonical("Capgemini"), "capgemini")
        self.assertEqual(_canonical("  Sopra  Steria  "), "sopra steria")
        self.assertEqual(_canonical("CGI"), "cgi")

    def test_extract_domain(self):
        from app.cli.companies.import_csv import _extract_domain
        self.assertEqual(
            _extract_domain("https://www.capgemini.com/fr-fr/carrieres/"),
            "capgemini.com",
        )
        self.assertEqual(
            _extract_domain("https://careers.soprasteria.com/jobs"),
            "careers.soprasteria.com",
        )
        self.assertIsNone(_extract_domain(""))
        self.assertIsNone(_extract_domain(None))

    def test_deduplicate_keeps_first(self):
        from app.cli.companies.import_csv import _deduplicate
        rows = [
            {"Entreprise": "Capgemini", "URL": "https://cap.com"},
            {"Entreprise": "capgemini", "URL": ""},
        ]
        result = _deduplicate(rows, "Entreprise", "URL")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["URL"], "https://cap.com")

    def test_deduplicate_prefers_url(self):
        from app.cli.companies.import_csv import _deduplicate
        rows = [
            {"Entreprise": "CGI", "URL": ""},
            {"Entreprise": "CGI", "URL": "https://cgi.com"},
        ]
        result = _deduplicate(rows, "Entreprise", "URL")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["URL"], "https://cgi.com")

    def test_deduplicate_skips_empty_names(self):
        from app.cli.companies.import_csv import _deduplicate
        rows = [
            {"Entreprise": "", "URL": ""},
            {"Entreprise": "Atos", "URL": ""},
        ]
        result = _deduplicate(rows, "Entreprise", "URL")
        self.assertEqual(len(result), 1)


class TestImportCompaniesFromRows(unittest.TestCase):
    """Integration tests with a real SQLite database."""

    def setUp(self):
        from app.db.bootstrap import bootstrap_database
        self.tmp = tempfile.mkdtemp()
        self.db_path = Path(os.path.join(self.tmp, "test.db"))
        bootstrap_database(self.db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def tearDown(self):
        self.conn.close()

    def _rows(self, **overrides):
        base = {
            "Entreprise": "TestCo",
            "Commune (à préciser)": "Toulouse / Labège",
            "Type": "ESN / Conseil",
            "Lien candidature / carrière": "https://testco.com/careers",
        }
        base.update(overrides)
        return [base]

    def test_import_creates_company_and_source(self):
        from app.cli.companies.import_csv import import_companies_from_rows
        result = import_companies_from_rows(self.conn, self._rows())
        self.assertEqual(result["companies_created"], 1)
        self.assertEqual(result["sources_created"], 1)
        self.assertEqual(result["errors"], [])

        row = self.conn.execute("SELECT * FROM companies WHERE canonical_name = 'testco'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["name"], "TestCo")
        self.assertEqual(row["headquarters_city"], "Toulouse")
        self.assertEqual(row["careers_url"], "https://testco.com/careers")

        src = self.conn.execute(
            "SELECT * FROM sources_registry WHERE source_type = 'company_careers' AND root_url = 'https://testco.com/careers'"
        ).fetchone()
        self.assertIsNotNone(src)
        self.assertEqual(src["source_name"], "TestCo")

    def test_import_updates_existing_company(self):
        from app.cli.companies.import_csv import import_companies_from_rows
        import_companies_from_rows(self.conn, self._rows())
        result = import_companies_from_rows(
            self.conn,
            self._rows(**{"Lien candidature / carrière": "https://testco.com/new-careers"}),
        )
        self.assertEqual(result["companies_updated"], 1)
        row = self.conn.execute("SELECT * FROM companies WHERE canonical_name = 'testco'").fetchone()
        self.assertEqual(row["careers_url"], "https://testco.com/new-careers")

    def test_import_skip_sources(self):
        from app.cli.companies.import_csv import import_companies_from_rows
        result = import_companies_from_rows(
            self.conn,
            self._rows(),
            register_sources=False,
        )
        self.assertEqual(result["companies_created"], 1)
        self.assertEqual(result["sources_created"], 0)

    def test_import_no_url_skips_source(self):
        from app.cli.companies.import_csv import import_companies_from_rows
        result = import_companies_from_rows(
            self.conn,
            self._rows(**{"Lien candidature / carrière": ""}),
        )
        self.assertEqual(result["companies_created"], 1)
        self.assertEqual(result["sources_created"], 0)

    def test_import_multiple_rows(self):
        from app.cli.companies.import_csv import import_companies_from_rows
        rows = [
            {
                "Entreprise": "Alpha",
                "Commune (à préciser)": "Toulouse",
                "Type": "ESN",
                "Lien candidature / carrière": "https://alpha.com/careers",
            },
            {
                "Entreprise": "Beta",
                "Commune (à préciser)": "Blagnac",
                "Type": "Conseil",
                "Lien candidature / carrière": "",
            },
            {
                "Entreprise": "Gamma",
                "Commune (à préciser)": "",
                "Type": "",
                "Lien candidature / carrière": "https://gamma.io/jobs",
            },
        ]
        result = import_companies_from_rows(self.conn, rows)
        self.assertEqual(result["companies_created"], 3)
        self.assertEqual(result["sources_created"], 2)
        self.assertEqual(result["total_rows"], 3)

    def test_import_empty_city_does_not_default_to_toulouse(self):
        from app.cli.companies.import_csv import import_companies_from_rows

        result = import_companies_from_rows(
            self.conn,
            self._rows(**{"Commune (à préciser)": ""}),
        )

        self.assertEqual(result["companies_created"], 1)
        row = self.conn.execute("SELECT * FROM companies WHERE canonical_name = 'testco'").fetchone()
        self.assertIsNone(row["headquarters_city"])

    def test_api_import_payload_default_city_is_neutral(self):
        from app.server.routes.companies import CompanyImportPayload

        payload = CompanyImportPayload(rows=[])

        self.assertIsNone(payload.default_city)


class TestReadCsv(unittest.TestCase):
    """Test CSV reading with BOM and various delimiters."""

    def test_read_csv_comma(self):
        from app.cli.companies.import_csv import _read_csv
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8-sig", newline="",
        )
        try:
            writer = csv.writer(tmp)
            writer.writerow(["Entreprise", "Type"])
            writer.writerow(["Capgemini", "ESN"])
            writer.writerow(["Atos", "Conseil"])
            tmp.close()
            rows = _read_csv(Path(tmp.name))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["Entreprise"], "Capgemini")
        finally:
            os.unlink(tmp.name)


if __name__ == "__main__":
    unittest.main()
