# FastJobCrawler — API Reference

> **Version**: v1  
> **Base URL**: `http://127.0.0.1:8420/api/v1`  
> **Format**: All responses are JSON unless a CSV or PDF export is requested.  
> **Docs UI**: `http://127.0.0.1:8420/docs` (Swagger) — `http://127.0.0.1:8420/redoc` (ReDoc)

---

## Table of Contents

1. [Global Conventions](#global-conventions)
2. [Consent Gates](#consent-gates)
3. [Health](#health)
4. [Openings](#openings)
5. [Companies](#companies)
6. [Applications](#applications)
7. [Follow-up](#follow-up)
8. [Sources & Candidates](#sources--candidates)
9. [Profile & Qualification](#profile--qualification)
10. [CV](#cv)
11. [Forms](#forms)
12. [Interview](#interview)
13. [Learning & Feedback](#learning--feedback)
14. [GitHub Skills](#github-skills)
15. [Onboarding](#onboarding)
16. [Workflow Engine](#workflow-engine)
17. [Workflow Composite & Artifacts](#workflow-composite--artifacts)
18. [Dashboard & Analytics](#dashboard--analytics)
19. [Settings](#settings)
20. [Admin — Reporting & Exports](#admin--reporting--exports)
21. [Admin — Sources Management](#admin--sources-management)
22. [Game Layer](#game-layer)
23. [Error Code Index](#error-code-index)

---

## Global Conventions

### Pagination

All list endpoints return the same envelope:

```json
{
  "data": [ /* array of records */ ],
  "total": 142,
  "limit": 50,
  "offset": 0
}
```

Standard query parameters: `limit` (1–500, default 50), `offset` (default 0).

### Sort / Order

`sort` accepts field names specific to each endpoint.  
`order` accepts `"asc"` or `"desc"`.

### Timestamps

All timestamps are ISO-8601 UTC strings (e.g. `"2025-04-11T09:00:00+00:00"`).

### Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 202 | Accepted (async job queued) |
| 400 | Bad request / validation error |
| 403 | Consent gate not satisfied |
| 404 | Resource not found |
| 409 | Conflict (already running, already exists, …) |
| 422 | Unprocessable (blocked preflight) |
| 502/503 | Upstream failure (Sheets, SMTP, …) |

### Error Body

```json
{
  "status": "error",   // sometimes omitted
  "code":  "ERROR_CODE_CONSTANT",
  "message": "Human readable message"
}
```

---

## Consent Gates

Several operations require explicit boolean flags in the request body to proceed. Missing consent returns **403** with a specific `code`.

| Flag | Required for | 403 code |
|------|-------------|----------|
| `confirm_sheets_write: true` | Any Google Sheets write | `SHEETS_WRITE_CONSENT_REQUIRED` |
| `confirm_sqlite_source_of_truth: true` | Any Google Sheets write | `SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED` |
| `confirm_personal_data_export: true` | Exports containing personal data | `PERSONAL_DATA_EXPORT_CONSENT_REQUIRED` |
| `confirm_llm_usage: true` | Any LLM-backed operation | `LLM_USAGE_CONSENT_REQUIRED` |
| `confirm_network_access: true` | Any operation that makes real HTTP requests | `NETWORK_ACCESS_CONSENT_REQUIRED` |
| `confirm: true` | Some inline operations (import-cv with LLM, diploma research) | Operation-specific codes |

---

## Health

### `GET /health`

Liveness check.

**Response 200**:
```json
{ "status": "ok" }
```

---

## Openings

Tag: `openings`

### `GET /openings`

List job openings with filtering, sorting and pagination.

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `company_id` | int | — | Filter by company |
| `remote_type` | string | — | e.g. `"full_remote"`, `"hybrid"`, `"onsite"` |
| `contract_type` | string | — | e.g. `"cdi"`, `"freelance"` |
| `min_relevance` | float | — | Minimum `relevance_score` |
| `status` | string | — | e.g. `"qualified"`, `"rejected"`, `"discovered"` |
| `search` | string | — | Free-text search on title / company |
| `sort` | string | `relevance_score` | `relevance_score` \| `published_at` \| `updated_at` \| `created_at` \| `title` \| `company_name` \| `status` |
| `order` | string | `desc` | `asc` \| `desc` |
| `limit` | int | 50 | 1–500 |
| `offset` | int | 0 | — |

**Response 200**:
```json
{
  "data": [
    {
      "id": 1,
      "title": "Senior ML Engineer",
      "company_id": 42,
      "company_name": "Acme Corp",
      "company_canonical_name": "acme-corp",
      "source_name": "weworkremotely",
      "opening_url": "https://...",
      "status": "qualified",
      "relevance_score": 0.87,
      "remote_type": "full_remote",
      "contract_type": "cdi",
      "published_at": "2025-04-01T10:00:00+00:00",
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 142,
  "limit": 50,
  "offset": 0
}
```

**Errors**: `400 INVALID_SORT`, `400 INVALID_ORDER`

---

### `GET /openings/{opening_id}`

Get one opening with full detail.

**Response 200**:
```json
{
  "data": {
    /* all opening fields */
    "applications_count": 1
  }
}
```

**Error**: `404 OPENING_NOT_FOUND`

---

## Companies

Tag: `companies`

### `GET /companies`

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `search` | string | — | Free-text |
| `min_score` | float | — | Minimum score |
| `has_intelligence` | bool | — | Filter by intelligence availability |
| `sort` | string | `score` | `score` \| `priority_score` \| `fit_score` \| `name` \| `canonical_name` \| `created_at` \| `updated_at` |
| `order` | string | `desc` | `asc` \| `desc` |
| `limit` | int | 50 | — |
| `offset` | int | 0 | — |

**Response 200**: Standard list envelope. Each item includes `openings_count`, `applications_count`, `has_intelligence`.

---

### `GET /companies/{company_id}`

Full company detail including counts and `has_intelligence`.

**Error**: `404 COMPANY_NOT_FOUND`

---

### `PUT /companies/{company_id}`

Update company fields.

**Body** (`CompanyUpdatePayload` — all fields optional, up to 24 fields):

| Field | Type | Examples |
|-------|------|---------|
| `name` | string | — |
| `canonical_name` | string | — |
| `city` | string | — |
| `company_type` | string | `"startup"`, `"scaleup"`, `"enterprise"` |
| `sector` | string | — |
| `description` | string | — |
| `website_url` | string | — |
| `careers_url` | string | — |
| `linkedin_url` | string | — |
| `headquarters_city` | string | — |
| `has_toulouse_presence` | bool | — |
| `fit_score` | float | 0–1 |
| `priority_score` | float | 0–1 |
| `notes` | string | — |
| *…and more* | | |

**Errors**: `404 COMPANY_NOT_FOUND`, `400 INVALID_COMPANY_UPDATE`, `409 COMPANY_CANONICAL_NAME_CONFLICT`

---

### `GET /companies/{company_id}/intelligence`

Return LLM-generated intelligence for a company.

**Error**: `404 COMPANY_INTELLIGENCE_NOT_FOUND`

---

### `POST /companies/{company_id}/recrawl`

Re-crawl a company's website.

**Body** (`CompanyRecrawlPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `max_pages_per_company` | int | 10 | 1–100 |
| `include_opening_urls` | bool | true | Include known opening URLs |
| `include_source_urls` | bool | false | Include registered source URLs |
| `skip_llm` | bool | true | Skip LLM extraction |
| `dry_run` | bool | false | Dry run (no write) |

**Response 200**:
```json
{
  "company_id": 42,
  "company": { /* company record */ },
  "harvest": { /* crawl summary */ },
  "intelligence": { /* or null */ },
  "skip_llm": true,
  "dry_run": false
}
```

---

### `GET /companies/{company_id}/openings`

List all openings for a company.

---

### `GET /companies/{company_id}/applications`

List all applications for a company.

---

### `POST /companies/import`

Bulk-import companies from a tabular data structure.

**Body** (`CompanyImportPayload`):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `rows` | list[dict[str,str]] | ✓ | Source rows |
| `name_col` | string | ✓ | Column key for company name |
| `city_col` | string | — | Column key for city |
| `type_col` | string | — | Column key for company type |
| `url_col` | string | — | Column key for website URL |
| `default_city` | string | — | Fallback city if not in row |
| `default_type` | string | — | Fallback type |
| `register_sources` | bool | — | Also register a source for each company |

---

## Applications

Tag: `applications`

### Status Values

`accepted` | `applied` | `draft` | `interview` | `offer` | `queued` | `rejected` | `sent` | `submitted` | `withdrawn`

### `GET /applications`

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `status` | string | — | Filter by status |
| `company_id` | int | — | — |
| `opening_id` | int | — | — |
| `sort` | string | `applied_at` | `applied_at` \| `status` \| `company_name` \| `opening_title` \| `id` |
| `order` | string | `desc` | `asc` \| `desc` |
| `limit` | int | 50 | 1–500 |
| `offset` | int | 0 | — |

**Response 200**: Standard list envelope. Each item includes `company_name`, `company_canonical_name`, `opening_title`, `opening_url`.

---

### `GET /applications/{application_id}`

**Error**: `404 APPLICATION_NOT_FOUND`

---

### `POST /applications`

Create a new application.

**Body** (`ApplicationCreatePayload`):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `opening_id` | int | one of | Linked opening (mutually exclusive with `company_id`) |
| `company_id` | int | one of | Linked company (spontaneous application) |
| `application_target_id` | string | — | External tracking ID |
| `application_date` | string | — | ISO date string |
| `channel` | string | — | e.g. `"email"`, `"linkedin"` |
| `status` | string | `"draft"` | See status values above |
| `notes` | string | — | — |
| `cv_version` | string | — | CV version tag |
| `message_version` | string | — | Cover letter version tag |
| `next_followup_at` | string | — | ISO datetime |
| `result` | string | — | Outcome note |
| `evidence_path` | string | — | Path to evidence artifact |

**Errors**: `400 INVALID_APPLICATION_CREATE`, `404 OPENING_NOT_FOUND`, `404 COMPANY_NOT_FOUND`

---

### `PATCH /applications/{application_id}`

Partial update (status, dates, notes, channel).

**Body** (`ApplicationPatchPayload`):

| Field | Type | Description |
|-------|------|-------------|
| `status` | string | New status |
| `application_date` | string | ISO date |
| `channel` | string | — |
| `notes` | string | — |

**Errors**: `400 INVALID_APPLICATION_UPDATE`, `404 APPLICATION_NOT_FOUND`

---

### `PUT /applications/{application_id}/letter`

Update the cover letter body and message version on an application.

**Body** (`ApplicationLetterPayload`):

| Field | Type | Description |
|-------|------|-------------|
| `message_version` | string | Version tag |
| `cover_letter_body` | string | Markdown body |
| `notes` | string | — |

**Response 200**: Full application detail + `letter_storage` metadata.

**Errors**: `400 INVALID_APPLICATION_LETTER_UPDATE`, `404 APPLICATION_NOT_FOUND`

---

### `POST /applications/{application_id}/send`

Manually trigger email sending for a draft application.

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `dry_run` | bool | false | Preflight only, do not send |

**Response 200** (sent):
```json
{
  "data": {
    "application_id": 1,
    "channel": "email",
    "status": "sent",
    "dry_run": false,
    "recipient": "hiring@company.com",
    "subject": "Application for Senior ML Engineer",
    "issues": []
  }
}
```

**Status values**: `sent`, `dry_run_ready`, `dry_run_blocked`, `skipped` (409), `blocked` (422), `failed` (502)

**Error**: `503 SMTP_NOT_CONFIGURED` (when SMTP env vars not set)

---

## Follow-up

Tag: `followup`

### `POST /applications/{application_id}/followup`

Schedule or generate a follow-up for an application in status `sent` or `awaiting_response`.

**Body** (`FollowupPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `channel` | string | `"email"` | Delivery channel |
| `message_body` | string | — | Pre-written message. If omitted, triggers generation (status: `pending_generation`) |

**Response 200**:
```json
{
  "application_id": 1,
  "followup_number": 2,
  "followup_count": 2,
  "last_followup_at": "2025-04-11T09:00:00+00:00",
  "next_followup_at": null,
  "status": "pending",
  "attempt_id": 42
}
```

**Errors**: `404 APPLICATION_NOT_ELIGIBLE`, `409 MAX_FOLLOWUPS_REACHED`

---

## Sources & Candidates

### Sources

Tag: `sources`

#### `GET /sources`

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `source_type` | string | — | e.g. `"job_board"`, `"company_careers"`, `"ats"`, `"aggregator"` |
| `status` | string | — | e.g. `"active"`, `"pending"`, `"inactive"` |
| `access_mode` | string | — | e.g. `"html"`, `"api"` |
| `sort` | string | `source_name` | `source_name` \| `source_type` \| `status` \| `yield_score` \| `success_rate` \| `openings_extracted_count` \| `openings_relevant_count` |
| `order` | string | `asc` | `asc` \| `desc` |
| `limit` | int | 50 | 1–500 |
| `offset` | int | 0 | — |

**Response 200**: Standard list. Each item includes `openings_count`, `promoted_candidates_count`, `has_planning_override`.

**Errors**: `400 INVALID_SORT`, `400 INVALID_ORDER`

---

#### `GET /sources/{source_id}`

Full source detail including `planning_override`.

**Error**: `404 SOURCE_NOT_FOUND`

---

#### `POST /sources`

Register a new source.

**Body** (`SourceCreatePayload`):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source_name` | string | ✓ | Unique name |
| `source_type` | string | ✓ | `"job_board"`, `"company_careers"`, etc. |
| `status` | string | — | Default: `"pending"` |
| `root_url` | string | — | Entry URL |
| `access_mode` | string | — | `"html"` or `"api"` |
| `query_template` | string | — | URL template with `{query}` |
| `parser_name` | string | — | Parser strategy identifier |
| `notes` | string | — | — |

**Errors**: `400 INVALID_SOURCE_CREATE`, `409 SOURCE_LOOKUP_CONFLICT`

---

#### `PUT /sources/{source_id}`

Full update of a source record.

**Body**: Same fields as `SourceCreatePayload` (all optional).

**Errors**: `404 SOURCE_NOT_FOUND`, `400 INVALID_SOURCE_UPDATE`, `409 SOURCE_LOOKUP_CONFLICT`

---

#### `PATCH /sources/{source_id}/status`

Quick status update.

**Body** (`SourceStatusPayload`):

| Field | Type | Required |
|-------|------|----------|
| `status` | string | ✓ |

**Errors**: `404 SOURCE_NOT_FOUND`, `400 INVALID_SOURCE_STATUS_UPDATE`

---

#### `POST /sources/{source_id}/crawl`

Immediately crawl a specific source.

**Body** (`SourceCrawlPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `dry_run` | bool | false | — |
| `enable_llm_extraction` | bool | false | — |
| `page_limit` | int | — | Max pages to crawl |
| `links_per_page_limit` | int | — | Max links per page |

**Response 200**:
```json
{
  "data": {
    "requested_source_id": 5,
    /* crawl summary fields */
  }
}
```

**Error**: `404 SOURCE_NOT_FOUND`

---

#### `PUT /sources/{source_id}/planning`

Set a planning override for a source (priority, scope, pagination).

**Body** (`SourcePlanningPayload`): Fields from `SourceCrawlPlanningOverride` — all optional.

**Errors**: `404 SOURCE_NOT_FOUND`, `400 INVALID_SOURCE_PLANNING_OVERRIDE`

---

#### `DELETE /sources/{source_id}/planning`

Clear the planning override.

**Errors**: `404 SOURCE_NOT_FOUND`, `400 INVALID_SOURCE_PLANNING_OVERRIDE`

---

### Candidates

Tag: `candidates`

Source candidates are URLs discovered via harvest/active discovery that may be promoted to registered sources.

#### `GET /candidates`

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `source_type` | string | — | — |
| `is_promotable` | bool | — | Filter promotable candidates |
| `rejected` | bool | — | Filter rejected candidates |
| `promoted` | bool | — | Filter already-promoted candidates |
| `domain` | string | — | Domain filter |
| `min_confidence` | float | — | Minimum `confidence_score` |
| `min_llm_score` | float | — | Minimum LLM quality score |
| `review_status` | string | — | `"pending"` \| `"accepted"` \| `"rejected"` |
| `discovery_session_id` | string | — | Filter by session |
| `sort` | string | `domain` | `domain` \| `discovered_url` \| `confidence_score` \| `llm_score` \| `priority_score` \| `created_at` \| `updated_at` \| `review_status` |
| `order` | string | `asc` | `asc` \| `desc` |
| `limit` | int | 50 | 1–500 |
| `offset` | int | 0 | — |

**Errors**: `400 INVALID_SORT`, `400 INVALID_ORDER`, `400 INVALID_REVIEW_STATUS`

---

#### `GET /candidates/{candidate_id}`

**Error**: `404 CANDIDATE_NOT_FOUND`

---

#### `PATCH /candidates/{candidate_id}/review`

Set the review status of a candidate.

**Body** (`CandidateReviewPayload`):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `review_status` | string | ✓ | `"accepted"` \| `"rejected"` |
| `review_notes` | string | — | — |

**Errors**: `404 CANDIDATE_NOT_FOUND`, `400 INVALID_CANDIDATE_REVIEW`

---

#### `POST /candidates/{candidate_id}/promote`

Promote a candidate to a registered source.

**Response 200**:
```json
{
  "data": {
    "result": { /* promotion result */ },
    "candidate": { /* updated candidate record */ }
  }
}
```

**Errors**: `404 CANDIDATE_NOT_FOUND`, `400 CANDIDATE_PROMOTION_REJECTED`

---

#### `POST /candidates/bulk-promote`

Bulk promote all eligible candidates matching filters.

**Body** (`BulkPromotePayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `promotable_only` | bool | true | Only promote candidates flagged as promotable |
| `min_confidence` | float | — | Minimum confidence threshold |
| `min_llm_score` | float | — | Minimum LLM score |
| `source_type_candidate` | string | — | Filter by candidate source type |
| `limit` | int | — | Max promotions |
| `dry_run` | bool | false | — |

**Response 200**:
```json
{
  "data": {
    "promoted_count": 12,
    "skipped_count": 3,
    "failed_count": 0,
    "dry_run": false
  }
}
```

---

## Profile & Qualification

Tag: `profile`

### `GET /profile`

Return the user profile (defaults if not set).

**Response 200**: Full profile dict including `onsite_zones`, `remote_level`, `min_salary`, `max_salary`, `salary_currency`, `skills_required`, `skills_nice_to_have`, `blacklisted_companies`, `blacklisted_sectors`, `blacklisted_keywords`, `portfolio_url`, `github_username`, …

---

### `PUT /profile`

Update the profile.

**Body** (`ProfilePayload` — all optional):

| Field | Type | Description |
|-------|------|-------------|
| `onsite_zones` | list[string] | Geographic zones |
| `remote_level` | string | e.g. `"full_remote"`, `"hybrid"` |
| `min_salary` | int | — |
| `max_salary` | int | — |
| `salary_currency` | string | e.g. `"EUR"` |
| `skills_required` | list[string] | Mandatory skills |
| `skills_nice_to_have` | list[string] | Bonus skills |
| `blacklisted_companies` | list[string] | — |
| `blacklisted_sectors` | list[string] | — |
| `blacklisted_keywords` | list[string] | — |
| `portfolio_url` | string | — |

**Response 200**: Updated profile dict.

---

### `GET /qualification/queue`

List openings with status `discovered` awaiting qualification.

**Query Parameters**: `limit`, `offset`

**Response 200**: Standard list envelope.

---

### `GET /qualification/matched`

List openings with status `qualified`.

**Query Parameters**: `limit`, `offset`

---

### `GET /qualification/rejected`

List openings with status `rejected`.

**Query Parameters**: `limit`, `offset`

---

### `GET /qualification/summary`

Counts by qualification status.

**Response 200**:
```json
{
  "total": 500,
  "discovered": 120,
  "qualified": 230,
  "rejected": 150
}
```

---

### `GET /qualification/stats`

Detailed rates and ratios.

**Response 200**:
```json
{
  "profile_configured": true,
  "counts": {
    "queue": 120,
    "matched": 230,
    "rejected": 150,
    "processed_total": 380,
    "total_seen": 500
  },
  "rates": {
    "qualification_rate": 0.46,
    "rejection_rate": 0.30,
    "processed_rate": 0.76,
    "match_rate_among_processed": 0.605
  }
}
```

---

### `POST /qualification/run`

Run the qualification pass.

**Body** (`QualificationRunPayload`):

| Field | Type | Default |
|-------|------|---------|
| `dry_run` | bool | false |

**Response 200**: Qualification summary dict.

---

### `GET /profile/skill-gaps`

Analyse profile for skill gaps without LLM or network.

**Response 200**:
```json
{
  "skill_gaps": ["mlops", "kubernetes"],
  "count": 2
}
```

---

### `POST /profile/import-cv`

Extract profile fields from CV Markdown text.

**Body** (`CVImportPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `cv_text` | string | required | CV in Markdown format |
| `overwrite` | bool | false | Overwrite existing profile fields |
| `skip_llm` | bool | true | If true, returns dry preview only (no LLM calls) |
| `model` | string | — | LLM model name override |
| `confirm` | bool | false | Required when `skip_llm=false` (LLM consent) |

**Error when `skip_llm=false` and `confirm=false`**: `400 LLM_CONSENT_REQUIRED`

**Response 200** (when `skip_llm=true`):
```json
{
  "dry_run": true,
  "message": "skip_llm=true: LLM extraction skipped, no profile changes made.",
  "fields_updated": [],
  "skills_found": 0,
  "warnings": []
}
```

**Response 200** (when `skip_llm=false` and `confirm=true`):
```json
{
  "fields_updated": ["first_name", "last_name", "skills_required"],
  "skills_found": 12,
  "warnings": []
}
```

---

### `POST /profile/research-diplomas`

Research declared diplomas via web search and LLM skill extraction.

**Body** (`DiplomaResearchPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `dry_run` | bool | true | If true, returns education entries without network/LLM calls |
| `model` | string | — | LLM model name override |
| `confirm` | bool | false | Required when `dry_run=false` |

**Error when `dry_run=false` and `confirm=false`**: `400 RESEARCH_CONSENT_REQUIRED`

**Response 200** (dry run):
```json
{
  "dry_run": true,
  "diplomas_processed": 0,
  "skills_added": 0,
  "sources": [],
  "warnings": ["dry_run=true: no research was performed."]
}
```

---

## CV

Tag: `cv`

### `GET /cv/profile`

Return the CV profile (distinct from the user profile).

**Response 200**: CV profile dict (all fields or defaults if not set).

---

### `PUT /cv/profile`

Update the CV profile.

**Body** (`CVProfilePayload` — all optional):

| Field | Type | Description |
|-------|------|-------------|
| `headline` | string | Professional tagline |
| `summary` | string | Executive summary |
| `target_roles` | list[string] | Desired roles |
| `core_skills` | list[string] | — |
| `experiences` | list[object] | Work experience entries |
| `education_entries` | list[object] | Education history |
| `languages` | list[object] | Language proficiency |
| `certifications` | list[object] | — |
| `projects` | list[object] | Portfolio projects |
| `guided_answers` | dict | Free-form answers used in generation |

---

### `POST /cv/generate`

Generate a tailored CV for a specific job opening.

**Body** (`CVGeneratePayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `opening_id` | int | required | Target opening |
| `template` | string | `"modern"` | Template name |
| `language` | string | `"fr"` | `"fr"` \| `"en"` |

**Response 200**:
```json
{ "data": { /* cv_document record */ } }
```

**Errors**: `404 OPENING_NOT_FOUND`, `409 CV_PROFILE_MISSING`, `400 CV_GENERATION_INVALID_OPTION`

---

### `GET /cv/documents`

List generated CV documents.

**Query Parameters**: `opening_id`, `template`, `language`, `limit` (default 50), `offset`

**Response 200**: Standard list envelope.

---

### `GET /cv/documents/{cv_document_id}/pdf`

Download a CV as PDF.

**Response 200**: Binary PDF (`Content-Type: application/pdf`)

**Error**: `404 CV_DOCUMENT_NOT_FOUND`

---

## Forms

Tag: `forms`

### `GET /forms/known`

List known (learned) form templates.

**Query Parameters**: `platform`, `limit` (default 50), `offset`

**Response 200**: Standard list envelope (only templates where `learned=true`).

---

### `POST /forms/analyze`

Analyze an HTML form and optionally persist the template.

**Body** (`FormAnalyzePayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `html` | string | required | Raw HTML (max 200k chars) |
| `source_url` | string | — | Page URL hint |
| `platform` | string | `"unknown"` | Platform name |
| `form_name` | string | — | — |
| `persist` | bool | true | Persist the learned template |

**Response 200**:
```json
{
  "data": {
    /* analysis fields */
    "template_id": "abc123",
    "template": { /* template schema */ },
    "persisted": true,
    "existing_template": false,
    "source": "supplied_html",
    "network_access": false,
    "browser_execution": false
  }
}
```

**Errors**: `400 FORM_ANALYSIS_INVALID_EVIDENCE`, `400 FORM_TEMPLATE_INVALID`

---

### `POST /forms/fill-plan`

Generate a fill plan for a form template.

**Body** (`FormFillPlanPayload`): Exactly one source required:

| Field | Type | Description |
|-------|------|-------------|
| `template_id` | string | Reference an existing template |
| `form_signature` | string | Look up by signature hash |
| `html` | string | Inline HTML |
| `source_url` | string | — |
| `platform` | string | — |
| `form_name` | string | — |
| `cv_document_id` | int | CV to use for field values |

**Errors**: `400 FORM_FILL_PLAN_SOURCE_INVALID`, `404 FORM_TEMPLATE_NOT_FOUND`

---

## Interview

Tag: `interview`

### `GET /interview/upcoming`

List upcoming interview sessions (sorted by `scheduled_at`).

**Query Parameters**: `limit` (default 50), `offset`

**Response 200**: Standard list. Each item includes `simulation_id`, `question_count`.

---

### `POST /interview/schedule`

Schedule a new interview session.

**Body** (`InterviewSchedulePayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `application_id` | int | — | At most one context field |
| `opening_id` | int | — | — |
| `company_id` | int | — | — |
| `scheduled_at` | string | required | ISO datetime |
| `interview_type` | string | `"screening"` | e.g. `"screening"`, `"technical"`, `"hr"` |
| `notes` | string | — | — |

**Error**: `400 INTERVIEW_CONTEXT_INVALID`

---

### `GET /interview/techniques`

List interview techniques / preparation content.

**Query Parameters**: `category`

**Response 200**:
```json
{ "data": [ /* technique records */ ], "total": 24 }
```

---

### `GET /interview/techniques/{technique_id}`

**Error**: `404 INTERVIEW_TECHNIQUE_NOT_FOUND`

---

### `GET /interview/{interview_session_id}`

Full session detail including `responses` list.

**Error**: `404 INTERVIEW_SESSION_NOT_FOUND`

---

### `GET /interview/{interview_session_id}/company-brief`

Return a company brief for interview preparation.

**Error**: `404 INTERVIEW_SESSION_NOT_FOUND`

---

### `POST /interview/{interview_session_id}/salary-prep`

Generate salary negotiation preparation data.

**Error**: `404 INTERVIEW_SESSION_NOT_FOUND`

---

### `POST /interview/{interview_session_id}/simulate`

Start an interview simulation session.

**Response 200**:
```json
{
  "data": {
    /* session record */
    "first_question": "Tell me about yourself.",
    "current_question": "Tell me about yourself.",
    "tips": ["Be concise", "..."]
  }
}
```

**Error**: `404 INTERVIEW_SESSION_NOT_FOUND`

---

### `POST /interview/{interview_session_id}/simulate/respond`

Submit an answer during simulation.

**Body** (`SimulationResponsePayload`):

| Field | Type | Required |
|-------|------|----------|
| `answer_text` | string | ✓ |

**Response 200**:
```json
{
  "data": {
    "session": { /* session */ },
    "response": { /* recorded response */ },
    /* next_state fields: next_question, completed, score, … */
  }
}
```

**Errors**: `404 INTERVIEW_SESSION_NOT_FOUND`, `409 INTERVIEW_SIMULATION_NOT_STARTED`, `409 INTERVIEW_SIMULATION_COMPLETED`

---

### `GET /interview/{interview_session_id}/simulate/feedback`

Get feedback after simulation is complete.

**Errors**: `404 INTERVIEW_SESSION_NOT_FOUND`, `409 INTERVIEW_SIMULATION_NOT_STARTED`

---

## Learning & Feedback

Tag: `learning`

### `GET /learning/feedback/summary`

Aggregated learning feedback summary (grouped by dimension).

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `application_id` | int | — | — |
| `company_id` | int | — | — |
| `opening_id` | int | — | — |
| `cv_document_id` | int | — | — |
| `source` | string | — | e.g. `"manual"`, `"auto"` |
| `min_feedback` | int | 5 | Min feedback entries for inclusion |
| `min_group_size` | int | 3 | Min group size for dimension |
| `dimension_limit` | int | 5 | Max dimensions returned |

**Error**: `400 INVALID_LEARNING_FEEDBACK_SUMMARY_FILTER`

---

### `GET /learning/feedback`

Raw feedback entries.

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `application_id` | int | — | — |
| `company_id` | int | — | — |
| `opening_id` | int | — | — |
| `cv_document_id` | int | — | — |
| `outcome` | string | — | e.g. `"positive"`, `"negative"` |
| `source` | string | — | — |
| `limit` | int | 50 | — |
| `offset` | int | 0 | — |

**Error**: `400 INVALID_LEARNING_FEEDBACK_FILTER`

---

### `POST /learning/feedback`

Record a feedback entry.

**Body** (`LearningFeedbackCreatePayload`):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `application_id` | int | ✓ | — |
| `outcome` | string | ✓ | `"positive"` \| `"negative"` \| `"neutral"` |
| `outcome_at` | string | — | ISO datetime |
| `source` | string | `"manual"` | — |
| `cv_document_id` | int | — | — |
| `channel` | string | — | — |
| `template` | string | — | — |
| `cv_version` | string | — | — |
| `message_version` | string | — | — |
| `contact_used` | string | — | — |
| `score` | int | — | 0–100 |
| `notes` | string | — | — |
| `evidence` | dict | — | Arbitrary evidence payload |

**Errors**: `404 APPLICATION_NOT_FOUND`, `404 CV_DOCUMENT_NOT_FOUND`, `400 LEARNING_FEEDBACK_ATTRIBUTION_INVALID`, `400 INVALID_LEARNING_FEEDBACK`

*Emits internal event: `LEARNING_FEEDBACK_RECORDED`*

---

## GitHub Skills

Tag: `github` — Prefix: `/github`

All routes under `/api/v1/github`.

### `PUT /github/token`

Store GitHub credentials in the profile.

**Body** (`GithubTokenPayload`):

| Field | Type | Required |
|-------|------|----------|
| `github_username` | string | ✓ |
| `github_token` | string | ✓ |

**Response 200**:
```json
{ "github_username": "octocat", "token_configured": true }
```

**Error**: `400 INVALID_GITHUB_CREDENTIALS`

---

### `POST /github/extract`

Start an asynchronous GitHub portfolio extraction job.

**Body** (`GithubExtractPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `username` | string | — | Falls back to profile value |
| `token` | string | — | Falls back to profile value |
| `max_repos` | int | 50 | 1–500 |

**Response 202**:
```json
{
  "job_id": "deadbeef12345678",
  "status": "queued",
  "username": "octocat",
  "max_repos": 50
}
```

**Errors**: `400 INVALID_MAX_REPOS`, `400 GITHUB_USERNAME_REQUIRED`

---

### `GET /github/status`

Get extraction status (latest in-memory job + DB snapshot).

**Response 200**:
```json
{
  /* DB extraction status fields */
  "latest_job": {
    "job_id": "...",
    "status": "succeeded",
    "username": "octocat",
    "repo_count": 42,
    "skill_count": 18,
    "created_at": "...",
    "started_at": "...",
    "finished_at": "..."
  }
}
```

---

### `GET /github/skills`

List extracted GitHub skills.

**Query Parameters**: `category`, `limit` (default 50, max 500)

**Response 200**:
```json
{
  "data": [
    {
      "id": 1,
      "skill": "Python",
      "score": 0.95,
      "repo_count": 12,
      "evidence": [ /* repo references */ ],
      "category": "language",
      "extracted_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 18,
  "limit": 50
}
```

---

### `GET /github/repos`

List analyzed GitHub repositories.

**Query Parameters**: `limit` (default 50, max 500)

**Response 200**:
```json
{
  "data": [
    {
      "id": 1,
      "repo_name": "awesome-project",
      "full_name": "octocat/awesome-project",
      "description": "...",
      "stars": 42,
      "forks": 5,
      "languages": { "Python": 80, "Shell": 20 },
      "topics": ["ml", "nlp"],
      "skills": ["Python", "TensorFlow"],
      "summary": "...",
      "last_pushed_at": "...",
      "is_fork": false,
      "analyzed_at": "..."
    }
  ],
  "total": 42,
  "limit": 50
}
```

---

## Onboarding

Tag: `onboarding`

5-step guided onboarding that builds the user profile from natural language answers.

### `POST /onboarding/step/{step}`

Submit answers for a specific onboarding step (`step` = 1–5).

**Body** (`OnboardingStepRequest`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `language` | string | `"fr"` | `"fr"` \| `"en"` \| `"es"` |
| `answers` | dict | required | Key-value answers for the step |
| `complete` | bool | false | Mark this step complete |

**Response 200**:
```json
{
  "step": 1,
  "language": "fr",
  "structured": { /* parsed structured data for step */ },
  "completed_steps": [1],
  "current_step": 2,
  "profile_complete": false
}
```

**Errors**: `400` (invalid step 1–5 or unsupported language), `502` (LLM reformulation failed)

---

### `GET /onboarding/progress`

Get current onboarding progress.

**Response 200**:
```json
{
  "completed_steps": [1, 2, 3],
  "current_step": 4,
  "profile_complete": false,
  "language": "fr",
  "profile": {
    /* merged profile fields */
    "cv": { /* CV sub-object */ }
  }
}
```

---

### `PUT /onboarding/complete`

Mark onboarding as complete and consolidate the profile.

**Body** (`OnboardingCompleteRequest`):

| Field | Type | Default |
|-------|------|---------|
| `language` | string | `"fr"` |

**Response 200**:
```json
{
  "profile": { /* combined user + CV profile */ },
  "message": "Onboarding complete."
}
```

---

## Workflow Engine

Tag: `workflow`

### Control Payload (shared)

`WorkflowControlPayload` fields (all optional):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `once` | bool | — | Single-cycle mode |
| `max_cycles` | int | — | Limit cycles in loop mode |
| `sleep_seconds` | int | 300 | Between-cycle sleep |
| `continue_on_error` | bool | — | Don't stop on step failure |
| `dry_run` | bool | — | Skip all writes |
| `spreadsheet_id` | string | — | Google Sheets ID for sync |
| `worksheet_name` | string | — | — |
| `max_sources_expand` | int | — | Budget for source expansion |
| `max_candidate_promotions` | int | — | Budget for promotions |
| `max_sources_crawl` | int | — | Budget for crawl |
| `max_cv_generations` | int | — | Budget for CV gen |
| `max_companies_harvest` | int | — | Budget for company harvest |
| `max_companies_intelligence` | int | — | Budget for intelligence |
| `max_motivation_letters` | int | — | Budget for letter generation |
| `page_limit` | int | — | Max pages per source |
| `links_per_page_limit` | int | — | Max links per page |
| `min_confidence` | float | 0.0 | Min confidence for promotions |

`WorkflowStepPayload` extends `WorkflowControlPayload` + `step_name: str`.

---

### `GET /workflow/status`

**Response 200**:
```json
{
  "data": {
    "running": true,
    "pid": 12345,
    "started_at": "2025-04-11T09:00:00+00:00",
    "stop_requested": false,
    "current_cycle": 3,
    "current_step": "crawl_openings",
    "uptime_seconds": 1200,
    "workflow_run_status": "running"
  }
}
```

---

### `POST /workflow/start`

Start the workflow worker.

**Body**: `WorkflowControlPayload`

**Response 200**: `{ "data": result }`

**Error**: `409 WORKFLOW_ALREADY_RUNNING`

---

### `POST /workflow/stop`

Request graceful stop.

**Response 200**: `{ "data": result }`

**Error**: `409 WORKFLOW_NOT_RUNNING`

---

### `POST /workflow/pause`

Pause the running worker.

**Error**: `409 WORKFLOW_NOT_RUNNING`

---

### `POST /workflow/resume`

Resume (restart) the worker.

**Body**: `WorkflowControlPayload`

**Error**: `409 WORKFLOW_ALREADY_RUNNING`

---

### `POST /workflow/step`

Run a single named workflow step.

**Body** (`WorkflowStepPayload`):

All `WorkflowControlPayload` fields plus:

| Field | Type | Required |
|-------|------|----------|
| `step_name` | string | ✓ |

**Workflow Step Names** (14 total):

| Step | Description |
|------|-------------|
| `seed_discovery` | Load curated source definitions |
| `expand_sources` | Discover new sources from registry |
| `harvest_discovery` | Crawl known sources for candidates |
| `candidate_promotion` | Promote eligible candidates to sources |
| `crawl_openings` | Crawl all active sources for job openings |
| `qualification` | Score openings against profile |
| `cv_generation` | Generate tailored CVs |
| `evidence_harvest` | Collect evidence for applications |
| `company_intelligence` | Gather LLM intelligence on companies |
| `candidate_generation` | Generate application drafts |
| `auto_apply` | Queue and send application emails |
| `followup_dispatch` | Send follow-up messages |
| `response_detection` | Detect email replies |
| `sheets_sync` | Sync to Google Sheets |

**Errors**: `400 WORKFLOW_STEP_INVALID`, `409 WORKFLOW_ALREADY_RUNNING` (or `NOT_RUNNING`), `500 WORKFLOW_STEP_FAILED`

---

### `GET /workflow/runs`

List workflow run records.

**Query Parameters**: `workflow_name`, `status`, `limit`, `offset`

**Response 200**: Standard list envelope.

---

### `GET /workflow/runs/latest`

Most recent run with full step detail.

**Query Parameters**: `workflow_name`

**Response 200**:
```json
{
  "data": {
    "workflow_run_id": 42,
    "workflow_name": "autopilot",
    "status": "ok",
    "started_at": "...",
    "finished_at": "...",
    "duration_seconds": 120.5,
    "triggered_by": "api",
    "dry_run": false,
    "error_message": null,
    "steps": [
      { "step_name": "crawl_openings", "status": "ok", "duration_seconds": 30.2 }
    ]
  }
}
```

**Error**: `404 WORKFLOW_RUN_NOT_FOUND`

---

### `GET /workflow/runs/{workflow_run_id}`

Get a specific run by ID with full step detail.

**Error**: `404 WORKFLOW_RUN_NOT_FOUND`

---

## Workflow Composite & Artifacts

Tag: `workflow`

### `POST /workflow/composite/company-to-sheet`

Create a draft application from a company and sync to Google Sheets.

**Body** (`CompanyToSheetPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `company_id` | int | required | — |
| `spreadsheet_id` | string | required | — |
| `status` | string | `"draft"` | Application status |
| `notes` | string | — | — |
| `channel` | string | — | e.g. `"email"` |
| `application_date` | string | — | ISO date |
| `applications_worksheet` | string | `"Applications"` | Worksheet tab name |
| `sync_openings` | bool | false | Also sync openings |
| `openings_worksheet` | string | `"Openings"` | — |
| `confirm_sheets_write` | bool | false | **Required consent** |
| `confirm_sqlite_source_of_truth` | bool | false | **Required consent** |

**Response 200**:
```json
{
  "data": {
    "status": "ok",
    "company_id": 42,
    "application_id": 7,
    "spreadsheet_id": "...",
    "applications_worksheet": "Applications",
    "applications_synced": 3,
    "openings_synced": null,
    "sqlite_is_source_of_truth": true
  }
}
```

**Errors**: `403` (consent), `404 COMPANY_NOT_FOUND`, `502 SHEETS_SYNC_FAILED`

---

### `POST /workflow/composite/opening-to-sheet`

Create a draft application from a job opening and sync to Google Sheets.

**Body** (`OpeningToSheetPayload`): Same as `CompanyToSheetPayload` but with `opening_id` instead of `company_id`.

**Errors**: `403` (consent), `404 OPENING_NOT_FOUND`, `502 SHEETS_SYNC_FAILED`

---

### `POST /workflow/composite/refresh-to-sheets`

Sync openings and applications projections to Google Sheets (no crawl).

**Body** (`RefreshToSheetsPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `spreadsheet_id` | string | required | — |
| `openings_worksheet` | string | `"Openings"` | — |
| `applications_worksheet` | string | `"Applications"` | — |
| `confirm_sheets_write` | bool | false | **Required** |
| `confirm_sqlite_source_of_truth` | bool | false | **Required** |

**Response 200**:
```json
{
  "data": {
    "status": "ok",
    "spreadsheet_id": "...",
    "openings_synced": 120,
    "applications_synced": 45,
    "sqlite_is_source_of_truth": true
  }
}
```

**Errors**: `403` (consent), `502 SHEETS_SYNC_FAILED`

---

### `POST /workflow/artifacts/generate-letters`

Run the motivation letter generation pipeline (LLM-backed).

**Body** (`GenerateLettersPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `dry_run` | bool | false | — |
| `limit` | int | — | Max letters to generate |
| `model` | string | — | LLM model name override |
| `confirm_llm_usage` | bool | false | **Required consent** |

**Error**: `403 LLM_USAGE_CONSENT_REQUIRED`

---

### `POST /workflow/artifacts/convert-letters-pdf`

Convert generated Markdown letters to PDF.

**Body** (`ConvertLettersPdfPayload`): Empty object `{}`

**Errors**: `404` (letters directory not found), otherwise crawl summary.

---

## Dashboard & Analytics

Tag: `dashboard`, `analytics`

### `GET /dashboard`

Global application dashboard with machine metrics.

**Response 200**:
```json
{
  "data": {
    "counts": {
      "openings": 450,
      "qualified": 120,
      "applied": 15,
      "responses": 3,
      "companies": 80,
      "sources": 25,
      "candidates": 65
    },
    "machine_status": {
      "state": "idle",
      "auto_send_rate": 0.0,
      "response_rate": 0.2,
      "coverage_remote": 0.85,
      "coverage_onsite": 0.4,
      "coverage_countries": ["FR", "DE", "UK"]
    },
    "deltas_since_last_cycle": { /* per-step deltas */ },
    "last_cycle": { /* last cycle summary */ },
    "worker_status": { /* lock/pid info */ },
    "discovery_monitoring": { /* discovery session summary */ }
  }
}
```

---

### `GET /analytics/discovery`

Time-series discovery analytics.

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `days` | int | 7 | 1–90 (default depends on config) |

**Response 200**:
```json
{
  "data": {
    "days": 7,
    "series": [
      {
        "date": "2025-04-05",
        "candidates_discovered": 12,
        "candidates_promoted": 3,
        "openings_discovered": 45,
        "companies_created": 2
      }
    ],
    "totals": {
      "candidates_discovered": 84,
      "candidates_promoted": 21,
      "openings_discovered": 315,
      "companies_created": 14
    }
  }
}
```

---

### `GET /analytics/discovery-monitoring`

Recent discovery session health snapshot.

**Query Parameters**:

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit_sessions` | int | 10 | 1–100 |
| `stale_after_hours` | int | 24 | 1–720 |

---

### `GET /analytics/pipeline`

Workflow step performance metrics.

**Query Parameters**: `days` (default 7)

**Response 200**:
```json
{
  "data": {
    "days": 7,
    "total_runs": 5,
    "steps": [
      {
        "step_name": "crawl_openings",
        "total_count": 5,
        "ok_count": 4,
        "error_count": 1,
        "avg_duration_seconds": 45.2,
        "max_duration_seconds": 120.0
      }
    ]
  }
}
```

---

## Settings

Tag: `settings`

### `GET /settings`

Full server and runtime configuration snapshot.

**Response 200**:
```json
{
  "data": {
    "app": {
      "name": "FastJobCrawler",
      "version": "0.1.0"
    },
    "server": {
      "title": "FastJobCrawler API",
      "host": "127.0.0.1",
      "port": 8420,
      "api_prefix": "/api/v1",
      "root_dir": "/path/to/root",
      "ui_dist_dir": "/path/to/ui/dist"
    },
    "runtime": {
      "sqlite_path": "var/db.sqlite",
      "data_dir": "var/data",
      "docs_dir": "docs",
      "tracking_dir": "tracking",
      "crawler": { /* crawler config */ },
      "llm": { /* llm config */ },
      "scope": { /* scope config */ }
    },
    "workflow_defaults": {
      "persisted": false,
      "source": "WorkerConfig defaults",
      "start_payload": { /* default workflow payload */ }
    },
    "sheets": {
      "source_of_truth": "sqlite",
      "projection_layer": "google_sheets",
      "credentials": {
        "auth_ready": false,
        "service_account_configured": false
      }
    },
    "ollama": {
      "base_url": "http://localhost:11434",
      "reachable": true,
      "version": "0.1.0",
      "configured_models": ["qwen3:8b"],
      "available_models": ["qwen3:8b", "llama3.2"],
      "running_models": []
    }
  }
}
```

---

## Admin — Reporting & Exports

Tag: `admin` — Prefix: `/admin`

### `GET /admin/exports/applications`

Export application data.

**Query Parameters**:

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| `format` | string | — | `"json"` (default) \| `"csv"` |
| `status` | string | — | Filter by status |
| `company_id` | int | — | — |
| `opening_id` | int | — | — |
| `limit` | int | — | Max records |
| `confirm_personal_data_export` | bool | ✓ | **Required consent** |

**Response**: JSON object with `data` array or CSV `content` string.

---

### `GET /admin/exports/applications/shortlist`

Export the application shortlist (actionable applications).

**Query Parameters**: `format`, `status` (list), `company_id`, `opening_id`, `channel`, `limit`, `include_notes`, `confirm_personal_data_export`

---

### `GET /admin/exports/openings`

Export opening data.

**Query Parameters**: `format`, `company` (int), `source_name`, `remote_type`, `min_score`, `limit`

---

### `GET /admin/exports/companies/shortlist`

Export the company shortlist.

**Query Parameters**: `format`, `canonical_name`, `company_type`, `sector`, `headquarters_city`, `has_toulouse_presence`, `min_fit_score`, `min_priority_score`, `only_without_application`, `only_with_openings`, `limit`, `include_notes`, `confirm_personal_data_export`

---

### `GET /admin/reporting/master-tracker`

Full master tracker projection.

**Query Parameters**: `format`, `company_id`, `canonical_name`, `status`, `row_type`, `only_actionable`, `only_needs_review`, `limit`, `confirm_personal_data_export`

---

### `POST /admin/reporting/proof-pack`

Generate a proof pack (JSON + CSV snapshot of selected tracker rows).

**Body** (`ProofPackPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `output_dir` | string | — | Output directory path |
| `company_id` | int | — | Filter |
| `canonical_name` | string | — | Filter |
| `status` | string | — | Filter |
| `row_type` | string | — | Filter |
| `only_actionable` | bool | false | — |
| `only_needs_review` | bool | false | — |
| `limit` | int | — | Max rows |
| `include_json` | bool | true | — |
| `include_csv` | bool | true | — |
| `confirm_personal_data_export` | bool | false | **Required consent** |

**Errors**: `403` (consent), `400 INVALID_PROOF_PACK_FORMATS`, `400 INVALID_OUTPUT_DIR`

---

### `POST /admin/sheets/{projection}/sync`

Sync a data projection to Google Sheets.

`{projection}`: `applications` | `openings` | `companies` | `master-tracker`

**Body** (`SheetSyncPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `spreadsheet_id` | string | required | — |
| `worksheet_name` | string | — | Tab name override |
| `confirm_sheets_write` | bool | false | **Required** |
| `confirm_sqlite_source_of_truth` | bool | false | **Required** |
| `confirm_personal_data_export` | bool | false | Required for `applications` / `master-tracker` |
| `status` | string | — | Filter |
| `company_id` | int | — | Filter |
| `opening_id` | int | — | Filter |
| `company` | int | — | Filter (openings) |
| `source_name` | string | — | Filter (openings) |
| `remote_type` | string | — | Filter (openings) |
| `min_score` | float | — | Filter |
| `canonical_name` | string | — | Filter |
| `row_type` | string | — | Filter (master-tracker) |
| `only_actionable` | bool | false | — |
| `only_needs_review` | bool | false | — |
| `limit` | int | — | Max records |

**Response 200**:
```json
{
  "data": {
    "status": "ok",
    "projection": "applications",
    "spreadsheet_id": "...",
    "worksheet_name": "Applications",
    "synced_count": 45,
    "columns": ["id", "company_name", "..."],
    "filters_applied": { /* applied filters */ },
    "sqlite_is_source_of_truth": true
  }
}
```

**Errors**: `403` (consent), `502 SHEETS_SYNC_FAILED`

---

### `POST /admin/sheets/init`

Create or initialise a Google Sheets spreadsheet with the master tracker.

**Body** (`InitSheetPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `spreadsheet_id` | string | — | Existing spreadsheet (created if omitted) |
| `title` | string | — | Spreadsheet title when creating |
| `worksheet_name` | string | — | Tab name |
| `confirm_sheets_write` | bool | false | **Required** |
| `confirm_sqlite_source_of_truth` | bool | false | **Required** |
| `confirm_personal_data_export` | bool | false | **Required** |

**Response 200**:
```json
{
  "data": {
    "status": "ok",
    "spreadsheet_id": "1BxiMV...",
    "spreadsheet_url": "https://docs.google.com/spreadsheets/...",
    "title": "FastJobCrawler Master Tracker",
    "worksheet_name": "master_tracker",
    "synced_count": 180,
    "sqlite_is_source_of_truth": true,
    "data_dir": "/path/to/var/data"
  }
}
```

**Errors**: `403` (consent), `502 SHEETS_INIT_FAILED`

---

## Admin — Sources Management

Tag: `admin-sources` — Prefix: `/admin/sources`

All routes under `/api/v1/admin/sources`.

### `POST /admin/sources/seed`

Seed the source registry with curated definitions.

**Response 200**:
```json
{
  "data": {
    "definition_count": 45,
    "created_count": 12,
    "existing_count": 33,
    "registered_source_count": 45
  }
}
```

---

### `GET /admin/sources/readiness`

Platform readiness snapshot.

**Query Parameters**: `source_type`, `status`, `access_mode`, `summary_only` (bool)

**Response 200**: `{ "data": { /* snapshot or {summary} */ } }`

---

### `GET /admin/sources/coverage-report`

Source coverage analysis.

**Response 200**: `{ "data": { /* report */ } }`

---

### `GET /admin/sources/catalog-summary`

Catalog metadata summary (worldwide coverage, parser types, etc.).

**Response 200**: `{ "data": { /* summary */ } }`

---

### `POST /admin/sources/crawl-run`

Run a filtered crawl against selected sources.

**Body** (`CrawlRunPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `source_id` | int | — | Filter by specific source |
| `source_name` | string | — | Filter by name |
| `source_type` | string | — | — |
| `root_url` | string | — | — |
| `status` | string | — | — |
| `access_mode` | string | — | — |
| `crawl_priority` | string | — | — |
| `target_scope` | string | — | — |
| `max_sources` | int | — | Cap selected sources |
| `page_limit` | int | — | — |
| `links_per_page_limit` | int | — | — |
| `dry_run` | bool | true | — |
| `enable_llm_extraction` | bool | false | — |
| `confirm_network_access` | bool | false | **Required for real run** |

**Dry run without consent** returns selection preview:
```json
{
  "data": {
    "status": "dry_run",
    "network_access": "not_requested",
    "selected_source_count": 5,
    "sources": [ /* source targets */ ]
  }
}
```

**Error**: `403 NETWORK_ACCESS_CONSENT_REQUIRED`

---

### `POST /admin/sources/expand-registry`

Crawl existing sources to discover new ones.

**Body** (`ExpandRegistryPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `confirm_network_access` | bool | false | **Required** |
| `source_id` | int | — | Filter |
| `source_name` | string | — | — |
| `source_type` | string | — | — |
| `root_url` | string | — | — |
| `status` | string | — | — |
| `access_mode` | string | — | — |
| `crawl_priority` | string | — | — |
| `target_scope` | string | — | — |
| `limit_sources` | int | — | — |
| `limit_pages_per_source` | int | — | — |
| `limit_links_per_page` | int | — | — |
| `min_confidence` | float | — | — |
| `include_external_domains` | bool | — | — |
| `dry_run` | bool | — | — |
| `only_job_board` | bool | — | — |
| `only_company_careers` | bool | — | — |
| `only_aggregator` | bool | — | — |
| `skip_existing_root_urls` | bool | — | — |

**Errors**: `403 NETWORK_ACCESS_CONSENT_REQUIRED`, `400 INVALID_EXPAND_REGISTRY`

---

### `POST /admin/sources/harvest-discovery`

Harvest candidate source URLs from known sources and seed URLs.

**Body** (`HarvestDiscoveryPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `seed_urls` | list[string] | — | Extra seed URLs to crawl |
| `source_ids` | list[int] | — | Specific source IDs |
| `source_type` | string | — | Filter sources |
| `status` | string | — | — |
| `access_mode` | string | — | — |
| `limit_sources` | int | — | — |
| `limit_pages` | int | — | — |
| `limit_links_per_page` | int | — | — |
| `min_confidence` | float | 0.0 | — |
| `include_external_domains` | bool | true | — |
| `dry_run` | bool | true | — |
| `confirm_network_access` | bool | false | **Required** |

**Response 200**:
```json
{
  "data": {
    "report": { /* harvest report */ },
    "candidates": [ /* candidate objects */ ],
    "execution_log_id": 42
  }
}
```

**Errors**: `403 NETWORK_ACCESS_CONSENT_REQUIRED`, `400 NO_DISCOVERY_INPUT`

---

### `POST /admin/sources/discover-active`

Run active discovery (web search + LLM classification) to find new sources.

**Body** (`ActiveDiscoveryPayload`):

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `query_seeds` | list[string] | — | Seed queries (generated via LLM if omitted) |
| `model` | string | `"qwen3:8b"` | LLM model |
| `limit_queries` | int | — | Max queries to run |
| `delay_seconds` | float | 0.0 | Between-query delay |
| `max_results_per_query` | int | 15 | — |
| `min_relevance` | float | 0.0 | — |
| `dry_run` | bool | true | — |
| `confirm_network_access` | bool | false | **Required** |
| `confirm_llm_usage` | bool | false | **Required** |

**Response 200**:
```json
{
  "data": {
    /* active discovery report */
    "execution_log_id": 43
  }
}
```

**Errors**: `403 NETWORK_ACCESS_CONSENT_REQUIRED`, `403 LLM_USAGE_CONSENT_REQUIRED`

---

## Game Layer

Tag: `game`

The game layer provides a Godot-friendly API with consent management, a compact state snapshot, and simplified workflow commands mapped to game verbs.

### Concepts

| API Concept | Game Metaphor |
|-------------|---------------|
| Profile completeness | Player readiness |
| Worker running | Building machine / factory |
| Qualified openings | Quest board |
| Draft applications | Forge queue |
| Sent applications | Campaigns |
| Follow-up responses | Journal responses |
| Sources | Radar |
| Candidates | Scanner |
| Follow-ups due | Notifications |

---

### `GET /game/session`

Get session preferences (first launch flag, mode, permissions).

**Response 200**:
```json
{
  "first_launch": true,
  "mode": "demo",
  "demo_mode": true,
  "real_mode": false,
  "automation_permission": false,
  "send_permission": false,
  "real_data_permission": false,
  "local_data": {
    "visible": true,
    "data_dir": "/path/to/var/data",
    "preferences_path": "/path/to/var/data/game_preferences.json"
  },
  "game_preferences_reset_available": true
}
```

---

### `PUT /game/session`

Update session preferences.

**Body** (`_GameSessionPayload`):

| Field | Type | Description |
|-------|------|-------------|
| `first_launch` | bool \| null | Override first-launch flag |
| `mode` | `"demo"` \| `"real"` \| null | Game mode |
| `reset_game_preferences` | bool | Reset all preferences to defaults |

**Response 200**: Same as `GET /game/session`.

---

### `GET /game/consent`

Get current consent status.

**Response 200**:
```json
{
  "automation_permission": false,
  "send_permission": false,
  "real_data_permission": false,
  "send_requires_explicit_consent": true,
  "automation_requires_explicit_consent": true
}
```

---

### `PUT /game/consent`

Update consent flags.

**Body** (`_GameConsentPayload`):

| Field | Type | Description |
|-------|------|-------------|
| `automation_permission` | bool \| null | Allow workflow automation |
| `send_permission` | bool \| null | Allow sending emails (requires `automation_permission`) |
| `real_data_permission` | bool \| null | Allow access to real data |

**Error**: `400 INVALID_GAME_CONSENT` (e.g. `send_permission=true` without `automation_permission`)

**Response 200**: Same as `GET /game/consent`.

---

### `POST /game/commands/scan`

Run the job-board scan (maps to workflow step `crawl_openings`).

**Body** (`_GameCommandPayload`):

| Field | Type | Default |
|-------|------|---------|
| `dry_run` | bool | false |

**Response 200**:
```json
{
  "status": "accepted",
  "command": "scan",
  "dry_run": false,
  "result": { /* step result */ }
}
```

**Errors**: `409 GAME_WORKER_BUSY`, `500 GAME_STEP_FAILED`

*Emits WebSocket events: `GAME_SCAN_STARTED`, `GAME_SCAN_COMPLETED`, `GAME_STATE_CHANGED`*

---

### `POST /game/commands/qualify`

Run the qualification pass (maps to `qualification` step).

**Body**: `_GameCommandPayload`

**Errors**: `409 GAME_WORKER_BUSY`, `500 GAME_STEP_FAILED`

*Emits: `GAME_OPPORTUNITY_FOUND`, `GAME_STATE_CHANGED`*

---

### `POST /game/commands/build-drafts`

Build application drafts (maps to `candidate_generation` step).

**Body**: `_GameCommandPayload`

**Errors**: `409 GAME_WORKER_BUSY`, `500 GAME_STEP_FAILED`

*Emits: `GAME_DRAFT_CREATED`, `GAME_STATE_CHANGED`*

---

### `POST /game/commands/pause`

Request graceful pause of the worker (no body).

**Response 200**: `{ "status": "accepted", "command": "pause" }`

**Error**: `409 GAME_NO_WORKER`

*Emits: `GAME_STATE_CHANGED`*

---

### `POST /game/commands/resume`

Resume (restart) the worker.

**Body**: `_GameCommandPayload`

**Response 200**: `{ "status": "accepted", "command": "resume", "dry_run": false }`

**Error**: `409 GAME_WORKER_BUSY`

*Emits: `GAME_STATE_CHANGED`*

---

### `GET /game/state`

Compact read-only game state snapshot. **Never triggers workflows or DB writes.**

**Response 200**:
```json
{
  "player": {
    "status": "ready",
    "completeness": 0.85,
    "has_name": true,
    "has_email": true,
    "has_skills": true
  },
  "building": {
    "machine_state": "idle",
    "worker_running": false,
    "stop_requested": false
  },
  "workflow": {
    "last_run_id": 42,
    "last_run_status": "ok",
    "last_run_started_at": "2025-04-11T09:00:00+00:00",
    "last_run_finished_at": "2025-04-11T09:02:00+00:00",
    "active_step": null,
    "total_runs": 12
  },
  "opportunities": {
    "quest_board_count": 45,
    "total_openings": 380
  },
  "applications": {
    "forge_drafts": 8,
    "forge_queued": 2,
    "campaigns_sent": 5,
    "journal_responses": 1,
    "journal_rejected": 2,
    "total": 18
  },
  "sources": {
    "radar_sources_total": 25,
    "radar_sources_active": 18,
    "scanner_pending_candidates": 12
  },
  "notifications": {
    "due_followups": 3,
    "sent_followups": 8,
    "total_alerts": 3
  },
  "degraded": false
}
```

**`player.status` values**: `"ready"` (name + email + skills), `"partial"` (some fields), `"empty"` (none)

**`building.machine_state` values**: `"idle"` | `"running"` | `"stopping"`

**`degraded: true`** when profile is empty AND no sources AND no workflow runs — indicates a fresh installation needing onboarding.

---

## Error Code Index

| Code | HTTP | Description |
|------|------|-------------|
| `INVALID_SORT` | 400 | Unsupported sort field |
| `INVALID_ORDER` | 400 | Must be `asc` or `desc` |
| `OPENING_NOT_FOUND` | 404 | — |
| `COMPANY_NOT_FOUND` | 404 | — |
| `COMPANY_INTELLIGENCE_NOT_FOUND` | 404 | — |
| `COMPANY_CANONICAL_NAME_CONFLICT` | 409 | — |
| `INVALID_COMPANY_UPDATE` | 400 | — |
| `APPLICATION_NOT_FOUND` | 404 | — |
| `INVALID_APPLICATION_CREATE` | 400 | — |
| `INVALID_APPLICATION_UPDATE` | 400 | — |
| `INVALID_APPLICATION_LETTER_UPDATE` | 400 | — |
| `APPLICATION_NOT_ELIGIBLE` | 404 | Follow-up: not in eligible status |
| `MAX_FOLLOWUPS_REACHED` | 409 | Follow-up limit exceeded |
| `SMTP_NOT_CONFIGURED` | 503 | SMTP env vars missing |
| `SOURCE_NOT_FOUND` | 404 | — |
| `INVALID_SOURCE_CREATE` | 400 | — |
| `INVALID_SOURCE_UPDATE` | 400 | — |
| `INVALID_SOURCE_STATUS_UPDATE` | 400 | — |
| `INVALID_SOURCE_PLANNING_OVERRIDE` | 400 | — |
| `SOURCE_LOOKUP_CONFLICT` | 409 | Duplicate source name+type+url |
| `CANDIDATE_NOT_FOUND` | 404 | — |
| `INVALID_CANDIDATE_REVIEW` | 400 | review_status must be accepted/rejected |
| `CANDIDATE_PROMOTION_REJECTED` | 400 | — |
| `INVALID_REVIEW_STATUS` | 400 | — |
| `CV_DOCUMENT_NOT_FOUND` | 404 | — |
| `CV_PROFILE_MISSING` | 409 | CV generation needs a CV profile |
| `CV_GENERATION_INVALID_OPTION` | 400 | — |
| `FORM_ANALYSIS_INVALID_EVIDENCE` | 400 | — |
| `FORM_TEMPLATE_INVALID` | 400 | — |
| `FORM_TEMPLATE_NOT_FOUND` | 404 | — |
| `FORM_FILL_PLAN_SOURCE_INVALID` | 400 | — |
| `INTERVIEW_CONTEXT_INVALID` | 400 | — |
| `INTERVIEW_SESSION_NOT_FOUND` | 404 | — |
| `INTERVIEW_TECHNIQUE_NOT_FOUND` | 404 | — |
| `INTERVIEW_SIMULATION_NOT_STARTED` | 409 | — |
| `INTERVIEW_SIMULATION_COMPLETED` | 409 | — |
| `INVALID_GITHUB_CREDENTIALS` | 400 | Empty username or token |
| `INVALID_MAX_REPOS` | 400 | — |
| `GITHUB_USERNAME_REQUIRED` | 400 | — |
| `INVALID_LEARNING_FEEDBACK` | 400 | — |
| `INVALID_LEARNING_FEEDBACK_FILTER` | 400 | — |
| `INVALID_LEARNING_FEEDBACK_SUMMARY_FILTER` | 400 | — |
| `LEARNING_FEEDBACK_ATTRIBUTION_INVALID` | 400 | — |
| `WORKFLOW_ALREADY_RUNNING` | 409 | — |
| `WORKFLOW_NOT_RUNNING` | 409 | — |
| `WORKFLOW_STEP_INVALID` | 400 | Unknown step name |
| `WORKFLOW_STEP_FAILED` | 500 | — |
| `WORKFLOW_RUN_NOT_FOUND` | 404 | — |
| `SHEETS_WRITE_CONSENT_REQUIRED` | 403 | — |
| `SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED` | 403 | — |
| `PERSONAL_DATA_EXPORT_CONSENT_REQUIRED` | 403 | — |
| `LLM_USAGE_CONSENT_REQUIRED` | 403 | — |
| `NETWORK_ACCESS_CONSENT_REQUIRED` | 403 | — |
| `LLM_CONSENT_REQUIRED` | 400 | inline import-cv consent |
| `RESEARCH_CONSENT_REQUIRED` | 400 | inline diploma research consent |
| `SHEETS_SYNC_FAILED` | 502 | Google Sheets write error |
| `SHEETS_INIT_FAILED` | 502 | — |
| `INVALID_PROOF_PACK_FORMATS` | 400 | — |
| `INVALID_OUTPUT_DIR` | 400 | — |
| `INVALID_CRAWL_SELECTION` | 400 | — |
| `INVALID_EXPAND_REGISTRY` | 400 | — |
| `NO_DISCOVERY_INPUT` | 400 | harvest discovery needs seeds |
| `INVALID_GAME_CONSENT` | 400 | send requires automation |
| `GAME_WORKER_BUSY` | 409 | Worker already running |
| `GAME_NO_WORKER` | 409 | No worker to pause |
| `GAME_STEP_FAILED` | 500 | — |
