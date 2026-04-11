from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence.source_candidates import (
    VALID_REVIEW_STATUSES,
    detect_source_candidate_duplicate_match,
    normalize_candidate_domain_for_match,
    normalize_candidate_label_for_match,
    SourceCandidateRecord,
    create_source_candidate,
    extract_domain,
    get_source_candidate_by_dedupe_key,
    get_source_candidate_by_id,
    list_source_candidates,
    mark_candidate_promoted,
    normalize_url_for_dedupe,
    update_source_candidate_review,
    upsert_source_candidate,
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


class NormalizeUrlForDedupeTests(unittest.TestCase):
    def test_strips_trailing_slash(self) -> None:
        self.assertEqual(
            normalize_url_for_dedupe("https://example.com/jobs/"),
            "https://example.com/jobs",
        )

    def test_lowercases_host(self) -> None:
        self.assertEqual(
            normalize_url_for_dedupe("https://EXAMPLE.COM/Jobs"),
            "https://example.com/Jobs",
        )

    def test_removes_default_port_443(self) -> None:
        self.assertEqual(
            normalize_url_for_dedupe("https://example.com:443/jobs"),
            "https://example.com/jobs",
        )

    def test_removes_default_port_80(self) -> None:
        self.assertEqual(
            normalize_url_for_dedupe("http://example.com:80/jobs"),
            "http://example.com/jobs",
        )

    def test_preserves_non_default_port(self) -> None:
        self.assertEqual(
            normalize_url_for_dedupe("https://example.com:8080/jobs"),
            "https://example.com:8080/jobs",
        )

    def test_bare_domain_produces_stable_key(self) -> None:
        key = normalize_url_for_dedupe("https://example.com/")
        self.assertEqual(key, "https://example.com")


class ExtractDomainTests(unittest.TestCase):
    def test_extracts_hostname(self) -> None:
        self.assertEqual(extract_domain("https://www.example.com/jobs"), "www.example.com")

    def test_returns_none_for_no_host(self) -> None:
        self.assertIsNone(extract_domain("not-a-url"))


class DuplicateNormalizationTests(unittest.TestCase):
    def test_label_normalization_removes_noise_and_accents(self) -> None:
        self.assertEqual(
            normalize_candidate_label_for_match("Offres d'emploi Acmé Careers"),
            "acme",
        )

    def test_domain_normalization_strips_common_prefix(self) -> None:
        self.assertEqual(
            normalize_candidate_domain_for_match("https://jobs.example.com/careers"),
            "example.com",
        )

    def test_domain_normalization_keeps_ats_host_and_first_segment(self) -> None:
        self.assertEqual(
            normalize_candidate_domain_for_match(
                "https://boards.greenhouse.io/acme/jobs/123"
            ),
            "boards.greenhouse.io/acme",
        )


class SourceCandidateCRUDTests(unittest.TestCase):
    def test_create_and_get_by_id(self) -> None:
        root_dir = make_root("sc-crud-create")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://remote-jobs.example.com/dev",
                    source_name="Remote Jobs Example",
                    source_type_candidate="remote_job_board",
                    access_mode_candidate="html",
                    discovery_method="awesome_list",
                    discovery_query="remote jobs",
                    discovered_from_url="https://github.com/example/awesome-list",
                    confidence_score=0.6,
                    is_promotable=True,
                )
                connection.commit()

                self.assertIsInstance(record, SourceCandidateRecord)
                self.assertGreater(record.id, 0)
                self.assertEqual(record.discovered_url, "https://remote-jobs.example.com/dev")
                self.assertEqual(record.source_name, "Remote Jobs Example")
                self.assertEqual(record.source_type_candidate, "remote_job_board")
                self.assertTrue(record.is_promotable)
                self.assertEqual(record.confidence_score, 0.6)
                self.assertIsNotNone(record.dedupe_key)
                self.assertEqual(record.domain, "remote-jobs.example.com")
                self.assertEqual(record.review_status, "pending")
                self.assertIsNone(record.discovery_session_id)

                fetched = get_source_candidate_by_id(connection, record.id)
                self.assertIsNotNone(fetched)
                self.assertEqual(fetched.id, record.id)
                self.assertEqual(fetched.discovered_url, record.discovered_url)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_get_by_id_returns_none_for_missing(self) -> None:
        root_dir = make_root("sc-crud-missing")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self.assertIsNone(get_source_candidate_by_id(connection, 999))
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_get_by_dedupe_key(self) -> None:
        root_dir = make_root("sc-crud-dedupe")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://jobs.example.com/",
                    source_name="Jobs Example",
                )
                connection.commit()

                fetched = get_source_candidate_by_dedupe_key(
                    connection, record.dedupe_key
                )
                self.assertIsNotNone(fetched)
                self.assertEqual(fetched.id, record.id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_upsert_creates_new_record(self) -> None:
        root_dir = make_root("sc-upsert-create")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record, created = upsert_source_candidate(
                    connection,
                    discovered_url="https://newboard.example.com/jobs",
                    source_name="New Board",
                    source_type_candidate="job_board",
                    confidence_score=0.5,
                    is_promotable=True,
                )
                connection.commit()

                self.assertTrue(created)
                self.assertEqual(record.source_name, "New Board")
                self.assertEqual(count_rows(connection, "source_candidates"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_upsert_updates_existing_record(self) -> None:
        root_dir = make_root("sc-upsert-update")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record1, created1 = upsert_source_candidate(
                    connection,
                    discovered_url="https://board.example.com/",
                    source_name="Board V1",
                    confidence_score=0.3,
                    is_promotable=True,
                )
                record2, created2 = upsert_source_candidate(
                    connection,
                    discovered_url="https://board.example.com/",
                    source_name="Board V2",
                    confidence_score=0.7,
                    is_promotable=True,
                )
                connection.commit()

                self.assertTrue(created1)
                self.assertFalse(created2)
                self.assertEqual(record2.source_name, "Board V2")
                self.assertEqual(record2.confidence_score, 0.7)
                self.assertEqual(record2.id, record1.id)
                self.assertEqual(count_rows(connection, "source_candidates"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_dedupe_key_uniqueness_prevents_duplicates(self) -> None:
        root_dir = make_root("sc-dedupe-uniq")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                create_source_candidate(
                    connection,
                    discovered_url="https://unique.example.com/jobs",
                )
                with self.assertRaises(sqlite3.IntegrityError):
                    create_source_candidate(
                        connection,
                        discovered_url="https://unique.example.com/jobs",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_create_round_trips_session_and_review_metadata(self) -> None:
        root_dir = make_root("sc-create-review-metadata")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://reviewed.example.com/jobs",
                    discovery_session_id="session-123",
                    review_status="accepted",
                    review_notes="human accepted",
                    reviewed_at="2026-04-11T08:30:00Z",
                    is_promotable=True,
                )
                connection.commit()

                self.assertEqual(record.discovery_session_id, "session-123")
                self.assertEqual(record.review_status, "accepted")
                self.assertEqual(record.review_notes, "human accepted")
                self.assertEqual(record.reviewed_at, "2026-04-11T08:30:00Z")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_invalid_review_status_rejected(self) -> None:
        root_dir = make_root("sc-invalid-review-status")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                with self.assertRaises(ValueError):
                    create_source_candidate(
                        connection,
                        discovered_url="https://bad-review.example.com/jobs",
                        review_status="bad-status",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_upsert_preserves_human_accepted_decision(self) -> None:
        root_dir = make_root("sc-upsert-preserve-accepted")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record1, created1 = upsert_source_candidate(
                    connection,
                    discovered_url="https://manual-accepted.example.com/jobs",
                    source_name="Manual Accepted",
                    confidence_score=0.2,
                    is_promotable=False,
                )
                self.assertTrue(created1)
                reviewed = update_source_candidate_review(
                    connection,
                    candidate_id=record1.id,
                    review_status="accepted",
                    review_notes="human override",
                    reviewed_at="2026-04-11T09:00:00Z",
                )
                self.assertIsNotNone(reviewed)

                record2, created2 = upsert_source_candidate(
                    connection,
                    discovered_url="https://manual-accepted.example.com/jobs",
                    source_name="Manual Accepted v2",
                    confidence_score=0.1,
                    is_promotable=False,
                    rejection_reason="automation low signal",
                    discovery_session_id="session-rediscovery",
                )
                connection.commit()

                self.assertFalse(created2)
                self.assertEqual(record2.review_status, "accepted")
                self.assertTrue(record2.is_promotable)
                self.assertEqual(record2.review_notes, "human override")
                self.assertEqual(record2.discovery_session_id, "session-rediscovery")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_create_marks_duplicate_of_existing_source(self) -> None:
        root_dir = make_root("sc-create-duplicate-source")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                from app.db.persistence.sources_registry import create_source

                source = create_source(
                    connection,
                    source_name="Acme Careers",
                    source_type="careers_site",
                    root_url="https://acme.example.com/careers",
                )
                record = create_source_candidate(
                    connection,
                    discovered_url="https://jobs.acme.example.com/openings",
                    source_name="Acme Jobs",
                    source_type_candidate="company_careers_hub",
                )
                connection.commit()

                self.assertIsNone(record.duplicate_of_candidate_id)
                self.assertEqual(record.duplicate_of_source_id, source.id)
                self.assertEqual(record.duplicate_match_method, "domain_label_source_match")
                self.assertGreaterEqual(record.duplicate_match_score, 0.82)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_create_marks_duplicate_of_existing_candidate(self) -> None:
        root_dir = make_root("sc-create-duplicate-candidate")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                original = create_source_candidate(
                    connection,
                    discovered_url="https://jobs.beta.example.com/openings",
                    source_name="Beta Careers",
                    source_type_candidate="company_careers_hub",
                )
                duplicate = create_source_candidate(
                    connection,
                    discovered_url="https://beta.example.com/careers",
                    source_name="Beta Jobs",
                    source_type_candidate="company_careers_hub",
                )
                connection.commit()

                self.assertEqual(duplicate.duplicate_of_candidate_id, original.id)
                self.assertIsNone(duplicate.duplicate_of_source_id)
                self.assertEqual(
                    duplicate.duplicate_match_method,
                    "domain_label_candidate_match",
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_shared_ats_host_does_not_false_match_other_company(self) -> None:
        root_dir = make_root("sc-no-false-ats-duplicate")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                from app.db.persistence.sources_registry import create_source

                create_source(
                    connection,
                    source_name="Acme Careers",
                    source_type="careers_site",
                    root_url="https://boards.greenhouse.io/acme",
                )
                duplicate_match = detect_source_candidate_duplicate_match(
                    connection,
                    discovered_url="https://boards.greenhouse.io/otherco/jobs",
                    source_name="OtherCo Careers",
                    source_type_candidate="company_careers_hub",
                )
                self.assertIsNone(duplicate_match.duplicate_of_source_id)
                self.assertIsNone(duplicate_match.duplicate_of_candidate_id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


class ListSourceCandidatesTests(unittest.TestCase):
    def _seed(self, connection: sqlite3.Connection) -> None:
        create_source_candidate(
            connection,
            discovered_url="https://a-board.example.com/jobs",
            source_type_candidate="job_board",
            domain="a-board.example.com",
            confidence_score=0.6,
            is_promotable=True,
        )
        create_source_candidate(
            connection,
            discovered_url="https://remote.example.com/dev",
            source_type_candidate="remote_job_board",
            domain="remote.example.com",
            confidence_score=0.8,
            is_promotable=True,
        )
        create_source_candidate(
            connection,
            discovered_url="https://low.example.com/unknown",
            source_type_candidate="unknown",
            domain="low.example.com",
            confidence_score=0.1,
            is_promotable=False,
        )
        connection.commit()

    def test_list_all(self) -> None:
        root_dir = make_root("sc-list-all")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self._seed(connection)
                records = list_source_candidates(connection)
                self.assertEqual(len(records), 3)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_filter_by_source_type(self) -> None:
        root_dir = make_root("sc-list-type")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self._seed(connection)
                records = list_source_candidates(
                    connection, source_type_candidate="job_board"
                )
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0].domain, "a-board.example.com")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_filter_promotable_only(self) -> None:
        root_dir = make_root("sc-list-promotable")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self._seed(connection)
                records = list_source_candidates(
                    connection, promotable_only=True
                )
                self.assertEqual(len(records), 2)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_filter_by_domain(self) -> None:
        root_dir = make_root("sc-list-domain")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self._seed(connection)
                records = list_source_candidates(
                    connection, domain="remote.example.com"
                )
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0].source_type_candidate, "remote_job_board")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_filter_by_min_confidence(self) -> None:
        root_dir = make_root("sc-list-confidence")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self._seed(connection)
                records = list_source_candidates(
                    connection, min_confidence=0.5
                )
                self.assertEqual(len(records), 2)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_limit(self) -> None:
        root_dir = make_root("sc-list-limit")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                self._seed(connection)
                records = list_source_candidates(connection, limit=2)
                self.assertEqual(len(records), 2)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_filter_by_review_status_and_discovery_session_id(self) -> None:
        root_dir = make_root("sc-list-review-session")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                accepted = create_source_candidate(
                    connection,
                    discovered_url="https://accepted.example.com/jobs",
                    discovery_session_id="session-a",
                    review_status="accepted",
                    review_notes="ok",
                    reviewed_at="2026-04-11T10:00:00Z",
                    is_promotable=True,
                )
                create_source_candidate(
                    connection,
                    discovered_url="https://pending.example.com/jobs",
                    discovery_session_id="session-b",
                    review_status="pending",
                    is_promotable=False,
                )
                connection.commit()

                records = list_source_candidates(
                    connection,
                    review_status="accepted",
                    discovery_session_id="session-a",
                )
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0].id, accepted.id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


class MarkCandidatePromotedTests(unittest.TestCase):
    def test_mark_promoted_links_source_id(self) -> None:
        root_dir = make_root("sc-mark-promoted")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                # Create a real source in the registry for the FK
                from app.sources import SourceRegistryRepository, SourceDefinition

                repo = SourceRegistryRepository(connection)
                source = repo.register(SourceDefinition(
                    source_name="Promote Target",
                    source_type="job_board",
                    root_url="https://promote-target.example.com/",
                    access_mode="html",
                    status="pending",
                ))

                record = create_source_candidate(
                    connection,
                    discovered_url="https://promote.example.com/jobs",
                    is_promotable=True,
                )
                self.assertIsNone(record.promoted_source_id)

                updated = mark_candidate_promoted(
                    connection, record.id, source.source_id
                )
                connection.commit()

                self.assertEqual(updated.promoted_source_id, source.source_id)

                fetched = get_source_candidate_by_id(connection, record.id)
                self.assertEqual(fetched.promoted_source_id, source.source_id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


class ReviewCandidateTests(unittest.TestCase):
    def test_update_review_accepts_candidate_and_sets_timestamp(self) -> None:
        root_dir = make_root("sc-review-accept")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://review-accept.example.com/jobs",
                    is_promotable=False,
                )
                updated = update_source_candidate_review(
                    connection,
                    candidate_id=record.id,
                    review_status="accepted",
                    review_notes="looks good",
                )
                connection.commit()

                self.assertIsNotNone(updated)
                assert updated is not None
                self.assertEqual(updated.review_status, "accepted")
                self.assertTrue(updated.is_promotable)
                self.assertEqual(updated.review_notes, "looks good")
                self.assertIsNotNone(updated.reviewed_at)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_update_review_rejects_candidate(self) -> None:
        root_dir = make_root("sc-review-reject")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://review-reject.example.com/jobs",
                    is_promotable=True,
                )
                updated = update_source_candidate_review(
                    connection,
                    candidate_id=record.id,
                    review_status="rejected",
                    review_notes="not in scope",
                    reviewed_at="2026-04-11T11:00:00Z",
                )
                connection.commit()

                self.assertIsNotNone(updated)
                assert updated is not None
                self.assertEqual(updated.review_status, "rejected")
                self.assertFalse(updated.is_promotable)
                self.assertEqual(updated.reviewed_at, "2026-04-11T11:00:00Z")
                self.assertEqual(updated.rejection_reason, "not in scope")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_only_expected_review_statuses_supported(self) -> None:
        self.assertEqual(
            VALID_REVIEW_STATUSES,
            frozenset({"pending", "accepted", "rejected"}),
        )


class RemoteFriendlyHintTests(unittest.TestCase):
    def test_remote_friendly_hint_round_trips_true(self) -> None:
        root_dir = make_root("sc-remote-true")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://remote-true.example.com/jobs",
                    remote_friendly_hint=True,
                )
                connection.commit()
                self.assertTrue(record.remote_friendly_hint)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_remote_friendly_hint_round_trips_false(self) -> None:
        root_dir = make_root("sc-remote-false")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://remote-false.example.com/jobs",
                    remote_friendly_hint=False,
                )
                connection.commit()
                self.assertFalse(record.remote_friendly_hint)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_remote_friendly_hint_none_by_default(self) -> None:
        root_dir = make_root("sc-remote-none")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://remote-none.example.com/jobs",
                )
                connection.commit()
                self.assertIsNone(record.remote_friendly_hint)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
