from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence import (
    create_application,
    create_application_target,
    create_company,
    create_company_intelligence,
    create_job_opening,
    create_source,
    get_application_by_id,
    get_application_target_by_id,
    get_application_target_by_lookup_key,
    get_company_by_canonical_name,
    get_company_by_id,
    get_company_intelligence_by_company_id,
    get_company_intelligence_by_id,
    get_job_opening_by_company_and_url,
    get_job_opening_by_id,
    get_source_by_id,
    get_source_by_lookup_key,
    list_applications_for_company,
    list_applications_for_target,
    update_application,
    update_company_partial,
    upsert_application_target,
    upsert_company,
    upsert_company_intelligence,
    upsert_job_opening,
    upsert_source,
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def count_rows(connection: sqlite3.Connection, table_name: str) -> int:
    row = connection.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()
    return int(row[0])


class DatabasePersistenceTests(unittest.TestCase):
    def test_company_create_read_and_upsert_by_canonical_name(self) -> None:
        root_dir = make_root("db-persistence-company")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                created = create_company(
                    connection,
                    name="Capgemini",
                    canonical_name="capgemini",
                    domain="capgemini.com",
                    company_type="esn_consulting",
                    headquarters_city="Toulouse",
                    has_toulouse_presence=True,
                    spontaneous_application_possible=True,
                    inclusion_reason="Broad inclusion in the Toulouse scope.",
                )
                fetched_by_id = get_company_by_id(connection, created.id)
                fetched_by_name = get_company_by_canonical_name(
                    connection, "capgemini"
                )
                updated = upsert_company(
                    connection,
                    name="Capgemini Engineering",
                    canonical_name="capgemini",
                    domain="capgemini-engineering.com",
                    company_type="esn_consulting",
                    sector="software",
                    headquarters_city="Blagnac",
                    has_toulouse_presence=True,
                    spontaneous_application_possible=True,
                    notes="Updated through the canonical-name upsert path.",
                    inclusion_reason="Still in scope for local-first prospecting.",
                )

                self.assertEqual(created, fetched_by_id)
                self.assertEqual(created, fetched_by_name)
                self.assertEqual(updated.id, created.id)
                self.assertEqual(updated.name, "Capgemini Engineering")
                self.assertEqual(updated.domain, "capgemini-engineering.com")
                self.assertEqual(updated.headquarters_city, "Blagnac")
                self.assertTrue(updated.has_toulouse_presence)
                self.assertTrue(updated.spontaneous_application_possible)
                self.assertEqual(count_rows(connection, "companies"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_company_create_rejects_duplicate_canonical_name(self) -> None:
        root_dir = make_root("db-persistence-company-duplicate")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                create_company(
                    connection,
                    name="Example",
                    canonical_name="example-company",
                )

                with self.assertRaises(sqlite3.IntegrityError):
                    create_company(
                        connection,
                        name="Example Duplicate",
                        canonical_name="example-company",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_company_partial_update_by_id(self) -> None:
        root_dir = make_root("db-persistence-company-partial-update")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Mutable",
                    canonical_name="mutable",
                    domain="mutable.example",
                    headquarters_city="Toulouse",
                    has_toulouse_presence=True,
                    notes="Before",
                )

                updated = update_company_partial(
                    connection,
                    company_id=company.id,
                    updates={
                        "name": "Mutable Labs",
                        "notes": "After",
                        "has_toulouse_presence": False,
                    },
                )

                self.assertIsNotNone(updated)
                assert updated is not None
                self.assertEqual(updated.id, company.id)
                self.assertEqual(updated.name, "Mutable Labs")
                self.assertEqual(updated.notes, "After")
                self.assertFalse(updated.has_toulouse_presence)
                self.assertEqual(updated.domain, "mutable.example")
                self.assertEqual(updated.headquarters_city, "Toulouse")
                self.assertEqual(count_rows(connection, "companies"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_company_intelligence_create_read_and_upsert_by_company_id(self) -> None:
        root_dir = make_root("db-persistence-company-intelligence")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Intel Systems",
                    canonical_name="intel-systems",
                )
                other_company = create_company(
                    connection,
                    name="Other Systems",
                    canonical_name="other-systems",
                )
                created = create_company_intelligence(
                    connection,
                    company_id=company.id,
                    summary_short="Platform engineering employer in Toulouse.",
                    summary_long=(
                        "Builds internal tools and client-facing delivery platforms "
                        "for engineering teams."
                    ),
                    products_or_services="Platform tooling and engineering services.",
                    technical_signals="Python, FastAPI, PostgreSQL, cloud APIs.",
                    software_signals="Backend platform, internal developer tooling.",
                    hiring_signals="Active engineering recruitment page.",
                    why_relevant_for_user="Strong overlap with backend automation.",
                    investigation_status="reviewed",
                    investigation_confidence=0.68,
                )
                fetched_by_id = get_company_intelligence_by_id(
                    connection, created.id
                )
                fetched_by_company = get_company_intelligence_by_company_id(
                    connection, company.id
                )
                other_company_lookup = get_company_intelligence_by_company_id(
                    connection, other_company.id
                )
                updated = upsert_company_intelligence(
                    connection,
                    company_id=company.id,
                    summary_short="Platform and AI-adjacent engineering employer.",
                    summary_long=(
                        "Builds internal tools, delivery platforms, and selective "
                        "AI-enabled workflows for engineering teams."
                    ),
                    products_or_services=(
                        "Platform tooling, consulting delivery support, and "
                        "automation workflows."
                    ),
                    technical_signals="Python, FastAPI, SQLite, Azure.",
                    ai_signals="Applied AI and automation language in hiring copy.",
                    data_signals="Operational reporting and data pipelines.",
                    software_signals="Backend platform, internal tooling, APIs.",
                    hiring_signals="Recurring backend and platform openings.",
                    local_presence_details="Toulouse delivery office and hybrid team.",
                    why_relevant_for_user=(
                        "Relevant backend and automation signals in the local scope."
                    ),
                    investigation_status="completed",
                    investigation_confidence=0.91,
                )

                self.assertEqual(created, fetched_by_id)
                self.assertEqual(created, fetched_by_company)
                self.assertIsNone(other_company_lookup)
                self.assertEqual(updated.id, created.id)
                self.assertEqual(
                    updated.summary_short,
                    "Platform and AI-adjacent engineering employer.",
                )
                self.assertEqual(
                    updated.ai_signals,
                    "Applied AI and automation language in hiring copy.",
                )
                self.assertEqual(
                    updated.local_presence_details,
                    "Toulouse delivery office and hybrid team.",
                )
                self.assertEqual(updated.investigation_status, "completed")
                self.assertEqual(updated.investigation_confidence, 0.91)
                self.assertEqual(count_rows(connection, "company_intelligence"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_company_intelligence_create_rejects_duplicate_company_id(self) -> None:
        root_dir = make_root("db-persistence-company-intelligence-duplicate")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Duplicate Intelligence",
                    canonical_name="duplicate-intelligence",
                )
                create_company_intelligence(
                    connection,
                    company_id=company.id,
                    summary_short="First record.",
                )

                with self.assertRaises(sqlite3.IntegrityError):
                    create_company_intelligence(
                        connection,
                        company_id=company.id,
                        summary_short="Duplicate record.",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_company_intelligence_enforces_company_foreign_key(self) -> None:
        root_dir = make_root("db-persistence-company-intelligence-foreign-key")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                with self.assertRaises(sqlite3.IntegrityError):
                    create_company_intelligence(
                        connection,
                        company_id=9999,
                        summary_short="Missing company should fail.",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_source_create_read_and_upsert_by_lookup_key(self) -> None:
        root_dir = make_root("db-persistence-source")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                created = create_source(
                    connection,
                    source_name="France Travail",
                    source_type="job_board",
                    root_url="https://francetravail.test/jobs",
                    access_mode="html",
                    parser_name="france_travail_jobs",
                )
                fetched_by_id = get_source_by_id(connection, created.id)
                fetched_by_key = get_source_by_lookup_key(
                    connection,
                    source_name="France Travail",
                    source_type="job_board",
                    root_url="https://francetravail.test/jobs",
                )
                updated = upsert_source(
                    connection,
                    source_name="France Travail",
                    source_type="job_board",
                    root_url="https://francetravail.test/jobs",
                    access_mode="api",
                    query_template="/search?q={keyword}",
                    parser_name="france_travail_api",
                    status="active",
                    success_rate=0.91,
                    last_checked_at="2026-03-29T19:30:00Z",
                    notes="Promoted to the main source registry path.",
                )

                self.assertEqual(created, fetched_by_id)
                self.assertEqual(created, fetched_by_key)
                self.assertEqual(updated.id, created.id)
                self.assertEqual(updated.access_mode, "api")
                self.assertEqual(updated.query_template, "/search?q={keyword}")
                self.assertEqual(updated.status, "active")
                self.assertEqual(updated.success_rate, 0.91)
                self.assertEqual(count_rows(connection, "sources_registry"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_source_upsert_rejects_ambiguous_lookup_key(self) -> None:
        root_dir = make_root("db-persistence-source-duplicate")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                create_source(
                    connection,
                    source_name="Welcome to the Jungle",
                    source_type="careers_site",
                    root_url="https://example.test/jobs",
                )
                create_source(
                    connection,
                    source_name="Welcome to the Jungle",
                    source_type="careers_site",
                    root_url="https://example.test/jobs",
                )

                with self.assertRaisesRegex(RuntimeError, "multiple source registry"):
                    upsert_source(
                        connection,
                        source_name="Welcome to the Jungle",
                        source_type="careers_site",
                        root_url="https://example.test/jobs",
                        status="active",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_job_opening_create_read_upsert_and_company_isolation(self) -> None:
        root_dir = make_root("db-persistence-job-opening")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company_a = create_company(
                    connection,
                    name="Alpha Systems",
                    canonical_name="alpha-systems",
                )
                company_b = create_company(
                    connection,
                    name="Beta Systems",
                    canonical_name="beta-systems",
                )
                source = create_source(
                    connection,
                    source_name="Alpha Careers",
                    source_type="careers_site",
                    root_url="https://alpha.test/jobs",
                )
                created = create_job_opening(
                    connection,
                    company_id=company_a.id,
                    source_id=source.id,
                    raw_title="Senior Python Engineer",
                    normalized_title="senior python engineer",
                    normalized_location="Toulouse",
                    remote_type="hybrid",
                    posting_url="https://jobs.test/openings/1",
                    canonical_url="https://jobs.test/openings/python-engineer",
                )
                create_job_opening(
                    connection,
                    company_id=company_b.id,
                    raw_title="Senior Python Engineer",
                    canonical_url="https://jobs.test/openings/python-engineer",
                )
                fetched_by_id = get_job_opening_by_id(connection, created.id)
                fetched_by_key = get_job_opening_by_company_and_url(
                    connection,
                    company_id=company_a.id,
                    canonical_url="https://jobs.test/openings/python-engineer",
                )
                isolated_lookup = get_job_opening_by_company_and_url(
                    connection,
                    company_id=company_b.id,
                    canonical_url="https://jobs.test/openings/python-engineer",
                )
                updated = upsert_job_opening(
                    connection,
                    company_id=company_a.id,
                    source_id=source.id,
                    raw_title="Lead Python Engineer",
                    normalized_title="lead python engineer",
                    normalized_location="Remote",
                    remote_type="full_remote",
                    posting_url="https://jobs.test/openings/1",
                    canonical_url="https://jobs.test/openings/python-engineer",
                    last_seen_at="2026-03-29T19:35:00Z",
                    status="active",
                )

                self.assertEqual(created, fetched_by_id)
                self.assertEqual(created, fetched_by_key)
                self.assertIsNotNone(isolated_lookup)
                self.assertEqual(isolated_lookup.company_id, company_b.id)
                self.assertEqual(updated.id, created.id)
                self.assertEqual(updated.raw_title, "Lead Python Engineer")
                self.assertEqual(updated.remote_type, "full_remote")
                self.assertEqual(updated.status, "active")
                self.assertEqual(count_rows(connection, "job_openings"), 2)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_job_opening_lookup_rejects_ambiguous_duplicates(self) -> None:
        root_dir = make_root("db-persistence-job-opening-duplicate")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Gamma Systems",
                    canonical_name="gamma-systems",
                )
                create_job_opening(
                    connection,
                    company_id=company.id,
                    raw_title="Backend Engineer",
                    canonical_url="https://gamma.test/jobs/backend-engineer",
                )
                create_job_opening(
                    connection,
                    company_id=company.id,
                    raw_title="Backend Engineer Duplicate",
                    canonical_url="https://gamma.test/jobs/backend-engineer",
                )

                with self.assertRaisesRegex(RuntimeError, "multiple job opening"):
                    get_job_opening_by_company_and_url(
                        connection,
                        company_id=company.id,
                        canonical_url="https://gamma.test/jobs/backend-engineer",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_job_opening_upsert_requires_lookup_url(self) -> None:
        root_dir = make_root("db-persistence-job-opening-requires-url")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Delta Systems",
                    canonical_name="delta-systems",
                )

                with self.assertRaisesRegex(ValueError, "canonical_url or posting_url"):
                    upsert_job_opening(
                        connection,
                        company_id=company.id,
                        raw_title="Python Engineer",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_application_target_create_read_and_upsert_by_lookup_key(self) -> None:
        root_dir = make_root("db-persistence-application-target")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Target Systems",
                    canonical_name="target-systems",
                )
                job_opening = create_job_opening(
                    connection,
                    company_id=company.id,
                    raw_title="Platform Engineer",
                    canonical_url="https://target.test/jobs/platform-engineer",
                )
                created = create_application_target(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    apply_type="ats",
                    apply_url="https://target.test/apply/platform-engineer",
                    contact_email="jobs@target.test",
                    contact_name="Talent Team",
                    confidence_score=0.72,
                    recommended_action="Apply through the ATS landing page.",
                )
                fetched_by_id = get_application_target_by_id(connection, created.id)
                fetched_by_key = get_application_target_by_lookup_key(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    apply_type="ats",
                    apply_url="https://target.test/apply/platform-engineer",
                )
                updated = upsert_application_target(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    apply_type="ats",
                    apply_url="https://target.test/apply/platform-engineer",
                    contact_email="platform-hiring@target.test",
                    contact_name="Platform Hiring Team",
                    confidence_score=0.93,
                    recommended_action="Apply now and keep the ATS confirmation.",
                    validated_at="2026-03-29T20:05:00Z",
                )

                self.assertEqual(created, fetched_by_id)
                self.assertEqual(created, fetched_by_key)
                self.assertEqual(updated.id, created.id)
                self.assertEqual(updated.contact_email, "platform-hiring@target.test")
                self.assertEqual(updated.contact_name, "Platform Hiring Team")
                self.assertEqual(updated.confidence_score, 0.93)
                self.assertEqual(
                    updated.recommended_action,
                    "Apply now and keep the ATS confirmation.",
                )
                self.assertEqual(updated.discovered_at, created.discovered_at)
                self.assertEqual(updated.validated_at, "2026-03-29T20:05:00Z")
                self.assertEqual(count_rows(connection, "application_targets"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_application_target_upsert_rejects_ambiguous_lookup_key(self) -> None:
        root_dir = make_root("db-persistence-application-target-duplicate")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Ambiguous Targets",
                    canonical_name="ambiguous-targets",
                )
                job_opening = create_job_opening(
                    connection,
                    company_id=company.id,
                    raw_title="Data Engineer",
                    canonical_url="https://ambiguous.test/jobs/data-engineer",
                )
                create_application_target(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    apply_type="ats",
                    apply_url="https://ambiguous.test/apply/data-engineer",
                )
                create_application_target(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    apply_type="ats",
                    apply_url="https://ambiguous.test/apply/data-engineer",
                )

                with self.assertRaisesRegex(RuntimeError, "multiple application target"):
                    upsert_application_target(
                        connection,
                        company_id=company.id,
                        job_opening_id=job_opening.id,
                        apply_type="ats",
                        apply_url="https://ambiguous.test/apply/data-engineer",
                        contact_name="Hiring Team",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_application_target_upsert_requires_endpoint_lookup(self) -> None:
        root_dir = make_root("db-persistence-application-target-requires-endpoint")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Endpoint Required",
                    canonical_name="endpoint-required",
                )

                with self.assertRaisesRegex(
                    ValueError, "apply_url or contact_email"
                ):
                    upsert_application_target(
                        connection,
                        company_id=company.id,
                        apply_type="spontaneous_email",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_application_create_read_update_and_relation_helpers(self) -> None:
        root_dir = make_root("db-persistence-application")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Application Systems",
                    canonical_name="application-systems",
                )
                job_opening = create_job_opening(
                    connection,
                    company_id=company.id,
                    raw_title="Backend Engineer",
                    canonical_url="https://application.test/jobs/backend-engineer",
                )
                target_a = create_application_target(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    apply_type="ats",
                    apply_url="https://application.test/apply/backend-engineer",
                )
                target_b = create_application_target(
                    connection,
                    company_id=company.id,
                    apply_type="spontaneous_email",
                    contact_email="jobs@application.test",
                )
                created = create_application(
                    connection,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    application_target_id=target_a.id,
                    applied_at="2026-03-29T20:10:00Z",
                    application_type="job_opening",
                    cv_version="cv-v1",
                    message_version="message-v1",
                    contact_used="jobs@application.test",
                    status="draft",
                )
                second_application = create_application(
                    connection,
                    company_id=company.id,
                    application_target_id=target_b.id,
                    applied_at="2026-03-29T20:12:00Z",
                    application_type="spontaneous_email",
                    status="queued",
                )
                fetched_by_id = get_application_by_id(connection, created.id)
                company_applications = list_applications_for_company(
                    connection, company.id
                )
                target_applications = list_applications_for_target(
                    connection, target_a.id
                )
                updated = update_application(
                    connection,
                    application_id=created.id,
                    company_id=company.id,
                    job_opening_id=job_opening.id,
                    application_target_id=target_a.id,
                    applied_at="2026-03-29T20:15:00Z",
                    application_type="job_opening",
                    cv_version="cv-v2",
                    message_version="message-v2",
                    contact_used="platform@application.test",
                    status="submitted",
                    next_followup_at="2026-04-02T09:00:00Z",
                    result="pending",
                    evidence_path="evidence/application-systems/backend.pdf",
                    notes="Submitted through the ATS after a final review.",
                )

                self.assertEqual(created, fetched_by_id)
                self.assertEqual(
                    [record.id for record in company_applications],
                    [created.id, second_application.id],
                )
                self.assertEqual(target_applications, (created,))
                self.assertEqual(updated.id, created.id)
                self.assertEqual(updated.cv_version, "cv-v2")
                self.assertEqual(updated.message_version, "message-v2")
                self.assertEqual(updated.contact_used, "platform@application.test")
                self.assertEqual(updated.status, "submitted")
                self.assertEqual(updated.next_followup_at, "2026-04-02T09:00:00Z")
                self.assertEqual(updated.result, "pending")
                self.assertEqual(
                    updated.evidence_path,
                    "evidence/application-systems/backend.pdf",
                )
                self.assertEqual(
                    updated.notes,
                    "Submitted through the ATS after a final review.",
                )
                self.assertEqual(count_rows(connection, "application_targets"), 2)
                self.assertEqual(count_rows(connection, "applications"), 2)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_application_entities_enforce_foreign_keys(self) -> None:
        root_dir = make_root("db-persistence-application-foreign-keys")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                company = create_company(
                    connection,
                    name="Foreign Key Systems",
                    canonical_name="foreign-key-systems",
                )

                with self.assertRaises(sqlite3.IntegrityError):
                    create_application_target(
                        connection,
                        company_id=company.id + 100,
                        apply_type="ats",
                        apply_url="https://fk.test/apply/missing-company",
                    )

                target = create_application_target(
                    connection,
                    company_id=company.id,
                    apply_type="spontaneous_email",
                    contact_email="jobs@fk.test",
                )

                with self.assertRaises(sqlite3.IntegrityError):
                    create_application(
                        connection,
                        company_id=company.id,
                        application_target_id=target.id + 100,
                        application_type="spontaneous_email",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
