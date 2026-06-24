
from __future__ import annotations

def _is_additive_compatible(connection: sqlite3.Connection) -> bool:
    """Return True if all managed tables are compatible for additive migration (only missing supported columns)."""
    # Tables that support additive migration (only missing supported columns)
    additive_columns = {
        "job_openings": {
            "description_text",
            "description_source",
            "seniority_hint",
            "relevance_reasons",
            "rejection_reasons",
            "letter_generation_attempted_at",
        },
        "source_candidates": {
            "llm_score", "llm_reasoning", "llm_site_type",
            "llm_geography", "llm_job_domain", "llm_assessed_at",
            "llm_geographic_scope", "llm_geographic_focus", "llm_resource_focus",
            "discovery_session_id", "review_status", "review_notes", "reviewed_at",
            "duplicate_of_candidate_id", "duplicate_of_source_id",
            "duplicate_match_method", "duplicate_match_score",
        },
        "sources_registry": {
            "openings_extracted_count", "openings_relevant_count",
            "yield_score", "last_yield_computed_at",
            "consecutive_empty_crawls",
        },
        "company_intelligence": {
            "llm_summary_activity", "llm_positioning_angle",
            "llm_fit_score", "llm_weak_signals", "llm_analysis_at",
        },
        "user_profile": {
            "first_name", "last_name", "email", "phone", "address",
            "linkedin_url",
            "github_username", "github_token",
            "user_id",  # INIT-0132 ownership column
        },
        "applications": {
            "cover_letter_body",
            "followup_count",
            "last_followup_at",
            "response_detected_at",
            "response_channel",
            "user_id",  # INIT-0132 ownership column
        },
        "cv_profile": {"user_id"},   # INIT-0132 ownership column
        "cv_documents": {"user_id"}, # INIT-0132 ownership column
        "workflow_runs": {
            "user_id", # INIT-0132 ownership column
            "workspace_id",
            "mode",
            "queued_at",
            "claimed_at",
            "cancel_requested_at",
            "limits_json",
            "consent_snapshot_json",
            "artifact_links_json",
            "retry_of_run_id",
            "resume_of_run_id",
        },
        "workflow_run_steps": {
            "user_id",
            "workspace_id",
            "progress_json",
            "artifact_links_json",
        },
        "github_skills": {"user_id"}, # INIT-0152 ownership column
        "github_repos": {"user_id"}, # INIT-0152 ownership column
        "interview_sessions": {"user_id"}, # INIT-0152 ownership column
        "learning_feedback": {"user_id"}, # INIT-0152 ownership column
        "application_clarification_tasks": {"user_id"}, # INIT-0152 ownership column
        "users": {"account_kind"},
        "application_followup_attempts": {
            "id",
            "application_id",
            "followup_number",
            "channel",
            "message_body",
            "status",
            "provider_message_id",
            "attempted_at",
        },
        "llm_usage": {
            "workflow_run_id",
            "workflow_step_id",
            "workflow_step_name",
            "feature_name",
            "prompt_name",
            "prompt_version",
            "provider",
        },
    }
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%';
        """
    ).fetchall()
    existing_tables = {row[0] for row in rows}
    for table_name, required_columns in REQUIRED_TABLE_COLUMNS.items():
        if table_name not in existing_tables:
            continue
        column_rows = connection.execute(f"PRAGMA table_info({table_name});").fetchall()
        existing_columns = {row[1] for row in column_rows}
        missing = [col for col in required_columns if col not in existing_columns]
        if not missing:
            continue
        # Only allow missing columns for tables in the additive set
        if table_name in additive_columns:
            if not set(missing).issubset(additive_columns[table_name]):
                return False
        else:
            # Any missing columns in other tables is not allowed for migration
            return False
    return True

import sqlite3
from pathlib import Path

from app.config import AppConfig


SCHEMA_VERSION = 38

REQUIRED_TABLE_COLUMNS: dict[str, tuple[str, ...]] = {
    "companies": (
        "id",
        "name",
        "canonical_name",
        "domain",
        "siret_or_identifier",
        "company_type",
        "sector",
        "size_band",
        "headquarters_city",
        "has_toulouse_presence",
        "toulouse_relevance_score",
        "careers_url",
        "ats_type",
        "spontaneous_application_possible",
        "spontaneous_application_url",
        "spontaneous_application_email",
        "best_positioning_angle",
        "secondary_positioning_angle",
        "fit_score",
        "priority_score",
        "last_investigated_at",
        "next_refresh_at",
        "notes",
    ),
    "job_openings": (
        "id",
        "company_id",
        "source_id",
        "raw_title",
        "normalized_title",
        "raw_location",
        "normalized_location",
        "remote_type",
        "contract_type",
        "salary_raw",
        "salary_min",
        "salary_max",
        "posting_url",
        "canonical_url",
        "published_at",
        "last_seen_at",
        "description_text",
        "description_source",
        "relevance_score",
        "seniority_hint",
        "relevance_reasons",
        "rejection_reasons",
        "status",
        "letter_generation_attempted_at",
    ),
    "application_targets": (
        "id",
        "company_id",
        "job_opening_id",
        "apply_type",
        "apply_url",
        "contact_email",
        "contact_name",
        "confidence_score",
        "recommended_action",
        "api_contract_json",
        "discovered_at",
        "validated_at",
    ),
    "api_idempotency_records": (
        "id",
        "user_id",
        "method",
        "route_key",
        "idempotency_key",
        "payload_hash",
        "status_code",
        "response_json",
        "created_at",
        "updated_at",
    ),
    "company_intelligence": (
        "id",
        "company_id",
        "summary_short",
        "summary_long",
        "products_or_services",
        "technical_signals",
        "ai_signals",
        "data_signals",
        "software_signals",
        "hiring_signals",
        "local_presence_details",
        "why_relevant_for_user",
        "investigation_status",
        "investigation_confidence",
        "llm_summary_activity",
        "llm_positioning_angle",
        "llm_fit_score",
        "llm_weak_signals",
        "llm_analysis_at",
    ),
    "sources_registry": (
        "id",
        "source_name",
        "root_url",
        "source_type",
        "access_mode",
        "query_template",
        "parser_name",
        "status",
        "success_rate",
        "last_checked_at",
        "next_check_at",
        "notes",
        "openings_extracted_count",
        "openings_relevant_count",
        "yield_score",
        "last_yield_computed_at",
        "consecutive_empty_crawls",
    ),
    "source_crawl_planning_overrides": (
        "source_id",
        "crawl_priority",
        "source_classification",
        "target_page_type",
        "target_scope",
        "parser_strategy",
        "pagination_expectation",
        "notes_json",
        "todos_json",
    ),
    "applications": (
        "id",
        "user_id",
        "company_id",
        "job_opening_id",
        "application_target_id",
        "applied_at",
        "application_type",
        "cv_version",
        "message_version",
        "contact_used",
        "status",
        "next_followup_at",
        "followup_count",
        "last_followup_at",
        "response_detected_at",
        "response_channel",
        "result",
        "evidence_path",
        "notes",
        "cover_letter_body",
    ),
    "application_followup_attempts": (
        "id",
        "application_id",
        "followup_number",
        "channel",
        "message_body",
        "status",
        "provider_message_id",
        "attempted_at",
    ),
    "application_clarification_tasks": (
        "id",
        "user_id",
        "clarification_key",
        "question",
        "target_field",
        "reason",
        "application_ids_json",
        "blocker_count",
        "reusable",
        "sensitive",
        "status",
        "answer_value",
        "answer_source",
        "evidence_json",
        "created_at",
        "updated_at",
        "answered_at",
    ),
    "application_send_attempts": (
        "id",
        "application_id",
        "channel",
        "recipient",
        "sender",
        "subject",
        "status",
        "provider_message_id",
        "error_code",
        "error_message",
        "attempted_at",
    ),
    "execution_logs": (
        "id",
        "run_type",
        "started_at",
        "finished_at",
        "sources_checked",
        "companies_added",
        "jobs_added",
        "companies_updated",
        "errors_count",
        "summary",
    ),
    "source_candidates": (
        "id",
        "discovered_url",
        "dedupe_key",
        "root_url",
        "source_name",
        "source_type_candidate",
        "access_mode_candidate",
        "discovery_method",
        "discovery_query",
        "discovered_from_url",
        "domain",
        "title_hint",
        "description_hint",
        "country_hint",
        "language_hint",
        "remote_friendly_hint",
        "confidence_score",
        "is_promotable",
        "promotion_reason",
        "rejection_reason",
        "promoted_source_id",
        "first_seen_at",
        "last_seen_at",
        "duplicate_of_candidate_id",
        "duplicate_of_source_id",
        "duplicate_match_method",
        "duplicate_match_score",
        "discovery_session_id",
        "review_status",
        "review_notes",
        "reviewed_at",
        "llm_score",
        "llm_reasoning",
        "llm_site_type",
        "llm_geography",
        "llm_job_domain",
        "llm_geographic_scope",
        "llm_geographic_focus",
        "llm_resource_focus",
        "llm_assessed_at",
    ),
    "workflow_runs": (
        "id",
        "user_id",
        "workspace_id",
        "workflow_name",
        "status",
        "mode",
        "started_at",
        "queued_at",
        "claimed_at",
        "finished_at",
        "cancel_requested_at",
        "duration_seconds",
        "triggered_by",
        "dry_run",
        "limits_json",
        "consent_snapshot_json",
        "summary_json",
        "artifact_links_json",
        "error_message",
        "retry_of_run_id",
        "resume_of_run_id",
    ),
    "workflow_run_steps": (
        "id",
        "workflow_run_id",
        "user_id",
        "workspace_id",
        "step_name",
        "status",
        "started_at",
        "finished_at",
        "duration_seconds",
        "progress_json",
        "summary_json",
        "artifact_links_json",
        "error_message",
    ),
    "user_profile": (
        "id",
        "onsite_zones",
        "remote_level",
        "min_salary",
        "max_salary",
        "salary_currency",
        "skills_required",
        "skills_nice_to_have",
        "blacklisted_companies",
        "blacklisted_sectors",
        "blacklisted_keywords",
        "portfolio_url",
        "linkedin_url",
        "first_name",
        "last_name",
        "email",
        "phone",
        "address",
        "github_username",
        "github_token",
        "user_id",  # INIT-0132 ownership
    ),
    "cv_profile": (
        "id",
        "user_id",
        "headline",
        "summary",
        "target_roles",
        "core_skills",
        "experiences",
        "education_entries",
        "languages",
        "certifications",
        "projects",
        "guided_answers",
    ),
    "cv_documents": (
        "id",
        "user_id",
        "opening_id",
        "template",
        "language",
        "profile_snapshot_json",
        "opening_snapshot_json",
        "content_json",
        "ats_score",
        "ats_keywords_json",
        "ats_missing_keywords_json",
        "generation_notes_json",
        "status",
    ),
    "interview_sessions": (
        "id",
        "user_id",
        "application_id",
        "company_id",
        "opening_id",
        "scheduled_at",
        "status",
        "interview_type",
        "interviewer_persona",
        "context_snapshot_json",
        "questions_json",
        "overall_score",
        "summary_feedback_json",
        "notes",
        "started_at",
        "completed_at",
    ),
    "simulation_responses": (
        "id",
        "interview_session_id",
        "question_order",
        "question_text",
        "answer_text",
        "feedback_json",
        "score",
    ),
    "learning_feedback": (
        "id",
        "user_id",
        "application_id",
        "company_id",
        "job_opening_id",
        "cv_document_id",
        "outcome",
        "outcome_at",
        "source",
        "channel",
        "template",
        "cv_version",
        "message_version",
        "contact_used",
        "score",
        "notes",
        "evidence_json",
    ),
    "form_templates": (
        "id",
        "platform",
        "source_url",
        "form_signature",
        "form_name",
        "learned",
        "confidence_score",
        "fields_json",
        "mapping_json",
        "failure_notes",
    ),
    "github_skills": (
        "id",
        "user_id",
        "skill",
        "score",
        "repo_count",
        "evidence_json",
        "category",
        "extracted_at",
        "updated_at",
    ),
    "github_repos": (
        "id",
        "user_id",
        "repo_name",
        "full_name",
        "description",
        "stars",
        "forks",
        "languages_json",
        "topics_json",
        "skills_json",
        "summary",
        "last_pushed_at",
        "is_fork",
        "analyzed_at",
    ),
    "user_skills": (
        "id",
        "skill",
        "category",
        "source",
        "years_experience",
        "context_notes",
        "confidence",
        "evidence_url",
        "created_at",
        "updated_at",
    ),
    "profile_dialogue_log": (
        "id",
        "session_id",
        "asked_at",
        "question",
        "raw_answer",
        "facts_extracted",
    ),
    "diploma_research_log": (
        "id",
        "diploma_name",
        "school",
        "searched_at",
        "urls_crawled",
        "skills_extracted",
        "status",
    ),
    # INIT-0133 — beta onboarding state and consent gates
    "user_onboarding": (
        "id",
        "user_id",
        "step_identity_done",
        "step_profile_done",
        "step_consent_done",
        "identity_json",
        "profile_json",
        "consent_json",
        "wizard_started_at",
        "wizard_completed_at",
        "created_at",
        "updated_at",
    ),
    # INIT-0131 — beta user accounts and API session tokens
    "users": (
        "id",
        "email",
        "display_name",
        "status",
        "is_admin",
        "account_kind",
        "created_at",
        "updated_at",
    ),
    "user_sessions": (
        "id",
        "user_id",
        "token_hash",
        "label",
        "expires_at",
        "revoked",
        "created_at",
    ),
    # INIT-0153-D — central live action audit log
    "user_secrets": (
        "id",
        "user_id",
        "secret_name",
        "encrypted_value",
        "algorithm",
        "masked_value",
        "created_at",
        "updated_at",
    ),
    "live_action_audit_log": (
        "id",
        "user_id",
        "action_type",
        "target_type",
        "target_id",
        "dry_run",
        "allowed",
        "consent_key",
        "consent_value",
        "status",
        "error_code",
        "error_detail",
        "metadata_json",
        "created_at",
    ),
    "llm_usage": (
        "id",
        "user_id",
        "model",
        "operation",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "workflow_run_id",
        "workflow_step_id",
        "workflow_step_name",
        "feature_name",
        "prompt_name",
        "prompt_version",
        "provider",
        "is_synthetic",
        "correlation_id",
        "created_at",
    ),
}


def _migrate_add_columns(connection: sqlite3.Connection) -> None:
    """Apply additive column migrations that CREATE TABLE IF NOT EXISTS cannot handle.

    Safe to call on any database state: columns that already exist are silently
    skipped; missing columns are added.
    """
    _migrate_table_columns(
        connection,
        "llm_usage",
        [
            ("workflow_run_id", "INTEGER"),
            ("workflow_step_id", "INTEGER"),
            ("workflow_step_name", "TEXT"),
            ("feature_name", "TEXT"),
            ("prompt_name", "TEXT"),
            ("prompt_version", "TEXT"),
            ("provider", "TEXT"),
        ],
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_llm_usage_workflow_run ON llm_usage(workflow_run_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_llm_usage_feature ON llm_usage(feature_name);"
    )
    _migrate_table_columns(
        connection,
        "job_openings",
        [
            ("description_text", "TEXT"),
            ("description_source", "TEXT"),
            ("seniority_hint", "TEXT"),
            ("relevance_reasons", "TEXT"),
            ("rejection_reasons", "TEXT"),
            ("letter_generation_attempted_at", "TEXT"),
        ],
    )
    _migrate_table_columns(
        connection,
        "source_candidates",
        [
            ("duplicate_of_candidate_id", "INTEGER"),
            ("duplicate_of_source_id", "INTEGER"),
            ("duplicate_match_method", "TEXT"),
            ("duplicate_match_score", "REAL"),
            ("discovery_session_id", "TEXT"),
            ("review_status", "TEXT NOT NULL DEFAULT 'pending'"),
            ("review_notes", "TEXT"),
            ("reviewed_at", "TEXT"),
            ("llm_score", "REAL"),
            ("llm_reasoning", "TEXT"),
            ("llm_site_type", "TEXT"),
            ("llm_geography", "TEXT"),
            ("llm_job_domain", "TEXT"),
            ("llm_geographic_scope", "TEXT"),
            ("llm_geographic_focus", "TEXT"),
            ("llm_resource_focus", "TEXT"),
            ("llm_assessed_at", "TEXT"),
        ],
    )
    _migrate_source_candidate_classification_vocabulary(connection)
    _migrate_table_columns(
        connection,
        "sources_registry",
        [
            ("openings_extracted_count", "INTEGER DEFAULT 0"),
            ("openings_relevant_count", "INTEGER DEFAULT 0"),
            ("yield_score", "REAL"),
            ("last_yield_computed_at", "TEXT"),
            ("consecutive_empty_crawls", "INTEGER NOT NULL DEFAULT 0"),
        ],
    )
    _migrate_table_columns(
        connection,
        "company_intelligence",
        [
            ("llm_summary_activity", "TEXT"),
            ("llm_positioning_angle", "TEXT"),
            ("llm_fit_score", "REAL"),
            ("llm_weak_signals", "TEXT"),
            ("llm_analysis_at", "TEXT"),
        ],
    )
    _migrate_table_columns(
        connection,
        "application_targets",
        [
            ("api_contract_json", "TEXT"),
        ],
    )
    _migrate_table_columns(
        connection,
        "user_profile",
        [
            ("first_name", "TEXT"),
            ("last_name", "TEXT"),
            ("email", "TEXT"),
            ("phone", "TEXT"),
            ("address", "TEXT"),
            ("linkedin_url", "TEXT"),
        ],
    )
    _migrate_table_columns(
        connection,
        "applications",
        [
            ("cover_letter_body", "TEXT"),
            ("followup_count", "INTEGER NOT NULL DEFAULT 0"),
            ("last_followup_at", "TEXT"),
            ("response_detected_at", "TEXT"),
            ("response_channel", "TEXT"),
        ],
    )
    _migrate_workflow_runtime_columns(connection)
    _migrate_table_columns(
        connection,
        "user_profile",
        [
            ("github_username", "TEXT"),
            ("github_token", "TEXT"),
        ],
    )
    _migrate_table_columns(
        connection,
        "user_skills",
        [
            ("evidence_url", "TEXT"),
        ],
    )
    # INIT-0131 — seed local-dev user if users table is empty
    _seed_local_dev_user(connection)
    # INIT-0132 — add user_id ownership column to user-owned tables
    _migrate_ownership_columns(connection)
    _migrate_table_columns(
        connection,
        "users",
        [("account_kind", "TEXT NOT NULL DEFAULT 'tester'")],
    )
    _ensure_admin_operator_user(connection)
    connection.execute(
        """
        UPDATE workflow_run_steps
        SET user_id = COALESCE((
                SELECT workflow_runs.user_id
                FROM workflow_runs
                WHERE workflow_runs.id = workflow_run_steps.workflow_run_id
            ), user_id),
            workspace_id = COALESCE((
                SELECT workflow_runs.workspace_id
                FROM workflow_runs
                WHERE workflow_runs.id = workflow_run_steps.workflow_run_id
            ), workspace_id)
        WHERE workflow_run_id IN (SELECT id FROM workflow_runs);
        """
    )
    _migrate_user_profile_owner_scope(connection)
    _migrate_cv_profile_owner_scope(connection)
    _migrate_github_extraction_owner_scope(connection)


def _migrate_legacy_profile_github_tokens(
    connection: sqlite3.Connection,
    *,
    sqlite_path: Path,
) -> None:
    """Move legacy plaintext GitHub tokens from user_profile into user_secrets."""
    from app.security.secrets import SECRET_ALGORITHM, encrypt_secret, load_or_create_local_secret_key

    rows = connection.execute(
        """
        SELECT user_id, github_token
        FROM user_profile
        WHERE github_token IS NOT NULL AND trim(github_token) != '';
        """
    ).fetchall()
    if not rows:
        return
    key = load_or_create_local_secret_key(sqlite_path.parent.parent)
    for user_id, github_token in rows:
        token = str(github_token).strip()
        if not token:
            continue
        masked_value = "****" if len(token) <= 8 else f"{token[:4]}...{token[-4:]}"
        connection.execute(
            """
            INSERT INTO user_secrets (
                user_id, secret_name, encrypted_value, algorithm, masked_value,
                created_at, updated_at
            ) VALUES (?, 'github_token', ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, secret_name) DO UPDATE SET
                encrypted_value = excluded.encrypted_value,
                algorithm = excluded.algorithm,
                masked_value = excluded.masked_value,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (user_id, encrypt_secret(token, key), SECRET_ALGORITHM, masked_value),
        )
    connection.execute("UPDATE user_profile SET github_token = NULL WHERE github_token IS NOT NULL;")


def _migrate_workflow_runtime_columns(connection: sqlite3.Connection) -> None:
    """Add workflow runtime columns needed before schema indexes are replayed."""
    _migrate_table_columns(
        connection,
        "workflow_runs",
        [
            ("user_id", "INTEGER DEFAULT 1"),
            ("workspace_id", "TEXT NOT NULL DEFAULT 'default'"),
            ("mode", "TEXT NOT NULL DEFAULT 'once'"),
            ("queued_at", "TEXT"),
            ("claimed_at", "TEXT"),
            ("cancel_requested_at", "TEXT"),
            ("limits_json", "TEXT"),
            ("consent_snapshot_json", "TEXT"),
            ("artifact_links_json", "TEXT"),
            ("retry_of_run_id", "INTEGER REFERENCES workflow_runs(id) ON DELETE SET NULL"),
            ("resume_of_run_id", "INTEGER REFERENCES workflow_runs(id) ON DELETE SET NULL"),
        ],
    )
    _migrate_table_columns(
        connection,
        "workflow_run_steps",
        [
            ("user_id", "INTEGER NOT NULL DEFAULT 1"),
            ("workspace_id", "TEXT NOT NULL DEFAULT 'default'"),
            ("progress_json", "TEXT"),
            ("artifact_links_json", "TEXT"),
        ],
    )


_GEOGRAPHY_TO_SCOPE_FOCUS: dict[str, tuple[str, str | None]] = {
    "toulouse": ("city", "Toulouse"),
    "france": ("country", "France"),
    "europe": ("region", "Europe"),
    "global": ("global", None),
    "remote": ("remote", None),
    "other": ("unknown", None),
}

_JOB_DOMAIN_TO_RESOURCE_FOCUS: dict[str, str] = {
    "tech": "profession_specific",
    "ai_ml": "sector_specific",
    "general": "general_job_board",
    "niche_other": "niche_other",
}


def _migrate_source_candidate_classification_vocabulary(connection: sqlite3.Connection) -> None:
    """Backfill neutral classification columns from deprecated vocabulary (INIT-0154-E).

    The legacy `llm_geography`/`llm_job_domain` columns encoded a privileged
    "tech"/"toulouse" worldview. Existing rows are mapped onto the neutral
    `llm_geographic_scope`/`llm_geographic_focus`/`llm_resource_focus` columns
    so old data remains readable without depending on the deprecated fields.
    Idempotent: only rows where the new columns are still NULL are touched.
    """
    rows = connection.execute(
        """
        SELECT id, llm_geography, llm_job_domain
        FROM source_candidates
        WHERE llm_geographic_scope IS NULL
           OR llm_resource_focus IS NULL
        """
    ).fetchall()

    for row_id, llm_geography, llm_job_domain in rows:
        scope, focus = (None, None)
        if llm_geography:
            scope, focus = _GEOGRAPHY_TO_SCOPE_FOCUS.get(
                str(llm_geography).lower().strip(), ("unknown", None)
            )

        resource_focus = None
        if llm_job_domain:
            resource_focus = _JOB_DOMAIN_TO_RESOURCE_FOCUS.get(
                str(llm_job_domain).lower().strip(), "unknown"
            )

        connection.execute(
            """
            UPDATE source_candidates
            SET
                llm_geographic_scope = COALESCE(llm_geographic_scope, ?),
                llm_geographic_focus = COALESCE(llm_geographic_focus, ?),
                llm_resource_focus = COALESCE(llm_resource_focus, ?)
            WHERE id = ?
            """,
            (scope, focus, resource_focus, row_id),
        )


def _migrate_ownership_columns(connection: sqlite3.Connection) -> None:
    """Add user_id ownership column to user-owned tables (INIT-0132).

    Uses DEFAULT 1 so existing singleton rows are claimed by the local-dev user.
    The column is nullable to avoid breaking existing DBs that predate INIT-0131.
    New code must always supply user_id explicitly.
    """
    owned_tables = [
        "user_profile",
        "cv_profile",
        "cv_documents",
        "interview_sessions",
        "applications",
        "learning_feedback",
        "workflow_runs",
        "application_clarification_tasks",
    ]
    for table in owned_tables:
        # Note: SQLite 3.37+ does not allow ALTER TABLE ADD COLUMN with
        # both REFERENCES and a non-NULL DEFAULT. We add the column as
        # plain INTEGER DEFAULT 1 — the FK relationship is enforced at
        # the application layer (ownership.py assert_owner).
        _migrate_table_columns(
            connection,
            table,
            [("user_id", "INTEGER DEFAULT 1")],
        )
    # Back-fill any NULL rows (pre-migration DBs where DEFAULT didn't apply)
    for table in owned_tables:
        connection.execute(
            f"UPDATE {table} SET user_id = 1 WHERE user_id IS NULL;"
        )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_cv_documents_user_id ON cv_documents(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_applications_user_id ON applications(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_workflow_runs_user_id ON workflow_runs(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_workflow_runs_user_status "
        "ON workflow_runs(user_id, status);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_workflow_runs_workspace "
        "ON workflow_runs(user_id, workspace_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_workflow_run_steps_user_id "
        "ON workflow_run_steps(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_learning_feedback_user_id ON learning_feedback(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_interview_sessions_user_id ON interview_sessions(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_application_clarification_tasks_user_id "
        "ON application_clarification_tasks(user_id);"
    )
    _migrate_clarification_tasks_owner_scope(connection)


def _migrate_clarification_tasks_owner_scope(connection: sqlite3.Connection) -> None:
    create_sql = _table_create_sql(connection, "application_clarification_tasks")
    if not create_sql:
        return

    global_unique_key = "clarification_key TEXT NOT NULL UNIQUE" in create_sql
    if not global_unique_key:
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_application_clarification_tasks_user_key "
            "ON application_clarification_tasks(user_id, clarification_key);"
        )
        return

    connection.execute(
        "ALTER TABLE application_clarification_tasks RENAME TO application_clarification_tasks_legacy;"
    )
    connection.execute(
        """
        CREATE TABLE application_clarification_tasks (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
            clarification_key TEXT NOT NULL,
            question TEXT NOT NULL,
            target_field TEXT NOT NULL,
            reason TEXT NOT NULL,
            application_ids_json TEXT NOT NULL,
            blocker_count INTEGER NOT NULL DEFAULT 0,
            reusable INTEGER NOT NULL DEFAULT 1 CHECK(reusable IN (0, 1)),
            sensitive INTEGER NOT NULL DEFAULT 0 CHECK(sensitive IN (0, 1)),
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'answered', 'dismissed')),
            answer_value TEXT,
            answer_source TEXT,
            evidence_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            answered_at TEXT
        );
        """
    )
    legacy_columns = {
        column[1]
        for column in connection.execute(
            "PRAGMA table_info(application_clarification_tasks_legacy);"
        ).fetchall()
    }
    user_id_expr = "COALESCE(user_id, 1)" if "user_id" in legacy_columns else "1"
    connection.execute(
        f"""
        INSERT INTO application_clarification_tasks (
            id, user_id, clarification_key, question, target_field, reason,
            application_ids_json, blocker_count, reusable, sensitive, status,
            answer_value, answer_source, evidence_json, created_at, updated_at,
            answered_at
        )
        SELECT
            id, {user_id_expr}, clarification_key, question, target_field, reason,
            application_ids_json, blocker_count, reusable, sensitive, status,
            answer_value, answer_source, evidence_json, created_at, updated_at,
            answered_at
        FROM application_clarification_tasks_legacy;
        """
    )
    connection.execute("DROP TABLE application_clarification_tasks_legacy;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS "
        "idx_application_clarification_tasks_user_key "
        "ON application_clarification_tasks(user_id, clarification_key);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_application_clarification_tasks_user_id "
        "ON application_clarification_tasks(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_application_clarification_tasks_status "
        "ON application_clarification_tasks(status);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_application_clarification_tasks_reason "
        "ON application_clarification_tasks(reason);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_interview_sessions_user_id ON interview_sessions(user_id);"
    )


def _migrate_user_profile_owner_scope(connection: sqlite3.Connection) -> None:
    """Rebuild legacy singleton user_profile tables into one row per user."""
    row = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'table' AND name = 'user_profile';
        """
    ).fetchone()
    if row is None:
        return

    create_sql = str(row[0] or "")
    if "CHECK(id = 1)" not in create_sql and "CHECK(id=1)" not in create_sql:
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_user_profile_user_id ON user_profile(user_id);"
        )
        return

    connection.execute("ALTER TABLE user_profile RENAME TO user_profile_legacy;")
    connection.execute(
        """
        CREATE TABLE user_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            onsite_zones TEXT,
            remote_level TEXT,
            min_salary REAL,
            max_salary REAL,
            salary_currency TEXT NOT NULL DEFAULT 'EUR',
            skills_required TEXT,
            skills_nice_to_have TEXT,
            blacklisted_companies TEXT,
            blacklisted_sectors TEXT,
            blacklisted_keywords TEXT,
            portfolio_url TEXT,
            linkedin_url TEXT,
            first_name TEXT,
            last_name TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            github_username TEXT,
            github_token TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    legacy_columns = {
        column[1]
        for column in connection.execute("PRAGMA table_info(user_profile_legacy);").fetchall()
    }
    user_id_expr = "COALESCE(user_id, 1)" if "user_id" in legacy_columns else "1"
    connection.execute(
        f"""
        INSERT INTO user_profile (
            id, user_id, onsite_zones, remote_level, min_salary, max_salary,
            salary_currency, skills_required, skills_nice_to_have,
            blacklisted_companies, blacklisted_sectors, blacklisted_keywords,
            portfolio_url, linkedin_url, first_name, last_name, email, phone, address,
            github_username, github_token, created_at, updated_at
        )
        SELECT
            id, {user_id_expr}, onsite_zones, remote_level, min_salary, max_salary,
            COALESCE(salary_currency, 'EUR'), skills_required, skills_nice_to_have,
            blacklisted_companies, blacklisted_sectors, blacklisted_keywords,
            portfolio_url, linkedin_url, first_name, last_name, email, phone, address,
            github_username, github_token, created_at, updated_at
        FROM user_profile_legacy;
        """
    )
    connection.execute("DROP TABLE user_profile_legacy;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_user_profile_user_id ON user_profile(user_id);"
    )


def _migrate_cv_profile_owner_scope(connection: sqlite3.Connection) -> None:
    """Rebuild legacy singleton cv_profile tables into one row per user."""
    row = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'table' AND name = 'cv_profile';
        """
    ).fetchone()
    if row is None:
        return

    create_sql = str(row[0] or "")
    if "CHECK(id = 1)" not in create_sql and "CHECK(id=1)" not in create_sql:
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_cv_profile_user_id ON cv_profile(user_id);"
        )
        return

    connection.execute("ALTER TABLE cv_profile RENAME TO cv_profile_legacy;")
    connection.execute(
        """
        CREATE TABLE cv_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL DEFAULT 1 UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            headline TEXT,
            summary TEXT,
            target_roles TEXT,
            core_skills TEXT,
            experiences TEXT,
            education_entries TEXT,
            languages TEXT,
            certifications TEXT,
            projects TEXT,
            guided_answers TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    legacy_columns = {
        column[1]
        for column in connection.execute("PRAGMA table_info(cv_profile_legacy);").fetchall()
    }
    user_id_expr = "COALESCE(user_id, 1)" if "user_id" in legacy_columns else "1"
    connection.execute(
        f"""
        INSERT INTO cv_profile (
            id, user_id, headline, summary, target_roles, core_skills,
            experiences, education_entries, languages, certifications, projects,
            guided_answers, created_at, updated_at
        )
        SELECT
            id, {user_id_expr}, headline, summary, target_roles, core_skills,
            experiences, education_entries, languages, certifications, projects,
            guided_answers, created_at, updated_at
        FROM cv_profile_legacy;
        """
    )
    connection.execute("DROP TABLE cv_profile_legacy;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_cv_profile_user_id ON cv_profile(user_id);"
    )


def _migrate_github_extraction_owner_scope(connection: sqlite3.Connection) -> None:
    """Scope legacy GitHub extraction tables by user without losing local rows."""
    _migrate_github_skills_owner_scope(connection)
    _migrate_github_repos_owner_scope(connection)


def _table_create_sql(connection: sqlite3.Connection, table_name: str) -> str:
    row = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'table' AND name = ?;
        """,
        (table_name,),
    ).fetchone()
    return str(row[0] or "") if row is not None else ""


def _migrate_github_skills_owner_scope(connection: sqlite3.Connection) -> None:
    create_sql = _table_create_sql(connection, "github_skills")
    if not create_sql:
        return

    legacy_unique = "skill TEXT NOT NULL UNIQUE" in create_sql
    if not legacy_unique:
        _migrate_table_columns(
            connection,
            "github_skills",
            [("user_id", "INTEGER DEFAULT 1")],
        )
        connection.execute("UPDATE github_skills SET user_id = 1 WHERE user_id IS NULL;")
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_github_skills_user_skill "
            "ON github_skills(user_id, skill);"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_github_skills_user_id ON github_skills(user_id);"
        )
        return

    connection.execute("ALTER TABLE github_skills RENAME TO github_skills_legacy;")
    connection.execute(
        """
        CREATE TABLE github_skills (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
            skill TEXT NOT NULL,
            score REAL NOT NULL,
            repo_count INTEGER NOT NULL DEFAULT 0,
            evidence_json TEXT,
            category TEXT,
            extracted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    legacy_columns = {
        column[1]
        for column in connection.execute("PRAGMA table_info(github_skills_legacy);").fetchall()
    }
    user_id_expr = "COALESCE(user_id, 1)" if "user_id" in legacy_columns else "1"
    connection.execute(
        f"""
        INSERT INTO github_skills (
            id, user_id, skill, score, repo_count, evidence_json, category,
            extracted_at, updated_at
        )
        SELECT
            id, {user_id_expr}, skill, score, repo_count, evidence_json, category,
            extracted_at, updated_at
        FROM github_skills_legacy;
        """
    )
    connection.execute("DROP TABLE github_skills_legacy;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_github_skills_user_skill "
        "ON github_skills(user_id, skill);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_skills_user_id ON github_skills(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_skills_skill ON github_skills(skill);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_skills_score ON github_skills(score);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_skills_category ON github_skills(category);"
    )


def _migrate_github_repos_owner_scope(connection: sqlite3.Connection) -> None:
    create_sql = _table_create_sql(connection, "github_repos")
    if not create_sql:
        return

    legacy_unique = "repo_name TEXT NOT NULL UNIQUE" in create_sql
    if not legacy_unique:
        _migrate_table_columns(
            connection,
            "github_repos",
            [("user_id", "INTEGER DEFAULT 1")],
        )
        connection.execute("UPDATE github_repos SET user_id = 1 WHERE user_id IS NULL;")
        connection.execute(
            "UPDATE github_repos SET full_name = repo_name "
            "WHERE full_name IS NULL OR TRIM(full_name) = '';"
        )
        connection.execute("DROP INDEX IF EXISTS idx_github_repos_user_repo_name;")
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_github_repos_user_full_name "
            "ON github_repos(user_id, full_name);"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_github_repos_user_id ON github_repos(user_id);"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_github_repos_repo_name ON github_repos(repo_name);"
        )
        return

    connection.execute("ALTER TABLE github_repos RENAME TO github_repos_legacy;")
    connection.execute(
        """
        CREATE TABLE github_repos (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
            repo_name TEXT NOT NULL,
            full_name TEXT,
            description TEXT,
            stars INTEGER DEFAULT 0,
            forks INTEGER DEFAULT 0,
            languages_json TEXT,
            topics_json TEXT,
            skills_json TEXT,
            summary TEXT,
            last_pushed_at TEXT,
            is_fork INTEGER NOT NULL DEFAULT 0 CHECK (is_fork IN (0, 1)),
            analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    legacy_columns = {
        column[1]
        for column in connection.execute("PRAGMA table_info(github_repos_legacy);").fetchall()
    }
    user_id_expr = "COALESCE(user_id, 1)" if "user_id" in legacy_columns else "1"
    connection.execute(
        f"""
        INSERT INTO github_repos (
            id, user_id, repo_name, full_name, description, stars, forks,
            languages_json, topics_json, skills_json, summary, last_pushed_at,
            is_fork, analyzed_at
        )
        SELECT
            id, {user_id_expr}, repo_name, full_name, description, stars, forks,
            languages_json, topics_json, skills_json, summary, last_pushed_at,
            is_fork, analyzed_at
        FROM github_repos_legacy;
        """
    )
    connection.execute("DROP TABLE github_repos_legacy;")
    connection.execute(
        "UPDATE github_repos SET full_name = repo_name "
        "WHERE full_name IS NULL OR TRIM(full_name) = '';"
    )
    connection.execute("DROP INDEX IF EXISTS idx_github_repos_user_repo_name;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_github_repos_user_full_name "
        "ON github_repos(user_id, full_name);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_repos_user_id ON github_repos(user_id);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_repos_repo_name ON github_repos(repo_name);"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_github_repos_analyzed_at ON github_repos(analyzed_at);"
    )


def _seed_local_dev_user(connection: sqlite3.Connection) -> None:
    """Ensure user id=1 exists for local single-user dev mode (INIT-0131).

    This is the ONLY hardcoded user. It is created only if the users table
    is empty. In multi-user beta mode this row still exists but is not used
    for authentication — real sessions are required instead.
    """
    count = connection.execute("SELECT COUNT(*) FROM users;").fetchone()[0]
    if count == 0:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        connection.execute(
            """
            INSERT INTO users (
                id, email, display_name, status, is_admin, account_kind,
                created_at, updated_at
            )
            VALUES (1, 'local@dev', 'Local Dev User', 'active', 1, 'operator', ?, ?);
            """,
            (now, now),
        )


def _ensure_admin_operator_user(connection: sqlite3.Connection) -> None:
    """Ensure the dedicated admin-console operator account exists.

    This account is distinct from the legacy local-dev compatibility user. It
    backs the separate admin console password login and is safe to add to
    existing beta databases where user id=1 is already a normal tester.
    """
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()
    row = connection.execute(
        "SELECT id, status, is_admin FROM users WHERE email = ?;",
        ("admin@fastjob.local",),
    ).fetchone()
    if row is None:
        connection.execute(
            """
            INSERT INTO users (
                id, email, display_name, status, is_admin, account_kind,
                created_at, updated_at
            )
            VALUES (
                -1, 'admin@fastjob.local', 'FastJob Admin', 'active', 1,
                'operator', ?, ?
            );
            """,
            (now, now),
        )
        return

    if row[1] != "active" or int(row[2] or 0) != 1:
        connection.execute(
            """
            UPDATE users
            SET status = 'active',
                is_admin = 1,
                account_kind = 'operator',
                updated_at = ?
            WHERE email = 'admin@fastjob.local';
            """,
            (now,),
        )


def _migrate_table_columns(
    connection: sqlite3.Connection,
    table_name: str,
    columns: list[tuple[str, str]],
) -> None:
    """Add missing columns to a table. Silently skip columns that already exist."""
    column_rows = connection.execute(
        f"PRAGMA table_info({table_name});"
    ).fetchall()
    if not column_rows:
        return
    existing_columns = {row[1] for row in column_rows}

    for col_name, col_type in columns:
        if col_name not in existing_columns:
            connection.execute(
                f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type};"
            )


def load_schema_sql(schema_path: Path | None = None) -> str:
    target_path = schema_path or Path(__file__).with_name("schema.sql")
    return target_path.read_text(encoding="utf-8")


def connect_database(sqlite_path: Path) -> sqlite3.Connection:
    # check_same_thread=False is required for FastAPI/uvicorn which uses
    # a thread pool — each request gets a fresh connection via get_db()
    # dependency so there is no cross-request sharing.
    connection = sqlite3.connect(sqlite_path.resolve(), check_same_thread=False)
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def read_schema_version(connection: sqlite3.Connection) -> int:
    row = connection.execute("PRAGMA user_version;").fetchone()
    return int(row[0]) if row is not None else 0


def validate_database_schema(
    connection: sqlite3.Connection,
    *,
    require_all_tables: bool,
) -> None:
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%';
        """
    ).fetchall()
    existing_tables = {row[0] for row in rows}

    missing_tables = (
        sorted(set(REQUIRED_TABLE_COLUMNS) - existing_tables)
        if require_all_tables
        else []
    )

    missing_columns: dict[str, list[str]] = {}
    for table_name, required_columns in REQUIRED_TABLE_COLUMNS.items():
        if table_name not in existing_tables:
            continue

        column_rows = connection.execute(
            f"PRAGMA table_info({table_name});"
        ).fetchall()
        existing_columns = {row[1] for row in column_rows}
        missing = [
            column_name
            for column_name in required_columns
            if column_name not in existing_columns
        ]
        if missing:
            missing_columns[table_name] = missing

    if not missing_tables and not missing_columns:
        return

    problems: list[str] = []
    if missing_tables:
        problems.append(f"missing tables: {', '.join(missing_tables)}")
    if missing_columns:
        column_details = "; ".join(
            f"{table_name} -> {', '.join(columns)}"
            for table_name, columns in sorted(missing_columns.items())
        )
        problems.append(f"missing columns: {column_details}")

    raise RuntimeError(
        "database schema does not match the expected project foundation; "
        + "; ".join(problems)
    )


def bootstrap_database(sqlite_path: Path) -> Path:
    sqlite_path = sqlite_path.resolve()
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    connection = connect_database(sqlite_path)
    try:
        current_version = read_schema_version(connection)
        if current_version > SCHEMA_VERSION:
            raise RuntimeError(
                "database schema version "
                f"{current_version} is newer than supported version {SCHEMA_VERSION}"
            )

        # Check for existing managed tables
        rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%';
            """
        ).fetchall()
        existing_tables = {row[0] for row in rows}
        has_managed = bool(existing_tables.intersection(REQUIRED_TABLE_COLUMNS))

        if has_managed:
            # If compatible for additive migration, allow it. Otherwise, validate strictly and fail if incompatible.
            if _is_additive_compatible(connection):
                _migrate_workflow_runtime_columns(connection)
                connection.executescript(load_schema_sql())
                _migrate_add_columns(connection)
                _migrate_legacy_profile_github_tokens(connection, sqlite_path=sqlite_path)
                validate_database_schema(connection, require_all_tables=True)
            else:
                # Will raise controlled error for incompatible managed tables
                validate_database_schema(connection, require_all_tables=True)
        else:
            # No managed tables, just create schema
            connection.executescript(load_schema_sql())
            _migrate_add_columns(connection)
            _migrate_legacy_profile_github_tokens(connection, sqlite_path=sqlite_path)
            validate_database_schema(connection, require_all_tables=True)

        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
        connection.commit()
    finally:
        connection.close()

    return sqlite_path


def bootstrap_from_config(config: AppConfig) -> Path:
    return bootstrap_database(config.database.sqlite_path)
