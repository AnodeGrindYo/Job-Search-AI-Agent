PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    canonical_name TEXT NOT NULL,
    domain TEXT,
    company_type TEXT,
    headquarters_city TEXT,
    has_toulouse_presence INTEGER NOT NULL DEFAULT 0,
    inclusion_reason TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_companies_canonical_name
ON companies(canonical_name);

CREATE TABLE IF NOT EXISTS sources_registry (
    id INTEGER PRIMARY KEY,
    source_name TEXT NOT NULL,
    root_url TEXT,
    source_type TEXT NOT NULL,
    access_mode TEXT,
    parser_name TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    notes TEXT,
    last_checked_at TEXT,
    next_check_at TEXT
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
    posting_url TEXT,
    status TEXT NOT NULL DEFAULT 'discovered',
    published_at TEXT,
    last_seen_at TEXT,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(source_id) REFERENCES sources_registry(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS application_targets (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    job_opening_id INTEGER,
    apply_type TEXT NOT NULL,
    apply_url TEXT,
    contact_email TEXT,
    confidence_score REAL,
    recommended_action TEXT,
    discovered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    validated_at TEXT,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(job_opening_id) REFERENCES job_openings(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS company_intelligence (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL UNIQUE,
    summary_short TEXT,
    summary_long TEXT,
    technical_signals TEXT,
    hiring_signals TEXT,
    why_relevant_for_user TEXT,
    investigation_status TEXT NOT NULL DEFAULT 'pending',
    investigation_confidence REAL,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    job_opening_id INTEGER,
    application_target_id INTEGER,
    application_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    applied_at TEXT,
    next_followup_at TEXT,
    result TEXT,
    notes TEXT,
    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY(job_opening_id) REFERENCES job_openings(id) ON DELETE SET NULL,
    FOREIGN KEY(application_target_id) REFERENCES application_targets(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS execution_logs (
    id INTEGER PRIMARY KEY,
    run_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT,
    sources_checked INTEGER NOT NULL DEFAULT 0,
    companies_added INTEGER NOT NULL DEFAULT 0,
    jobs_added INTEGER NOT NULL DEFAULT 0,
    companies_updated INTEGER NOT NULL DEFAULT 0,
    errors_count INTEGER NOT NULL DEFAULT 0,
    summary TEXT
);
