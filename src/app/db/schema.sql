PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    canonical_name TEXT NOT NULL,
    domain TEXT,
    siret_or_identifier TEXT,
    company_type TEXT,
    sector TEXT,
    size_band TEXT,
    headquarters_city TEXT,
    has_toulouse_presence INTEGER NOT NULL DEFAULT 0 CHECK(has_toulouse_presence IN (0, 1)),
    toulouse_relevance_score REAL,
    careers_url TEXT,
    ats_type TEXT,
    spontaneous_application_possible INTEGER NOT NULL DEFAULT 0 CHECK(spontaneous_application_possible IN (0, 1)),
    spontaneous_application_url TEXT,
    spontaneous_application_email TEXT,
    best_positioning_angle TEXT,
    secondary_positioning_angle TEXT,
    fit_score REAL,
    priority_score REAL,
    last_investigated_at TEXT,
    next_refresh_at TEXT,
    notes TEXT,
    inclusion_reason TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_companies_canonical_name
ON companies(canonical_name);

CREATE INDEX IF NOT EXISTS idx_companies_domain
ON companies(domain);

CREATE TABLE IF NOT EXISTS sources_registry (
    id INTEGER PRIMARY KEY,
    source_name TEXT NOT NULL,
    root_url TEXT,
    source_type TEXT NOT NULL,
    access_mode TEXT,
    query_template TEXT,
    parser_name TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    success_rate REAL,
    last_checked_at TEXT,
    next_check_at TEXT,
    notes TEXT,
    openings_extracted_count INTEGER DEFAULT 0,
    openings_relevant_count INTEGER DEFAULT 0,
    yield_score REAL,
    last_yield_computed_at TEXT,
    consecutive_empty_crawls INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_sources_registry_status
ON sources_registry(status);

CREATE TABLE IF NOT EXISTS source_crawl_planning_overrides (
    source_id INTEGER PRIMARY KEY,
    crawl_priority TEXT,
    source_classification TEXT,
    target_page_type TEXT,
    target_scope TEXT,
    parser_strategy TEXT,
    pagination_expectation TEXT,
    notes_json TEXT,
    todos_json TEXT,
    FOREIGN KEY(source_id) REFERENCES sources_registry(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS job_openings (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    source_id INTEGER,
    raw_title TEXT NOT NULL,
    normalized_title TEXT,
    raw_location TEXT,
    normalized_location TEXT,
    remote_type TEXT,
    contract_type TEXT,
    salary_raw TEXT,
    salary_min REAL,
    salary_max REAL,
    posting_url TEXT,
    canonical_url TEXT,
    published_at TEXT,
    last_seen_at TEXT,
    description_text TEXT,
    description_source TEXT,
    relevance_score REAL,
    seniority_hint TEXT,
    relevance_reasons TEXT,
    rejection_reasons TEXT,
    status TEXT NOT NULL DEFAULT 'discovered',
    letter_generation_attempted_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(source_id) REFERENCES sources_registry(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_job_openings_company_id
ON job_openings(company_id);

CREATE INDEX IF NOT EXISTS idx_job_openings_source_id
ON job_openings(source_id);

CREATE INDEX IF NOT EXISTS idx_job_openings_status
ON job_openings(status);

CREATE TABLE IF NOT EXISTS application_targets (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    job_opening_id INTEGER,
    apply_type TEXT NOT NULL,
    apply_url TEXT,
    contact_email TEXT,
    contact_name TEXT,
    confidence_score REAL,
    recommended_action TEXT,
    api_contract_json TEXT,
    discovered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    validated_at TEXT,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(job_opening_id) REFERENCES job_openings(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_application_targets_company_id
ON application_targets(company_id);

CREATE INDEX IF NOT EXISTS idx_application_targets_job_opening_id
ON application_targets(job_opening_id);

CREATE TABLE IF NOT EXISTS company_intelligence (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL UNIQUE,
    summary_short TEXT,
    summary_long TEXT,
    products_or_services TEXT,
    technical_signals TEXT,
    ai_signals TEXT,
    data_signals TEXT,
    software_signals TEXT,
    hiring_signals TEXT,
    local_presence_details TEXT,
    why_relevant_for_user TEXT,
    investigation_status TEXT NOT NULL DEFAULT 'pending',
    investigation_confidence REAL,
    llm_summary_activity TEXT,
    llm_positioning_angle TEXT,
    llm_fit_score REAL,
    llm_weak_signals TEXT,
    llm_analysis_at TEXT,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL,
    job_opening_id INTEGER,
    application_target_id INTEGER,
    applied_at TEXT,
    application_type TEXT NOT NULL,
    cv_version TEXT,
    message_version TEXT,
    contact_used TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    next_followup_at TEXT,
    followup_count INTEGER NOT NULL DEFAULT 0,
    last_followup_at TEXT,
    response_detected_at TEXT,
    response_channel TEXT,
    result TEXT,
    evidence_path TEXT,
    notes TEXT,
    cover_letter_body TEXT,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(job_opening_id) REFERENCES job_openings(id) ON DELETE SET NULL,
    FOREIGN KEY(application_target_id) REFERENCES application_targets(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_applications_company_id
ON applications(company_id);

CREATE INDEX IF NOT EXISTS idx_applications_job_opening_id
ON applications(job_opening_id);

CREATE INDEX IF NOT EXISTS idx_applications_application_target_id
ON applications(application_target_id);

CREATE TABLE IF NOT EXISTS application_send_attempts (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL,
    channel TEXT NOT NULL,
    recipient TEXT NOT NULL,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('sent', 'failed', 'blocked', 'skipped')),
    provider_message_id TEXT,
    error_code TEXT,
    error_message TEXT,
    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_application_send_attempts_application_id
ON application_send_attempts(application_id);

CREATE INDEX IF NOT EXISTS idx_application_send_attempts_status
ON application_send_attempts(status);

CREATE UNIQUE INDEX IF NOT EXISTS idx_application_send_attempts_sent_once
ON application_send_attempts(application_id, channel)
WHERE status = 'sent';

CREATE TABLE IF NOT EXISTS application_followup_attempts (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL,
    followup_number INTEGER NOT NULL,
    channel TEXT NOT NULL DEFAULT 'email',
    message_body TEXT,
    status TEXT NOT NULL CHECK(status IN ('pending', 'sent', 'failed', 'skipped')),
    provider_message_id TEXT,
    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_application_followup_attempts_application_id
ON application_followup_attempts(application_id);

CREATE TABLE IF NOT EXISTS application_clarification_tasks (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL DEFAULT 1,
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

CREATE INDEX IF NOT EXISTS idx_application_clarification_tasks_status
ON application_clarification_tasks(status);

CREATE INDEX IF NOT EXISTS idx_application_clarification_tasks_reason
ON application_clarification_tasks(reason);

CREATE TABLE IF NOT EXISTS execution_logs (
    id INTEGER PRIMARY KEY,
    run_type TEXT NOT NULL,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT,
    sources_checked INTEGER NOT NULL DEFAULT 0,
    companies_added INTEGER NOT NULL DEFAULT 0,
    jobs_added INTEGER NOT NULL DEFAULT 0,
    companies_updated INTEGER NOT NULL DEFAULT 0,
    errors_count INTEGER NOT NULL DEFAULT 0,
    summary TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
);

CREATE INDEX IF NOT EXISTS idx_execution_logs_run_type_started_at
ON execution_logs(run_type, started_at);

CREATE TABLE IF NOT EXISTS source_candidates (
    id INTEGER PRIMARY KEY,
    discovered_url TEXT NOT NULL,
    dedupe_key TEXT NOT NULL,
    root_url TEXT,
    source_name TEXT,
    source_type_candidate TEXT,
    access_mode_candidate TEXT,
    discovery_method TEXT,
    discovery_query TEXT,
    discovered_from_url TEXT,
    domain TEXT,
    title_hint TEXT,
    description_hint TEXT,
    country_hint TEXT,
    language_hint TEXT,
    remote_friendly_hint INTEGER CHECK(remote_friendly_hint IS NULL OR remote_friendly_hint IN (0, 1)),
    confidence_score REAL,
    is_promotable INTEGER NOT NULL DEFAULT 0 CHECK(is_promotable IN (0, 1)),
    promotion_reason TEXT,
    rejection_reason TEXT,
    promoted_source_id INTEGER,
    first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    duplicate_of_candidate_id INTEGER,
    duplicate_of_source_id INTEGER,
    duplicate_match_method TEXT,
    duplicate_match_score REAL,
    discovery_session_id TEXT,
    review_status TEXT NOT NULL DEFAULT 'pending',
    review_notes TEXT,
    reviewed_at TEXT,
    llm_score REAL,
    llm_reasoning TEXT,
    llm_site_type TEXT,
    llm_geography TEXT, -- deprecated (INIT-0154-E): superseded by llm_geographic_scope/llm_geographic_focus
    llm_job_domain TEXT, -- deprecated (INIT-0154-E): superseded by llm_resource_focus
    llm_geographic_scope TEXT,
    llm_geographic_focus TEXT,
    llm_resource_focus TEXT,
    llm_assessed_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(promoted_source_id) REFERENCES sources_registry(id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_source_candidates_dedupe_key
ON source_candidates(dedupe_key);

CREATE INDEX IF NOT EXISTS idx_source_candidates_domain
ON source_candidates(domain);

CREATE INDEX IF NOT EXISTS idx_source_candidates_source_type_candidate
ON source_candidates(source_type_candidate);

CREATE INDEX IF NOT EXISTS idx_source_candidates_is_promotable
ON source_candidates(is_promotable);

CREATE INDEX IF NOT EXISTS idx_source_candidates_discovery_session_id
ON source_candidates(discovery_session_id);

CREATE INDEX IF NOT EXISTS idx_source_candidates_review_status
ON source_candidates(review_status);

CREATE INDEX IF NOT EXISTS idx_source_candidates_duplicate_of_candidate_id
ON source_candidates(duplicate_of_candidate_id);

CREATE INDEX IF NOT EXISTS idx_source_candidates_duplicate_of_source_id
ON source_candidates(duplicate_of_source_id);

CREATE TABLE IF NOT EXISTS workflow_runs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
    workspace_id TEXT NOT NULL DEFAULT 'default',
    workflow_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'running'
        CHECK(status IN ('queued', 'running', 'ok', 'error', 'stopped', 'partial', 'cancel_requested', 'cancelled')),
    mode TEXT NOT NULL DEFAULT 'once',
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    queued_at TEXT,
    claimed_at TEXT,
    finished_at TEXT,
    cancel_requested_at TEXT,
    duration_seconds REAL,
    triggered_by TEXT NOT NULL DEFAULT 'cli',
    dry_run INTEGER NOT NULL DEFAULT 0 CHECK(dry_run IN (0, 1)),
    limits_json TEXT,
    consent_snapshot_json TEXT,
    summary_json TEXT,
    artifact_links_json TEXT,
    error_message TEXT,
    retry_of_run_id INTEGER REFERENCES workflow_runs(id) ON DELETE SET NULL,
    resume_of_run_id INTEGER REFERENCES workflow_runs(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_workflow_name
ON workflow_runs(workflow_name);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_status
ON workflow_runs(status);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_started_at
ON workflow_runs(started_at);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_user_status
ON workflow_runs(user_id, status);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_workspace
ON workflow_runs(user_id, workspace_id);

CREATE TABLE IF NOT EXISTS workflow_run_steps (
    id INTEGER PRIMARY KEY,
    workflow_run_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL DEFAULT 1,
    workspace_id TEXT NOT NULL DEFAULT 'default',
    step_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'running',
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT,
    duration_seconds REAL,
    progress_json TEXT,
    summary_json TEXT,
    artifact_links_json TEXT,
    error_message TEXT,
    FOREIGN KEY(workflow_run_id) REFERENCES workflow_runs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_workflow_run_steps_workflow_run_id
ON workflow_run_steps(workflow_run_id);

CREATE INDEX IF NOT EXISTS idx_workflow_run_steps_step_name
ON workflow_run_steps(step_name);

CREATE INDEX IF NOT EXISTS idx_workflow_run_steps_user_id
ON workflow_run_steps(user_id);
-- User profile, one row per authenticated user.
CREATE TABLE IF NOT EXISTS user_profile (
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
    last_name  TEXT,
    email      TEXT,
    phone      TEXT,
    address    TEXT,
    github_username TEXT,
    github_token TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_user_profile_user_id
ON user_profile(user_id);

-- CV profile, one row per authenticated user.
CREATE TABLE IF NOT EXISTS cv_profile (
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

CREATE UNIQUE INDEX IF NOT EXISTS idx_cv_profile_user_id
ON cv_profile(user_id);

CREATE TABLE IF NOT EXISTS cv_documents (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
    opening_id INTEGER NOT NULL,
    template TEXT NOT NULL DEFAULT 'modern',
    language TEXT NOT NULL DEFAULT 'fr',
    profile_snapshot_json TEXT,
    opening_snapshot_json TEXT,
    content_json TEXT NOT NULL,
    ats_score REAL NOT NULL,
    ats_keywords_json TEXT,
    ats_missing_keywords_json TEXT,
    generation_notes_json TEXT,
    status TEXT NOT NULL DEFAULT 'generated',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(opening_id) REFERENCES job_openings(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cv_documents_opening_id
ON cv_documents(opening_id);

CREATE INDEX IF NOT EXISTS idx_cv_documents_user_id
ON cv_documents(user_id);

CREATE INDEX IF NOT EXISTS idx_cv_documents_template_language
ON cv_documents(template, language);

CREATE TABLE IF NOT EXISTS interview_sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
    application_id INTEGER,
    company_id INTEGER NOT NULL,
    opening_id INTEGER,
    scheduled_at TEXT,
    status TEXT NOT NULL DEFAULT 'scheduled',
    interview_type TEXT NOT NULL DEFAULT 'screening',
    interviewer_persona TEXT,
    context_snapshot_json TEXT,
    questions_json TEXT,
    overall_score REAL,
    summary_feedback_json TEXT,
    notes TEXT,
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE SET NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(opening_id) REFERENCES job_openings(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_interview_sessions_application_id
ON interview_sessions(application_id);

CREATE INDEX IF NOT EXISTS idx_interview_sessions_company_id
ON interview_sessions(company_id);

CREATE INDEX IF NOT EXISTS idx_interview_sessions_opening_id
ON interview_sessions(opening_id);

CREATE INDEX IF NOT EXISTS idx_interview_sessions_scheduled_at
ON interview_sessions(scheduled_at);

CREATE INDEX IF NOT EXISTS idx_interview_sessions_status
ON interview_sessions(status);

CREATE TABLE IF NOT EXISTS simulation_responses (
    id INTEGER PRIMARY KEY,
    interview_session_id INTEGER NOT NULL,
    question_order INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    answer_text TEXT NOT NULL,
    feedback_json TEXT,
    score REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(interview_session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
    UNIQUE(interview_session_id, question_order)
);

CREATE INDEX IF NOT EXISTS idx_simulation_responses_session_id
ON simulation_responses(interview_session_id);

CREATE TABLE IF NOT EXISTS learning_feedback (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,
    application_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    job_opening_id INTEGER,
    cv_document_id INTEGER,
    outcome TEXT NOT NULL CHECK (outcome IN ('reply', 'silence', 'refusal', 'interview', 'offer', 'withdrawn', 'unknown')),
    outcome_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    source TEXT NOT NULL DEFAULT 'manual' CHECK (source IN ('manual', 'derived', 'imported')),
    channel TEXT,
    template TEXT,
    cv_version TEXT,
    message_version TEXT,
    contact_used TEXT,
    score REAL CHECK (score IS NULL OR (score >= 0 AND score <= 100)),
    notes TEXT,
    evidence_json TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(job_opening_id) REFERENCES job_openings(id) ON DELETE SET NULL,
    FOREIGN KEY(cv_document_id) REFERENCES cv_documents(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_learning_feedback_application_id
ON learning_feedback(application_id);

CREATE INDEX IF NOT EXISTS idx_learning_feedback_company_id
ON learning_feedback(company_id);

CREATE INDEX IF NOT EXISTS idx_learning_feedback_job_opening_id
ON learning_feedback(job_opening_id);

CREATE INDEX IF NOT EXISTS idx_learning_feedback_cv_document_id
ON learning_feedback(cv_document_id);

CREATE INDEX IF NOT EXISTS idx_learning_feedback_outcome
ON learning_feedback(outcome);

CREATE INDEX IF NOT EXISTS idx_learning_feedback_outcome_at
ON learning_feedback(outcome_at);

CREATE TABLE IF NOT EXISTS form_templates (
    id INTEGER PRIMARY KEY,
    platform TEXT NOT NULL,
    source_url TEXT NOT NULL,
    form_signature TEXT NOT NULL UNIQUE,
    form_name TEXT,
    learned INTEGER NOT NULL DEFAULT 0 CHECK (learned IN (0, 1)),
    confidence_score REAL NOT NULL DEFAULT 0 CHECK (confidence_score >= 0 AND confidence_score <= 1),
    fields_json TEXT NOT NULL DEFAULT '[]',
    mapping_json TEXT,
    failure_notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_form_templates_platform
ON form_templates(platform);

CREATE INDEX IF NOT EXISTS idx_form_templates_learned
ON form_templates(learned);

CREATE INDEX IF NOT EXISTS idx_form_templates_source_url
ON form_templates(source_url);

-- GitHub skills extracted from user's GitHub repos
CREATE TABLE IF NOT EXISTS github_skills (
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

CREATE INDEX IF NOT EXISTS idx_github_skills_skill
ON github_skills(skill);

CREATE INDEX IF NOT EXISTS idx_github_skills_score
ON github_skills(score);

CREATE INDEX IF NOT EXISTS idx_github_skills_category
ON github_skills(category);

-- Summary of GitHub repos analyzed during skill extraction
CREATE TABLE IF NOT EXISTS github_repos (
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

CREATE INDEX IF NOT EXISTS idx_github_repos_repo_name
ON github_repos(repo_name);

CREATE INDEX IF NOT EXISTS idx_github_repos_analyzed_at
ON github_repos(analyzed_at);

-- Structured skills extracted from the interactive dialogue, CV import, or GitHub.
-- One row per skill name; upsert on skill.
CREATE TABLE IF NOT EXISTS user_skills (
    id INTEGER PRIMARY KEY,
    skill TEXT NOT NULL UNIQUE,
    category TEXT,
    source TEXT NOT NULL DEFAULT 'manual',
    years_experience REAL,
    context_notes TEXT,
    confidence REAL NOT NULL DEFAULT 1.0,
    evidence_url TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_user_skills_skill
ON user_skills(skill);

CREATE INDEX IF NOT EXISTS idx_user_skills_category
ON user_skills(category);

-- Audit log for every interactive dialogue question/answer pair.
CREATE TABLE IF NOT EXISTS profile_dialogue_log (
    id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL,
    asked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    question TEXT NOT NULL,
    raw_answer TEXT NOT NULL,
    facts_extracted TEXT
);

-- Audit journal for diploma/formation web research sessions (EVO-0075).
-- One row per diploma searched.  urls_crawled and skills_extracted are JSON arrays.
CREATE TABLE IF NOT EXISTS diploma_research_log (
    id INTEGER PRIMARY KEY,
    diploma_name TEXT NOT NULL,
    school TEXT NOT NULL DEFAULT '',
    searched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    urls_crawled TEXT NOT NULL DEFAULT '[]',
    skills_extracted TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending'
);

-- Beta user accounts (INIT-0131).
-- Supports local single-user dev mode (FASTJOBCRAWLER_LOCAL_DEV_MODE=1)
-- and small private beta with individual accounts.
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'suspended', 'pending')),
    is_admin INTEGER NOT NULL DEFAULT 0 CHECK(is_admin IN (0, 1)),
    account_kind TEXT NOT NULL DEFAULT 'tester',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email);

CREATE TABLE IF NOT EXISTS api_idempotency_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    method TEXT NOT NULL,
    route_key TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    status_code INTEGER NOT NULL CHECK(status_code BETWEEN 100 AND 599),
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, method, route_key, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_api_idempotency_records_user_route
ON api_idempotency_records(user_id, method, route_key);

-- API session tokens (INIT-0131).
-- token_hash is SHA-256 hex of the bearer token — never the token itself.
CREATE TABLE IF NOT EXISTS user_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    label TEXT,
    expires_at TEXT,
    revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_token_hash ON user_sessions(token_hash);

-- Per-user local secret store (INIT-0158).
-- encrypted_value is protected by a local symmetric key; raw secrets must never
-- be stored in profile rows or returned by API/CLI responses.
CREATE TABLE IF NOT EXISTS user_secrets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    secret_name TEXT NOT NULL,
    encrypted_value TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    masked_value TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, secret_name)
);

CREATE INDEX IF NOT EXISTS idx_user_secrets_user_name
ON user_secrets(user_id, secret_name);

-- Per-call LLM token usage ledger (business-model cost accounting).
CREATE TABLE IF NOT EXISTS llm_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    model TEXT NOT NULL,
    operation TEXT,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER NOT NULL DEFAULT 0,
    workflow_run_id INTEGER,
    workflow_step_id INTEGER,
    workflow_step_name TEXT,
    feature_name TEXT,
    prompt_name TEXT,
    prompt_version TEXT,
    provider TEXT,
    is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK(is_synthetic IN (0, 1)),
    correlation_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_llm_usage_user
ON llm_usage(user_id);
CREATE INDEX IF NOT EXISTS idx_llm_usage_created
ON llm_usage(created_at);
CREATE INDEX IF NOT EXISTS idx_llm_usage_synthetic
ON llm_usage(is_synthetic);

-- Beta onboarding state and consent gates per user (INIT-0133).
-- One row per user; wizard drives the user through identity -> profile -> consent.
CREATE TABLE IF NOT EXISTS user_onboarding (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    -- Step completion flags (0 = incomplete, 1 = complete)
    step_identity_done   INTEGER NOT NULL DEFAULT 0 CHECK(step_identity_done   IN (0,1)),
    step_profile_done    INTEGER NOT NULL DEFAULT 0 CHECK(step_profile_done    IN (0,1)),
    step_consent_done    INTEGER NOT NULL DEFAULT 0 CHECK(step_consent_done    IN (0,1)),
    -- Serialized data per step (JSON)
    identity_json        TEXT,   -- display_name, preferred_language, etc.
    profile_json         TEXT,   -- TargetProfile-compatible dict
    consent_json         TEXT,   -- consent flags (see below)
    -- Timestamps
    wizard_started_at    TEXT,
    wizard_completed_at  TEXT,   -- set when all three steps done
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
-- Consent flags stored in consent_json:
--   consent_scraping        BOOL  agree to crawling/scraping job boards
--   consent_cv_storage      BOOL  agree to storing CV data
--   consent_automation_send BOOL  agree to automated application sending
--   consent_telemetry       BOOL  agree to anonymous usage telemetry
--   consented_at            TEXT  ISO timestamp

-- Central live action audit log (INIT-0153-D).
-- Append-only record of every live action attempt, allowed or blocked.
-- One row per attempt; never updated after insert.
CREATE TABLE IF NOT EXISTS live_action_audit_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    action_type   TEXT NOT NULL,
    target_type   TEXT,
    target_id     TEXT,
    dry_run       INTEGER NOT NULL DEFAULT 0 CHECK(dry_run IN (0, 1)),
    allowed       INTEGER NOT NULL CHECK(allowed IN (0, 1)),
    consent_key   TEXT,
    consent_value INTEGER CHECK(consent_value IS NULL OR consent_value IN (0, 1)),
    status        TEXT NOT NULL,
    error_code    TEXT,
    error_detail  TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_live_action_audit_log_user_id
ON live_action_audit_log(user_id);

CREATE INDEX IF NOT EXISTS idx_live_action_audit_log_action_type
ON live_action_audit_log(action_type);

CREATE INDEX IF NOT EXISTS idx_live_action_audit_log_created_at
ON live_action_audit_log(created_at);

CREATE INDEX IF NOT EXISTS idx_live_action_audit_log_user_action_created
ON live_action_audit_log(user_id, action_type, created_at);
