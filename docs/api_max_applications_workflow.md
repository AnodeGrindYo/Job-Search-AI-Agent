# FastJobCrawler API workflow for maximum application throughput

This document describes the API-first operating workflow for a user who starts
with an initial CV and wants FastJobCrawler to process as many relevant
applications as possible while keeping safety, consent, evidence, and recovery
visible.

Base URL when the local host is running:

```text
http://127.0.0.1:8420/api/v1
```

Interactive API documentation:

```text
http://127.0.0.1:8420/docs
http://127.0.0.1:8420/redoc
```

## 1. Operating model

FastJobCrawler is campaign-first and batch-first. The normal path is not:

```text
open one job -> write one letter -> approve one application -> repeat
```

The intended high-throughput API flow is:

```text
initial CV
  -> profile import and enrichment
  -> source seeding and discovery
  -> crawl and qualification
  -> company evidence and intelligence
  -> CV/application draft generation
  -> preflight and dry-run send checks
  -> controlled auto-apply / manual send only after consent
  -> follow-up and response detection
  -> reporting, Sheets projection, and proof packs
```

SQLite remains the source of truth. Google Sheets is only an operational
projection.

## 2. Preconditions

Install and launch the project from the repository root:

```powershell
.\.venv\Scripts\python.exe dev.py install
.\.venv\Scripts\python.exe dev.py bootstrap
.\.venv\Scripts\python.exe dev.py serve --host 127.0.0.1 --port 8420
```

Check the API:

```powershell
Invoke-RestMethod http://127.0.0.1:8420/api/v1/health
```

Expected response:

```json
{ "status": "ok" }
```

Optional services for real operation:

| Capability | Requirement |
|------------|-------------|
| LLM extraction/generation | Ollama running with the selected model, usually `qwen3:8b` |
| real crawl/discovery | network access consent on the relevant endpoint |
| email sending | SMTP environment/configuration, plus an explicit operator decision |
| Sheets sync | Google credentials and Sheets consent flags |
| personal data export | explicit export consent flags |

## 3. Consent and safety rules

Start every campaign with dry runs. Only switch to real effects after the user
has reviewed scope, budget, and risks.

Important consent flags used by API endpoints:

| Flag | Used for |
|------|----------|
| `confirm_network_access: true` | real crawl/discovery HTTP requests |
| `confirm_llm_usage: true` or `confirm: true` | LLM-backed extraction/generation |
| `confirm_sheets_write: true` | Google Sheets writes |
| `confirm_sqlite_source_of_truth: true` | acknowledgement that Sheets is not authoritative |
| `confirm_personal_data_export: true` | exports/proof packs containing personal data |

For application sending, always run preflight/dry-run first. Do not run
`auto_apply` or `POST /applications/{id}/send?dry_run=false` until SMTP is
configured and the user has explicitly approved real sending.

## 4. Phase A - import the initial CV into the profile

The API import endpoint expects CV Markdown text in `cv_text`. If the user has a
PDF or DOCX, convert it to Markdown text before calling the API.

Preview without LLM or persistence:

```powershell
$Base = "http://127.0.0.1:8420/api/v1"
$CvText = Get-Content ".\user_cv.md" -Raw
$Body = @{
  cv_text = $CvText
  overwrite = $false
  skip_llm = $true
} | ConvertTo-Json

Invoke-RestMethod "$Base/profile/import-cv" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Persist extracted profile fields with LLM consent:

```powershell
$Body = @{
  cv_text = $CvText
  overwrite = $true
  skip_llm = $false
  model = "qwen3:8b"
  confirm = $true
} | ConvertTo-Json

Invoke-RestMethod "$Base/profile/import-cv" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Inspect and refine the profile:

```powershell
Invoke-RestMethod "$Base/profile"
Invoke-RestMethod "$Base/profile/skill-gaps"
```

The profile should contain target roles, required skills, nice-to-have skills,
location/remote preferences, salary constraints, blacklists, portfolio links,
GitHub username, and contact fields before high-throughput campaigns.

## 5. Phase B - seed and expand sources

Seed the curated registry:

```powershell
Invoke-RestMethod "$Base/admin/sources/seed" -Method Post
```

Inspect source readiness:

```powershell
Invoke-RestMethod "$Base/admin/sources/readiness?summary_only=true"
Invoke-RestMethod "$Base/admin/sources/catalog-summary"
```

Preview a crawl selection without network side effects:

```powershell
$Body = @{
  dry_run = $true
  max_sources = 20
  page_limit = 2
  links_per_page_limit = 25
} | ConvertTo-Json

Invoke-RestMethod "$Base/admin/sources/crawl-run" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Run real discovery only after network consent:

```powershell
$Body = @{
  dry_run = $false
  limit_sources = 20
  limit_pages_per_source = 2
  limit_links_per_page = 25
  min_confidence = 0.5
  include_external_domains = $true
  confirm_network_access = $true
} | ConvertTo-Json

Invoke-RestMethod "$Base/admin/sources/expand-registry" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Use active discovery when the registry lacks coverage. It requires both network
and LLM consent:

```powershell
$Body = @{
  dry_run = $false
  model = "qwen3:8b"
  limit_queries = 5
  max_results_per_query = 15
  min_relevance = 0.4
  confirm_network_access = $true
  confirm_llm_usage = $true
} | ConvertTo-Json

Invoke-RestMethod "$Base/admin/sources/discover-active" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Promote good candidates in batches:

```powershell
$Body = @{
  promotable_only = $true
  min_confidence = 0.6
  min_llm_score = 0.6
  limit = 50
  dry_run = $true
} | ConvertTo-Json

Invoke-RestMethod "$Base/candidates/bulk-promote" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Switch `dry_run` to `false` only after reviewing the preview.

## 6. Phase C - run high-throughput workflow steps

Use `/workflow/step` for controlled batch execution, or `/workflow/start` for a
continuous worker. Start with dry runs and bounded budgets.

Current workflow step names exposed by the server are:

```text
seed_discovery
source_expansion
candidate_promotion
crawl_openings
qualification
cv_generation
company_evidence_harvest
company_intelligence
candidate_generation
auto_apply
followup_dispatch
response_detection
master_tracker_refresh
sheets_sync
```

Recommended first campaign dry-run:

```powershell
$Campaign = @{
  once = $true
  dry_run = $true
  continue_on_error = $true
  max_sources_expand = 30
  max_candidate_promotions = 100
  max_sources_crawl = 50
  page_limit = 3
  links_per_page_limit = 30
  max_companies_harvest = 100
  max_companies_intelligence = 100
  max_cv_generations = 200
  max_motivation_letters = 200
  min_confidence = 0.5
}
```

Run steps in order:

```powershell
foreach ($Step in @(
  "seed_discovery",
  "source_expansion",
  "candidate_promotion",
  "crawl_openings",
  "qualification",
  "company_evidence_harvest",
  "company_intelligence",
  "cv_generation",
  "candidate_generation",
  "master_tracker_refresh"
)) {
  $BodyObj = $Campaign.Clone()
  $BodyObj.step_name = $Step
  $Body = $BodyObj | ConvertTo-Json
  Invoke-RestMethod "$Base/workflow/step" `
    -Method Post `
    -ContentType "application/json" `
    -Body $Body
}
```

Monitor:

```powershell
Invoke-RestMethod "$Base/workflow/status"
Invoke-RestMethod "$Base/workflow/runs/latest"
```

Use `/workflow/start` for continuous operation after the dry-run is understood:

```powershell
$Body = @{
  once = $false
  max_cycles = 3
  sleep_seconds = 300
  continue_on_error = $true
  dry_run = $true
  max_sources_expand = 30
  max_candidate_promotions = 100
  max_sources_crawl = 50
  max_companies_harvest = 100
  max_companies_intelligence = 100
  max_cv_generations = 200
  max_motivation_letters = 200
  page_limit = 3
  links_per_page_limit = 30
  min_confidence = 0.5
} | ConvertTo-Json

Invoke-RestMethod "$Base/workflow/start" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Pause, resume, or stop:

```powershell
Invoke-RestMethod "$Base/workflow/status"
Invoke-RestMethod "$Base/workflow/pause" -Method Post
Invoke-RestMethod "$Base/workflow/resume" -Method Post -ContentType "application/json" -Body $Body
Invoke-RestMethod "$Base/workflow/stop" -Method Post
```

## 7. Phase D - inspect batches, not individual applications

Use list endpoints to inspect throughput and exceptions by filters:

```powershell
Invoke-RestMethod "$Base/openings?min_relevance=0.7&limit=100"
Invoke-RestMethod "$Base/applications?status=draft&limit=100"
Invoke-RestMethod "$Base/applications?status=queued&limit=100"
Invoke-RestMethod "$Base/companies?min_score=0.6&limit=100"
```

Individual endpoints exist for inspection, but normal operations should stay
batch-first. Use single-record views to inspect samples, evidence gaps, or
exceptions:

```powershell
Invoke-RestMethod "$Base/openings/123"
Invoke-RestMethod "$Base/applications/456"
Invoke-RestMethod "$Base/companies/789"
```

For one-off send preflight:

```powershell
Invoke-RestMethod "$Base/applications/456/send?dry_run=true" -Method Post
```

Only send for real when SMTP is configured and the user has explicitly approved
the real operation:

```powershell
Invoke-RestMethod "$Base/applications/456/send?dry_run=false" -Method Post
```

For batch sending through the workflow, run `auto_apply` first with `dry_run =
true`. Switch to `dry_run = false` only after reviewing the dry-run and
operational consent.

## 8. Phase E - follow-up and response detection

After applications are sent, dispatch follow-ups and detect responses through
bounded workflow steps:

```powershell
$BodyObj = $Campaign.Clone()
$BodyObj.dry_run = $true
$BodyObj.step_name = "followup_dispatch"
$Body = $BodyObj | ConvertTo-Json

Invoke-RestMethod "$Base/workflow/step" -Method Post -ContentType "application/json" -Body $Body
```

```powershell
$BodyObj = $Campaign.Clone()
$BodyObj.dry_run = $true
$BodyObj.step_name = "response_detection"
$Body = $BodyObj | ConvertTo-Json

Invoke-RestMethod "$Base/workflow/step" -Method Post -ContentType "application/json" -Body $Body
```

Use direct follow-up for a specific eligible application only when needed:

```powershell
$Body = @{
  channel = "email"
  message_body = "Bonjour, je me permets de faire suite a ma candidature..."
} | ConvertTo-Json

Invoke-RestMethod "$Base/applications/456/followup" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

## 9. Phase F - reporting, Sheets, and proof packs

Refresh the master tracker:

```powershell
$BodyObj = $Campaign.Clone()
$BodyObj.dry_run = $true
$BodyObj.step_name = "master_tracker_refresh"
$Body = $BodyObj | ConvertTo-Json

Invoke-RestMethod "$Base/workflow/step" -Method Post -ContentType "application/json" -Body $Body
```

Export the master tracker with explicit personal-data consent:

```powershell
Invoke-RestMethod "$Base/admin/reporting/master-tracker?format=json&limit=500&confirm_personal_data_export=true"
```

Generate a proof pack:

```powershell
$Body = @{
  output_dir = ".\\var\\proof-packs\\campaign-001"
  only_actionable = $true
  only_needs_review = $false
  limit = 500
  include_json = $true
  include_csv = $true
  confirm_personal_data_export = $true
} | ConvertTo-Json

Invoke-RestMethod "$Base/admin/reporting/proof-pack" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Sync to Sheets only after confirming Sheets is a projection:

```powershell
$Body = @{
  spreadsheet_id = "<google-sheet-id>"
  worksheet_name = "master_tracker"
  confirm_sheets_write = $true
  confirm_sqlite_source_of_truth = $true
  confirm_personal_data_export = $true
  limit = 500
} | ConvertTo-Json

Invoke-RestMethod "$Base/admin/sheets/master-tracker/sync" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

## 10. Throughput tuning

Increase volume by widening sources and budgets in this order:

1. Increase source coverage: `max_sources_expand`, active discovery queries,
   promoted candidates.
2. Increase crawl volume: `max_sources_crawl`, `page_limit`,
   `links_per_page_limit`.
3. Increase enrichment throughput: `max_companies_harvest`,
   `max_companies_intelligence`.
4. Increase generation throughput: `max_cv_generations`,
   `max_motivation_letters`.
5. Increase send throughput only after dry-run preflight is clean and SMTP/user
   consent are explicit.

Recommended scaling pattern:

| Campaign size | Sources | Pages/source | CV/letters | Send mode |
|---------------|---------|--------------|------------|-----------|
| smoke | 5 | 1 | 10 | dry-run only |
| pilot | 20 | 2 | 50 | dry-run, selected real sends |
| production | 50+ | 3+ | 200+ | controlled auto-apply after consent |

## 11. Recovery guide

| Symptom | API response / code | Action |
|---------|---------------------|--------|
| workflow already running | `409 WORKFLOW_ALREADY_RUNNING` | inspect `/workflow/status`, pause/stop or wait |
| step name rejected | `400 WORKFLOW_STEP_INVALID` | use the supported step list returned by the API |
| LLM call blocked | `LLM_CONSENT_REQUIRED` or `LLM_USAGE_CONSENT_REQUIRED` | set the relevant consent flag after approval |
| network blocked | `NETWORK_ACCESS_CONSENT_REQUIRED` | rerun with dry-run or explicit network consent |
| Sheets blocked | `SHEETS_WRITE_CONSENT_REQUIRED` | confirm Sheets write and SQLite source of truth |
| export blocked | `PERSONAL_DATA_EXPORT_CONSENT_REQUIRED` | rerun with explicit export consent |
| SMTP missing | `503 SMTP_NOT_CONFIGURED` | configure SMTP or keep `dry_run=true` |
| send preflight blocked | `422` blocked preflight | inspect issues, fix data, retry dry-run |

## 12. Minimal end-to-end checklist

Use this checklist for a new user starting from a CV:

- [ ] Start API: `python dev.py serve`.
- [ ] Check `/health`.
- [ ] Convert CV to Markdown.
- [ ] Preview `/profile/import-cv` with `skip_llm=true`.
- [ ] Persist profile import with `skip_llm=false`, `confirm=true`.
- [ ] Inspect `/profile` and `/profile/skill-gaps`.
- [ ] Seed sources with `/admin/sources/seed`.
- [ ] Run dry-run source/crawl previews.
- [ ] Run bounded workflow steps through `candidate_generation`.
- [ ] Inspect `/openings`, `/companies`, `/applications`.
- [ ] Generate drafts and preflight sends in dry-run.
- [ ] Only then run controlled real sends or `auto_apply`.
- [ ] Run follow-up and response detection.
- [ ] Refresh master tracker.
- [ ] Generate proof pack.
- [ ] Sync Sheets only as projection.

## 13. Notes for API clients

- Prefer idempotent, bounded calls over unbounded loops.
- Store workflow run ids returned by `/workflow/runs/latest`.
- Treat any `dry_run=false` call as an operator-approved real action.
- Never infer success from queued/accepted status alone; inspect the latest run
  and step results.
- Keep SQLite as the authoritative record; regenerate Sheets and proof packs
  from it when needed.
