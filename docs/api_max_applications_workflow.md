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
  -> preflight and dry-run browser-agent checks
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
| LLM extraction/generation | Ollama running with the selected model, usually `qwen3:8b` for cheap tasks |
| browser-agent planning | `qwen3.6:35b-a3b` locally on this RTX 3070 / 32 GB RAM machine, with `qwen3.7-max` as cloud frontier candidate and `qwen3:8b` as fast fallback |
| real crawl/discovery | network access consent on the relevant endpoint |
| email sending | SMTP environment/configuration, plus an explicit operator decision |
| Sheets sync | Google credentials and Sheets consent flags |
| personal data export | explicit export consent flags |

For high-volume browser applications, model choice is a measured capability,
not a configuration slogan. The browser agent should support model-pluggable
evaluation on the same blocked proof-pack flows before changing production
defaults: DOM, screenshot, action history, profile, CV, and generated letter go
in; the model may propose the next safe browser action or a precise user
question. Only actions that remain inside the safety rules and produce proof
artifacts can count toward readiness.

On the current local machine measured for the Serge Molina run, the preferred
local browser-agent planner is `qwen3.6:35b-a3b`: it is already installed, newer
than `qwen3-coder:30b`, and better aligned with current Qwen agentic
coding/tool-use guidance. It fits the available 32 GB RAM with likely CPU
offload beyond the 8 GB RTX 3070 VRAM. `qwen3.7-max` is the current frontier
Qwen agent candidate, but it is a cloud/API model rather than a local model in
this environment; using it with CV/profile/application data requires explicit
network, provider, cost, and personal-data consent.

Measured local smoke result: `qwen3.6:35b-a3b` took about 10 minutes for 2
blocked-flow prompts on this machine, but produced one concrete next-action
proposal where `qwen3-coder:30b` stopped. Treat Qwen3.6 as the slow
quality-planner for difficult browser flows, not as the cheap high-throughput
triage model.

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

For web applications, the product direction is a browser-using application
agent, not a static template-only form filler. Deterministic templates may
remain as a cache or fast path, but the operational proof should come from a
real browser session that can navigate, inspect visible fields, fill data,
upload documents, capture screenshots/DOM/action logs, and stop at a
pre-submit state unless explicit send consent is present.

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
  max_auto_applications = 500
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
  max_auto_applications = 500
  page_limit = 3
  links_per_page_limit = 30
  min_confidence = 0.5
} | ConvertTo-Json

Invoke-RestMethod "$Base/workflow/start" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

`/workflow/start` creates a persistent `workflow_runs` row before the HTTP
request returns and includes its `run_id` in the response. The worker then
claims that queued run when its first cycle starts. Runs and steps are scoped by
authenticated user and workspace; `/workflow/runs`, `/workflow/runs/latest`,
and `/workflow/runs/{id}` only expose the caller's own runs.

The workflow limits above are per-cycle operating budgets, not hidden product
caps. Omit `max_auto_applications`, `max_cv_generations`, or
`max_motivation_letters` to leave that dimension uncapped for alpha/dev bulk
testing. Supplying a value makes the cycle process at most that many items while
leaving the rest persisted and eligible for later cycles. The local controller's
active-run limit is configurable operational backpressure
(`FASTJOBCRAWLER_MAX_ACTIVE_WORKFLOW_RUNS_PER_USER`, default `1` active worker
run per user); it must not be used to cap the total number of applications a
campaign can queue, draft, or process over time.

Pause, resume, or stop:

```powershell
Invoke-RestMethod "$Base/workflow/status"
Invoke-RestMethod "$Base/workflow/pause" -Method Post
Invoke-RestMethod "$Base/workflow/resume" -Method Post -ContentType "application/json" -Body $Body
Invoke-RestMethod "$Base/workflow/stop" -Method Post
```

Pause and stop are graceful, not instantaneous: they request cancellation and
the worker exits between steps. A step already running is allowed to finish or
fail honestly. Resume starts a new queued run with the supplied limits rather
than pretending to suspend and thaw the exact same Python frame.

Retry a completed/stopped/failed run:

```powershell
Invoke-RestMethod "$Base/workflow/runs/<run-id>/retry" `
  -Method Post `
  -ContentType "application/json" `
  -Body $Body
```

Retry creates a new persistent run linked by `retry_of_run_id`. Active runs
(`queued`, `running`, `cancel_requested`) are not retryable. The default local
runner allows at most one active workflow run per user; another user can still
queue their own run instead of sharing or controlling the first user's run.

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

For browser-agent webform readiness, the expected proof is not only "a known
template exists". A dry-run should prove that the browser agent reached a
filled pre-submit state and produced evidence artifacts:

```text
application URL opened
visible fields inspected
profile/CV/letter values mapped
documents attached where supported
multi-step flow advanced where safe
screenshots, DOM snapshots, action log, and blocker reason saved
final submit action withheld unless explicit consent exists
```

When the first opened URL is a careers or listing page, the browser-agent proof
may attempt bounded navigation before declaring `no_visible_fields`: it inspects
visible links/buttons, accepts only apply/job/careers/candidature intent on the
same host or a known ATS host, rejects account/login/privacy/cookie-like paths,
records rejected navigation reasons, and stops after the configured step limit.
The final URL is recorded in the proof result.

Repo-native CLI proof for one application target:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow browser-application-proof `
  --application-id 456 `
  --cv-file .\user_data\cv\CV.pdf `
  --cover-letter-file .\var\proof-packs\campaign-001\generated_letters_txt\application-0456-role.txt `
  --output-dir .\var\proof-packs\campaign-001\browser-agent\456 `
  --output .\var\proof-packs\campaign-001\browser-agent\456.json
```

Repo-native CLI proof across a bounded batch:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow prepare-browser-proof-targets `
  --output .\var\proof-packs\campaign-001\browser-proof-targets.json

.\.venv\Scripts\python.exe -m app.cli.main workflow browser-application-proof-batch `
  --limit 50 `
  --cv-file .\user_data\cv\CV.pdf `
  --letter-dir .\var\proof-packs\campaign-001\generated_letters_txt `
  --output-dir .\var\proof-packs\campaign-001\browser-agent-batch `
  --output .\var\proof-packs\campaign-001\browser-agent-batch.json
```

Build a model plan and reusable clarification queue from a proof batch:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow browser-agent-model-plan `
  --proof-batch .\var\proof-packs\campaign-001\browser-agent-batch.json `
  --prompt-limit 12 `
  --output .\var\proof-packs\campaign-001\browser-agent-model-plan.json
```

Actually call the local model only with explicit LLM consent:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow browser-agent-model-plan `
  --proof-batch .\var\proof-packs\campaign-001\browser-agent-batch.json `
  --model qwen3.6:35b-a3b `
  --prompt-limit 2 `
  --confirm-llm-usage `
  --output .\var\proof-packs\campaign-001\browser-agent-model-smoke.json
```

Persist the generated clarification queue into SQLite:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow import-clarification-tasks `
  --plan .\var\proof-packs\campaign-001\browser-agent-model-plan.json `
  --output .\var\proof-packs\campaign-001\import-clarification-tasks.json

.\.venv\Scripts\python.exe -m app.cli.main workflow list-clarification-tasks `
  --output .\var\proof-packs\campaign-001\clarification-tasks-open.json
```

Answer a reusable clarification task only with a real user-supplied value:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow answer-clarification-task `
  --key missing_linkedin `
  --value "https://www.linkedin.com/in/<real-profile>/" `
  --output .\var\proof-packs\campaign-001\answer-missing-linkedin.json
```

For reusable profile fields, the answer command updates both the task status and
the local `user_profile` source of truth. Currently supported reusable profile
targets are `profile.linkedin_url`, `profile.github_username`,
`profile.portfolio_url`, `profile.phone`, and `profile.location`/`profile.address`.
Do not use this command with guessed values; unanswered questions remain blockers.

If the user confirms that an optional social/profile URL does not exist, record
that answer on the clarification task without writing a fake profile URL. The
browser agent must not treat optional empty social links as blockers. Required
profile/document fields remain blockers.

Include strict browser-agent pre-submit readiness in the sendability audit:

```powershell
.\.venv\Scripts\python.exe -m app.cli.main workflow sendability-audit `
  --browser-proof-batch .\var\proof-packs\campaign-001\browser-agent-batch.json `
  --output .\var\proof-packs\campaign-001\sendability-with-browser-agent.json
```

The combined readiness metric is not a real-send count. It is the union of
implemented send channels (`email`, `webform`, `api`) and strict browser-agent
pre-submit proofs. Browser-agent-ready applications still require explicit user
approval before real submission.

Count a browser-agent proof as application-ready only when no account creation,
password, captcha, payment, missing document, or manual-answer blocker remains.
The browser proof may withhold final submit and still be useful evidence, but it
must not be counted as sendable if the filled state still requires unsupported
human-only decisions.

The browser agent should wait briefly for client-rendered form fields and use
accessible labels (`aria-labelledby`, `label[for]`) before classifying a required
field as manual. If a required custom question can be answered from existing
application materials, such as an Agentic AI experience question backed by the
candidate's generated letter/profile evidence, it may be filled deterministically.
Otherwise it remains blocked and becomes a clarification task candidate.

For public ATS/browser forms, field discovery must also use contextual form
labels, not only direct input attributes. Lever-style containers such as
`.application-question` and `.custom-question` often carry the real question text
outside the input/select element. Recurring safe fields can be answered
deterministically only when the answer is a conservative profile-level fact:
legal right to work maps to `Yes`, visa sponsorship requirement maps to `No`, and
salary expectations map to `Open to discussion`. Unknown or sensitive custom
questions remain blocked.

For radio and checkbox groups, the browser agent must target the option value,
not just the shared field name. Non-matching radio options in the same required
group are skipped and must not create blockers by themselves; only the selected
deterministic option is clicked. Checkbox fields remain opt-in unless the answer
is explicitly known from profile or campaign policy.

Browser interaction should mimic safe human browser behavior before declaring a
fillable widget blocked: scroll controls into view, use browser-side click for
intercepted radio/checkbox controls, and dispatch `input`/`change` events after a
safe value assignment when a text-like field rejects normal keystrokes. Do not use
that fallback for disabled, readonly, password, account, captcha, payment, or
unknown manual-answer fields. File upload inputs are treated separately because
ATS frameworks may replace the upload node during rendering.

Navigation must be redirect-aware. After a careers URL redirects to another
official host, links on the current host are still same-context navigation and
must not be rejected as external merely because they differ from the original
input URL. Public career intent includes common variants such as role/positions
and localized job-list paths such as `vagas`; known ATS/application hosts such
as `inhire.app` can be allowed when the link has application intent.

The current browser proof can also inspect visible JavaScript-clickable
navigation candidates such as public buttons, cards, summaries, and data-test
widgets, then scroll and click them in the browser when they carry application
intent. This is still DOM-assisted operation, not a complete visual browser
agent. The next product step is screenshot-backed action planning: capture the
page pixels, visible candidate actions, DOM context, profile, CV, and letter;
let a model propose the next safe action or a reusable clarification question;
validate that action against policy; then execute it in the real browser.
The current model-plan artifact already includes screenshot/DOM/action-log paths
and visible action candidates in prompts, but it does not execute model-selected
actions unless an explicit later step validates and applies them.
When LLM execution is enabled, each model response is parsed through a policy
gate before it can be considered for browser execution. The gate accepts only a
reusable user question, an explicit blocked reason, or a safe public `click` /
`open` / `stop` action targeting a selector observed in the proof context. It
rejects submit/send, unknown selectors, account/login/password/captcha/payment
and policy/privacy/cookie-like candidates.
LLM failures are also kept as proof data: timeout or generation errors are
recorded in `model_outputs[].response_error`, and the corresponding
`policy_decision` is rejected instead of aborting the whole planning command.
Planner prompts are intentionally compact: they carry the application URL,
final URL, blockers, screenshot/DOM/action-log pointers, a bounded list of
visible action candidates, and a short recent-event summary rather than the full
browser action log. If the local model still cannot return strict JSON quickly,
the proof should record that as model/runtime limitation instead of pretending
the browser agent is ready.

Batch browser proof output includes `profile_completion_missing`. Treat those
counts as profile setup work before scaling sends: missing LinkedIn, GitHub, or
portfolio URLs can prevent otherwise fillable ATS forms from reaching a safe
pre-submit state.

The product should not expect users to review every application one by one, but
it should ask them for reusable missing facts. A blocker such as
`missing_linkedin`, `missing_github`, `missing_portfolio`, salary preference,
notice period, work authorization, or a recurring ATS custom question should
become a campaign-level clarification task. Once answered, the value must be
stored in SQLite and reused across compatible applications. If the answer is not
known or the question is sensitive/custom and cannot be inferred from the CV or
profile, the application stays blocked.

The clarification queue is an operational blocker queue, not a vanity metric.
Reimporting the same model plan must update existing tasks by stable key instead
of creating duplicate work. The sendability count may only rise after answers
are persisted back into the local source of truth and browser proofs are rerun.

If navigation reaches a public ATS flow but the result is still blocked by
`manual_required`, do not count it as ready by volume pressure. Add deterministic
profile evidence or an ATS-specific browser step only when the field/action can
be answered safely without inventing candidate facts.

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
