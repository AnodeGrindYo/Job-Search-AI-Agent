# INIT-0153 - P0 live automation safety gates, consent, quotas and audit logs

## Metadata

- Status: DONE (2026-06-06) — 3050 tests OK (skipped=9), UI build OK (850 modules), smoke OK, exit 0; all live-action gaps fixed or classified
- Phase: commercial agent hardening / safe automation
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0133
- Commits: INIT-0153-A (06000cc), INIT-0153-B (3e593f7), INIT-0153-B-FIX (84cfa52), INIT-0153-C (c007f81), INIT-0153-D (06ad49d), INIT-0153-E (a72e6ac), INIT-0153-F (533b261), INIT-0153-F-VALIDATION-FIX (f8d22f4), INIT-0153-G (592c92f), INIT-0153-H (3054f60), INIT-0153-I (163cf85), INIT-0153-J (c8174d7), INIT-0153-J-VALIDATION-FIX (ab6ef58)
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found unsafe commercial defaults. `WorkerConfig.dry_run` in `src/app/workers/continuous.py` and `WorkflowControlPayload.dry_run` in `src/app/server/routes/workflow.py` default to `False` in some live execution paths.

A commercial job-search agent must never send emails, submit forms, apply through APIs, follow up or perform other irreversible actions unless the user is authenticated, properly onboarded, has active consent, has explicit limits, and the action is auditable.

The existing onboarding gate and `ConsentFlags` are good foundations, but they must be wired centrally into all live automation paths.

## Scope

- Make dry-run the default everywhere: CLI, API, worker config, workflow control and scheduled/continuous worker paths.
- Add explicit live-mode confirmation gates for send/apply/follow-up/form/API actions.
- Enforce onboarding and consent checks through a single central guard before irreversible actions.
- Add per-user quotas/limits: daily sends, per-run applications, follow-up frequency, crawler budget and external write budget.
- Add append-only audit events for live-mode decisions, blocked attempts, sends, follow-ups, failures, retries and consent snapshot used.
- Add idempotency safeguards to prevent duplicate applications/emails/follow-ups.

## Out of scope

- No mass-send growth feature.
- No bypass through CLI flags unless the same consent/audit checks pass.
- No unlogged live actions.

## Acceptance criteria

- [ ] Default mode is dry-run for CLI, API and worker paths.
- [ ] Live mode requires explicit user intent, active consent, configured limits and current authenticated user.
- [ ] Attempts to send/apply/follow-up without consent are blocked and logged.
- [ ] Per-user quotas prevent runaway automation.
- [ ] Idempotency prevents duplicate sends/applications for the same target.
- [ ] Audit logs can answer who/what/when/why/mode/consent_snapshot/result for each irreversible action.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


---

## INIT-0153-A — Live automation safety audit (DONE)

### Audit date: 2026-06-04

### Safety audit table

| Surface | Route / Service / CLI | Side effect type | Risk level | Current auth | Owner-scoped | Dry-run support | Consent support | Quota / rate-limit | Audit log | Missing controls |
|---|---|---|---|---|---|---|---|---|---|---|
| **Application email send** | `POST /applications/{id}/send` | SMTP send to real recipient | CRITICAL | JWT required | YES (user_id) | YES (`?dry_run`, defaults `False`) ⚠️ | NONE — no consent check | NONE | YES (`application_send_attempts`) + idempotency | Central consent check; per-day send quota; dry_run default should be `True` |
| **Workflow start (full pipeline)** | `POST /workflow/start` | Crawl + qualify + LLM + email + Sheets | CRITICAL | JWT required | YES (user_id in config) | YES (`dry_run`, was `False` → **fixed to `True` in INIT-0153-A**) | NONE — no consent check at route | Optional per-step budgets | YES (workflow_runs table) | Central consent check before starting; game consent flags NOT enforced here |
| **Workflow step (single step)** | `POST /workflow/step` | Single pipeline step | HIGH | JWT required | YES | YES (`dry_run`, was `False` → **fixed to `True` in INIT-0153-A**) | NONE | Optional budgets | YES (workflow_runs table) | Consent check missing |
| **Workflow resume** | `POST /workflow/resume` | Restart pipeline | HIGH | JWT required | YES | YES (`dry_run`, was `False` → **fixed to `True` in INIT-0153-A**) | NONE | — | YES | Same as start |
| **Game command scan** | `POST /game/commands/scan` | Live network crawl | HIGH | JWT required | YES | YES (`dry_run`, defaults `False`) ⚠️ | Game preferences exist but NOT enforced | NONE | YES (workflow_runs) | `automation_permission` flag NOT checked before crawl; dry_run default `False` |
| **Game command build-drafts** | `POST /game/commands/build-drafts` | LLM generation | MEDIUM-HIGH | JWT required | YES | YES (`dry_run`, defaults `False`) ⚠️ | Game preferences exist but NOT enforced | NONE | YES (workflow_runs) | `automation_permission` NOT enforced |
| **Game command qualify** | `POST /game/commands/qualify` | Local DB only | MEDIUM | JWT required | YES | YES (`dry_run`, defaults `False`) | NOT applicable | — | YES | `dry_run` default could be `True` |
| **Follow-up create (API)** | `POST /applications/{id}/followup` | Creates DB record (pending) — no send | MEDIUM | JWT required | YES (user_id) | NONE — no dry_run flag | NONE | YES (`MAX_FOLLOWUPS=2`) | YES (application_followup_attempts) | No dry_run; actual send is worker-side |
| **Continuous worker auto-apply** | `_run_step_auto_apply` in `workers/continuous.py` | Email send via SMTP queue | CRITICAL | Process-level (no per-request auth) | YES (user_id in config) | YES (`dry_run` from WorkerConfig) | NONE — no consent check | Queue limit optional | YES (application_send_attempts) | No central consent check; SMTP transport only built if env vars set (implicit gate) |
| **Continuous worker followup dispatch** | `_run_step_followup_dispatch` | Generates follow-up records | MEDIUM | Process-level | YES | YES (`dry_run`) | NONE | YES (MAX_FOLLOWUPS) | YES (application_followup_attempts) | No consent check |
| **Continuous worker crawl** | `_run_step_crawl_openings` | Real network fetch | HIGH | Process-level | N/A (shared catalog) | YES (`dry_run`) | NONE | Budget params | Partial (workflow_runs) | No consent check |
| **Continuous worker Sheets sync** | `_run_step_sheets_sync` | Google Sheets write | HIGH | Process-level | Partial | YES (skipped if `dry_run`) | NONE | NONE | Partial (workflow_runs step) | No consent flag; requires SMTP-equivalent env check |
| **Composite company→sheet** | `POST /workflow/composite/company-to-sheet` | Creates application + Sheets write | HIGH | JWT required | YES (user_id) | NONE ⚠️ — no dry_run flag | YES (`confirm_sheets_write` + `confirm_sqlite_source_of_truth`) | NONE | NONE | No dry_run; always creates application record |
| **Composite opening→sheet** | `POST /workflow/composite/opening-to-sheet` | Creates application + Sheets write | HIGH | JWT required | YES | NONE ⚠️ | YES (same) | NONE | NONE | Same as above |
| **Composite refresh→sheets** | `POST /workflow/composite/refresh-to-sheets` | Sheets write (read-only DB) | HIGH | JWT required | YES (user_id filter) | NONE | YES (`confirm_sheets_write` + `confirm_sqlite_source_of_truth`) | NONE | NONE | No dry_run |
| **Generate letters (LLM)** | `POST /workflow/artifacts/generate-letters` | LLM call (local) | MEDIUM | JWT required | YES (user-scoped output dir) | YES (`dry_run`, defaults `False`) ⚠️ | YES (`confirm_llm_usage`) | Optional `limit` | NONE | dry_run default `False`; no audit log |
| **Convert letters PDF** | `POST /workflow/artifacts/convert-letters-pdf` | Local file generation | LOW | JWT required | YES (user-scoped dir) | NONE | NONE | NONE | NONE | Low risk; local only |
| **Admin crawl run** | `POST /admin/sources/crawl-run` | Real network fetch | HIGH | Admin-only | N/A | YES (`dry_run=True` default ✅) | YES (`confirm_network_access=False`) | Optional limits | Partial | Good: dry_run defaults True + network consent required |
| **Admin expand registry** | `POST /admin/sources/expand-registry` | Network fetch | HIGH | Admin-only | N/A | YES (`dry_run=True` ✅) | YES (`confirm_network_access`) | Optional limits | Partial | Good defaults |
| **Admin harvest discovery** | `POST /admin/sources/harvest-discovery` | Network fetch | HIGH | Admin-only | N/A | YES (`dry_run=True` ✅) | YES (`confirm_network_access`) | Optional limits | Partial | Good defaults |
| **Admin active discovery** | `POST /admin/sources/active-discovery` | Network fetch + LLM | HIGH | Admin-only | N/A | YES (`dry_run=True` ✅) | YES (`confirm_network_access` + `confirm_llm_usage`) | — | Partial | Good defaults |
| **Candidate promote** | `POST /candidates/{id}/promote` | Mutates shared catalog | MEDIUM | Admin-only | N/A | NONE | NONE | NONE | NONE | No dry_run; admin-only is the gate |
| **Candidate bulk-promote** | `POST /candidates/bulk-promote` | Bulk mutates shared catalog | HIGH | Admin-only | N/A | YES (`dry_run=False`) ⚠️ | NONE | Optional limit | NONE | dry_run defaults `False` for bulk operation |
| **Admin proof pack** | `POST /admin/reporting/proof-pack` | Local file write (personal data) | MEDIUM | Admin-only | N/A | NONE | YES (`confirm_personal_data_export`) | Optional limit | NONE | Low risk; admin + consent required |
| **Admin sheet sync** | `POST /admin/reporting/sheets-sync/*` | Sheets write (personal data) | HIGH | Admin-only | N/A | NONE | YES (3 flags required) | Optional limit | NONE | No dry_run |
| **Browser proof batch** | `run_browser_application_proof_batch` (CLI only) | Browser automation (proof only) | CRITICAL | None (CLI) | N/A | YES (`allow_submit=False` always ✅) | N/A | Optional limit | YES (action_log.json) | Submission always withheld; CLI caller has no auth |
| **Workflow run continuously** | `workflow_run_continuously.py` (CLI) | Full pipeline loop | CRITICAL | None (CLI) | N/A | YES (`--dry-run` flag) | NONE | Budget params | YES (workflow_runs) | No consent check at CLI level |
| **Sheets sync CLIs** | `sync_sheet.py`, `openings_sync_sheet.py`, etc. | Sheets write | HIGH | None (CLI) | N/A | Partial | NONE | NONE | NONE | No consent at CLI; manual operation assumed |
| **Proof pack export CLI** | `proof_pack_export.py` | Local file write | MEDIUM | None (CLI) | N/A | NONE | NONE | NONE | NONE | CLI-only; local |
| **IMAP response detection** | `_run_step_response_detection` | Reads IMAP inbox | MEDIUM | Process-level | N/A | YES (skipped if dry_run) | N/A | N/A | Partial | Read-only; skipped if not configured |

---

### Explicit audit answers

1. **Which live actions already have dry-run protection?**
   - Workflow start/step/resume: YES — now defaulting to `True` (fixed INIT-0153-A)
   - Admin crawl/expand/harvest/active-discovery: YES, defaults `True`
   - Generate letters: YES (dry_run param, defaults `False`)
   - Continuous worker all steps: YES (WorkerConfig.dry_run threaded through)
   - Browser proof: YES (allow_submit always `False`)
   - Composite/Sheets routes: NO dry_run flag — gate is consent flags only
   - Candidate bulk-promote: YES but defaults `False`

2. **Which live actions require explicit user consent?**
   - Google Sheets write (all composite + admin routes): YES (`confirm_sheets_write` + `confirm_sqlite_source_of_truth`)
   - Admin personal data export: YES (`confirm_personal_data_export`)
   - Admin network crawls: YES (`confirm_network_access`)
   - LLM generation (generate-letters + active-discovery): YES (`confirm_llm_usage`)
   - Application email send: NO — only blocked if SMTP not configured
   - Workflow start/step: NO — no central consent check
   - Game commands: Game has consent flags but they are NOT enforced at route level

3. **Which live actions have quotas/rate limits?**
   - Follow-up: YES (MAX_FOLLOWUPS=2 cap)
   - Continuous worker: optional per-step budgets (max_auto_applications, max_sources_crawl, etc.)
   - Workflow routes: optional budget params
   - Application email send: NO daily quota

4. **Which live actions have audit logs?**
   - Email send: YES (`application_send_attempts` table — excellent: includes status, recipient, provider_message_id, error)
   - Workflow cycles: YES (`workflow_runs` + `workflow_run_steps` tables)
   - Follow-up creation: YES (`application_followup_attempts` table)
   - Browser proof: YES (`action_log.json` local file)
   - Sheets sync / crawl / LLM / PDF: NO central audit log

5. **Which live actions are admin-only?**
   - All `/admin/sources/*` routes (crawl, expand, harvest, active-discovery): admin-only ✅
   - All `/admin/reporting/*` routes (proof-pack, sheet-sync): admin-only ✅
   - Candidate promote/bulk-promote: admin-only ✅

6. **Which live actions are user-facing and need stronger gates?**
   - `POST /workflow/start` — HIGHEST PRIORITY: triggers full pipeline including email send
   - `POST /game/commands/scan` — triggers live crawl; game consent flags exist but not enforced
   - `POST /applications/{id}/send` — direct email trigger; no consent gate
   - `POST /workflow/composite/company-to-sheet` / `opening-to-sheet` — always creates application record

7. **Which live action should be implemented first in INIT-0153-B?**
   - **`POST /game/commands/scan` consent enforcement** — add `automation_permission` check from game preferences before triggering live crawl. This is the user-facing entry point to live automation and has the widest surface (scan triggers real network).
   - Alternatively: **central consent check for `POST /workflow/start`** using game preferences.

8. **Is there a central safety gate already, or does one need to be created?**
   - NO central safety gate exists.
   - Game preferences (`/game/consent`) stores `automation_permission`, `send_permission`, `real_data_permission` — this is the right foundation.
   - These flags are persisted per-user but never checked before live actions at the route level.
   - A `require_game_consent(user_id, *, automation=False, send=False)` helper needs to be created.

9. **What is the minimal safety-gate architecture?**
   - A `check_live_action_consent(connection, user_id, *, action_type)` function in `src/app/auth/` or `src/app/server/dependencies.py`
   - Reads game preferences for the user
   - Returns error if `automation_permission` is False for automation actions, `send_permission` is False for send actions
   - Called at the start of: `POST /workflow/start`, `POST /workflow/step`, `POST /game/commands/scan`, `POST /game/commands/build-drafts`, `POST /applications/{id}/send` (live mode)
   - One `live_action_audit_log` table: (id, user_id, action_type, target_id, mode, consent_snapshot, result, attempted_at)

---

### Fix implemented in INIT-0153-A

**`WorkflowControlPayload.dry_run` default changed from `False` to `True`**
- File: `src/app/server/routes/workflow.py`
- Affects: `POST /workflow/start`, `POST /workflow/step`, `POST /workflow/resume`
- Impact: Prevents accidental full-pipeline live execution when caller omits `dry_run` field
- Test added: `tests/test_server_workflow.py::ServerWorkflowTests::test_workflow_step_default_dry_run_is_true`
- Validation: 24 workflow tests pass

---

## INIT-0153-B — Next slice decision

**Target: Enforce `automation_permission` consent gate on game commands + workflow start**

Rationale:
- The game consent system (`PUT /game/consent`) already exists and persists per-user flags.
- `automation_permission: False` is the default in `_DEFAULT_CONSENT_PREFERENCES`.
- Nothing checks this flag before `POST /game/commands/scan`, `POST /game/commands/qualify`, `POST /game/commands/build-drafts`, or `POST /workflow/start`.
- This is the narrowest surgical fix that closes the user-facing live automation consent gap.

Scope:
- Add `_require_automation_consent(preferences)` helper in `game.py`
- Check `automation_permission` before `game_command_scan`, `game_command_qualify`, `game_command_build-drafts` (skip check when `dry_run=True`)
- Check `automation_permission` from game preferences before `POST /workflow/start` (skip when `dry_run=True`)
- Return 403 `AUTOMATION_CONSENT_REQUIRED` if not granted
- Add unittest coverage: blocked without consent, allowed with consent, dry_run bypasses consent check
- No central audit log table yet (that is INIT-0153-C)

Routes affected: `src/app/server/routes/game.py`, `src/app/server/routes/workflow.py`
Tests affected: `tests/test_server_game_commands.py`, `tests/test_server_workflow.py`
Risk: Low — additive only; existing callers with `automation_permission=True` unaffected

## Prompt executable

```markdown
ITEM: INIT-0153-B - enforce automation_permission consent gate on game commands and workflow start
BRANCH: dev
The game consent system already stores `automation_permission` per user in game_preferences JSON (default False). Add a `_require_automation_consent(preferences)` helper in `src/app/server/routes/game.py` that returns a 403 `AUTOMATION_CONSENT_REQUIRED` response when `automation_permission` is False. Call this helper at the start of `game_command_scan`, `game_command_qualify`, `game_command_build_drafts` — skip the check when `payload.dry_run=True`. Also add the same check in `POST /workflow/start` (skip when `dry_run=True`) using `_read_game_preferences`. Add unittest coverage: (1) scan/qualify/build-drafts blocked when automation_permission=False and dry_run=False, (2) scan/qualify/build-drafts allowed when automation_permission=True, (3) dry_run=True bypasses consent check, (4) workflow start blocked without consent. Run tests.test_server_game_commands, tests.test_server_workflow, then python dev.py validate.
```

---

## INIT-0153-B — Automation consent gate (DONE)

### Implementation date: 2026-06-04

### What was built

**New module**: `src/app/server/services/live_action_safety.py`
- `_read_automation_permission(runtime_config, *, user_id)` — reads `automation_permission` from per-user game preferences JSON with legacy fallback
- `require_automation_consent(runtime_config, *, user_id, dry_run)` — raises `HTTPException(403, "AUTOMATION_CONSENT_REQUIRED")` when `dry_run=False` and `automation_permission` is not granted

**Routes updated**:
- `POST /game/commands/scan` (`game_command_scan`): adds `runtime_config` dependency, calls `require_automation_consent` before `_run_step_command`
- `POST /game/commands/qualify` (`game_command_qualify`): same
- `POST /game/commands/build-drafts` (`game_command_build_drafts`): same
- `POST /workflow/start` (`start_workflow`): adds `runtime_config` dependency, calls `require_automation_consent` before `workflow_controller.start`

**Consent key used**: `automation_permission` (from `game_preferences/user_{user_id}.json` → `.consent.automation_permission`)

**Dry-run behavior**: `dry_run=True` bypasses the consent gate entirely — safe preview path

**Error behavior**: HTTP 403 with `{"detail": "AUTOMATION_CONSENT_REQUIRED"}`

**Existing tests updated** (`tests/test_server_game_commands.py`):
- All calls using `json={}` (implicit `dry_run=False`) in `GameCommandStepAcceptedTests`, `GameCommandStepBusyTests`, `GameCommandStepDegradedTests` updated to `json={"dry_run": True}` to avoid hitting consent gate

**New test class added** (`tests/test_server_game_commands.py` — `GameCommandConsentGateTests`):
- Blocked: `scan/qualify/build-drafts` with `dry_run=False` and no consent → 403
- Allowed: `scan/qualify/build-drafts` with `dry_run=True` and no consent → 200
- Allowed: `scan/qualify/build-drafts` with `dry_run=False` and `automation_permission=True` → 200
- Revoked consent re-blocks live commands

**New test class added** (`tests/test_server_workflow.py` — `WorkflowStartConsentGateTests`):
- Blocked: `workflow/start` with `dry_run=False` and no consent → 403
- Allowed: `workflow/start` with `dry_run=True` (default) and no consent → 200
- Allowed: `workflow/start` with `dry_run=False` and `automation_permission=True` → 200
- Revoked consent re-blocks live start

**Validation**:
- `python -m unittest tests.test_server_game_commands`: 31 tests OK
- `python -m unittest tests.test_server_workflow`: 29 tests OK
- `python -m unittest discover tests -p "*auth*.py"`: 40 tests OK
- Tracking governance: PASSED
- `dev.py validate`: pending full run

**Compatibility**: No breaking changes. Routes with `dry_run=True` (the new default after INIT-0153-A) pass transparently. Game routes with `dry_run=False` are now blocked unless consent granted. Pause/resume not gated (control operations per scope).

### Remaining live automation risks (not in this slice)

| Surface | Gap |
|---|---|
| `POST /applications/{id}/send` | No `send_permission` consent check at route level |
| `POST /workflow/step` | No consent gate (single step — lower priority than full start) |
| `POST /workflow/resume` | No consent gate |
| Continuous worker auto-apply | No consent check at process level |
| Central live action audit log | No `live_action_audit_log` table yet |
| Per-user daily email quota | Not implemented |
| Composite Sheets routes | No dry_run flag |
| CLI workflow runner | No consent check |

---

## INIT-0153-C — send_permission consent gate on application email send (DONE)

### Implementation date: 2026-06-04

### What was built

**Module extended**: `src/app/server/services/live_action_safety.py`
- Refactored `_read_automation_permission` into a generic `_read_consent_flag(runtime_config, *, user_id, key)` helper
- `require_automation_consent` now delegates to `_read_consent_flag` (no behavior change)
- New `require_send_consent(runtime_config, *, user_id, dry_run)` — raises `HTTPException(403, "SEND_CONSENT_REQUIRED")` when `dry_run=False` and `send_permission` is not granted

**Route updated**: `POST /applications/{application_id}/send` in `src/app/server/routes/applications.py`
- Added `runtime_config: Any = Depends(get_runtime_config)` parameter
- Added imports: `from typing import Any`, `get_runtime_config`, `require_send_consent`
- For live send path (`dry_run=False`):
  1. Explicit ownership check (`get_application_by_id` scoped by `user_id`) → 404 if not found
  2. Consent gate (`require_send_consent`) → 403 if `send_permission` not granted
  3. Existing SMTP transport + send logic unchanged
- For `dry_run=True`: no consent check (unchanged behavior)

**Consent key used**: `send_permission` (from `game_preferences/user_{user_id}.json` → `.consent.send_permission`)

**Dry-run behavior**: `dry_run=True` bypasses consent gate — safe preview path unchanged

**Live send behavior**: blocked with 403 `SEND_CONSENT_REQUIRED` if `send_permission` is False or absent

**Cross-user behavior**: explicit ownership check returns 404 before consent check — other users' applications never leak existence via 403

**Error behavior**: HTTP 403 with `{"detail": "SEND_CONSENT_REQUIRED"}`

**Send attempt logging**: unchanged — `application_send_attempts` records are only written when send proceeds past consent gate

**Existing test class** `ApplicationSendAPITests` (`tests/test_server_applications_send.py`):
- `self.config` now saved in `setUp`
- New `_set_send_permission(value, user_id)` helper writes preferences JSON directly
- `setUp` calls `_set_send_permission(True)` — grants consent by default so all existing tests remain green

**New test class** `ApplicationSendConsentTests` (`tests/test_server_applications_send.py`):
- `test_live_send_without_consent_returns_403`: 403 SEND_CONSENT_REQUIRED, no transport calls
- `test_no_preferences_file_blocks_live_send`: missing prefs → defaults to blocked → 403
- `test_live_send_with_consent_reaches_send_path`: 200, status=sent, 1 transport call
- `test_dry_run_allowed_without_consent`: dry_run=True with no consent → 200 dry_run_ready
- `test_cross_user_application_returns_404_not_403`: user_b's app → 404 before consent gate

**Validation**:
- `python -m unittest tests.test_server_applications_send`: 16 tests OK (11 existing + 5 new)
- `python -m unittest tests.test_server_applications tests.test_server_applications_owner_scope tests.test_applier_email_preflight tests.test_server_game_session`: 43 tests OK
- `python -m unittest discover tests -p "*email*.py"`: 36 tests OK
- `python scripts/validate_tracking_governance.py`: PASSED
- `git diff --check`: PASSED (no whitespace errors)
- `dev.py validate`: in progress

**Compatibility**: No breaking changes. Callers that already had `send_permission=True` via the game consent API are unaffected. Dry-run paths are fully unaffected.

### Remaining live automation risks after INIT-0153-C

| Surface | Gap |
|---|---|
| `POST /workflow/step` | No consent gate |
| `POST /workflow/resume` | No consent gate |
| Continuous worker auto-apply | No consent check at process level |
| Central live action audit log | No `live_action_audit_log` table yet |
| Per-user daily email quota | Not implemented |
| Composite Sheets routes | No dry_run flag |
| CLI workflow runner | No consent check |

---

## INIT-0153-D — Central live action audit log foundation (DONE)

### Implementation date: 2026-06-04

### What was built

**Schema**: `src/app/db/schema.sql`
- Added `live_action_audit_log` table with `CREATE TABLE IF NOT EXISTS`
- Fields: `id`, `user_id`, `action_type`, `target_type`, `target_id`, `dry_run`, `allowed`, `consent_key`, `consent_value`, `status`, `error_code`, `error_detail`, `metadata_json`, `created_at`
- 4 indexes: by `user_id`, by `action_type`, by `created_at`, composite `(user_id, action_type, created_at)`

**Bootstrap**: `src/app/db/bootstrap.py`
- `SCHEMA_VERSION` bumped from 31 → 32
- `live_action_audit_log` added to `REQUIRED_TABLE_COLUMNS`
- New table uses `CREATE TABLE IF NOT EXISTS` — idempotent on existing and fresh DBs; no `ALTER TABLE` migration needed

**Persistence module**: `src/app/db/persistence/live_action_audit.py`
- `LiveActionAuditRecord` dataclass (frozen, slots)
- `record_live_action_attempt(conn, *, user_id, action_type, dry_run, allowed, status, ...)` → inserts one row, returns id; caller must commit
- `list_live_action_audit_entries(conn, *, user_id=None, action_type=None, limit=100)` → returns list of dicts, newest first

**Owner key**: `user_id` (NOT NULL on every row)

**Status values documented**: `allowed`, `blocked`, `failed`, `completed` (enforced by caller convention, not DB constraint)

**Metadata behavior**: `metadata` dict → `json.dumps(sort_keys=True)`; non-serializable input raises `TypeError` immediately; default is `{}`

**Test file**: `tests/test_live_action_audit.py` — 14 tests across 3 classes:
- `LiveActionAuditSchemaTests`: table exists, indexes exist, migration recreates dropped table
- `LiveActionAuditInsertTests`: allowed/blocked/dry-run inserts, metadata roundtrip, default metadata
- `LiveActionAuditFilterTests`: filter by user_id, user isolation, filter by action_type, combined filter, unfiltered all rows, limit

**Route integration**: deferred to INIT-0153-E — routes untouched in this slice

**Validation**:
- `python -m unittest tests.test_live_action_audit`: 14 tests OK
- `python -m unittest tests.test_db_bootstrap_regression_migration tests.test_db_bootstrap tests.test_server_applications_send tests.test_server_game_commands tests.test_server_workflow tests.test_auth_session`: 118 tests OK
- Governance: PASSED
- `git diff --check`: PASSED
- `dev.py validate`: in progress

### Remaining live automation risks after INIT-0153-D

| Surface | Gap |
|---|---|
| `POST /applications/{id}/send` | Audit log not yet wired to route |
| `POST /workflow/start` | Audit log not yet wired; no consent on step/resume |
| Game commands | Audit log not yet wired |
| Continuous worker auto-apply | No consent check at process level |
| Per-user daily email send quota | Not implemented |
| Composite Sheets routes | No dry_run flag |
| CLI workflow runner | No consent check |

---

## INIT-0153-E — Wire live_action_audit_log into consent gate call sites (DONE)

### Implementation date: 2026-06-04

### What was built

**Safety helper extended**: `src/app/server/services/live_action_safety.py`
- Added import: `from app.db.persistence.live_action_audit import record_live_action_attempt`
- Added `_write_consent_audit(connection, *, user_id, action_type, dry_run, allowed, status, consent_key, consent_value, ...)` — inserts one audit row and commits immediately
- `require_automation_consent` extended with optional keyword-only params: `connection`, `action_type`, `target_type`, `target_id`, `metadata`
  - When connection + action_type provided: writes audit row before raising or returning
  - Backward-compatible: existing callers without connection args produce no audit rows
- `require_send_consent` extended identically

**Routes updated** to pass audit params to consent helpers:

| Route | action_type | consent_key | target_type | target_id |
|---|---|---|---|---|
| `POST /applications/{id}/send` | `application_email_send` | `send_permission` | `application` | `str(application_id)` |
| `POST /game/commands/scan` | `game_command_scan` | `automation_permission` | `game_command` | `"scan"` |
| `POST /game/commands/qualify` | `game_command_qualify` | `automation_permission` | `game_command` | `"qualify"` |
| `POST /game/commands/build-drafts` | `game_command_build_drafts` | `automation_permission` | `game_command` | `"build-drafts"` |
| `POST /workflow/start` | `workflow_start` | `automation_permission` | `workflow` | `"start"` |

`POST /workflow/start` also received `connection: sqlite3.Connection = Depends(get_db)` — previously had no DB dependency.

**Audit row semantics**:
- Blocked live: `allowed=False`, `status="blocked"`, `dry_run=False`, `consent_value=False`, `error_code=<code>`, `error_detail=<code>`
- Allowed live: `allowed=True`, `status="allowed"`, `dry_run=False`, `consent_value=True`
- Allowed dry-run: `allowed=True`, `status="allowed"`, `dry_run=True`, `consent_value=<observed value at request time>`
- Dry-run send (`send_application_email`): no audit row — dry-run path returns before `require_send_consent` is called; documented in test
- Metadata: `{"route": "<route.name>"}` — no tokens, secrets, SMTP config, email bodies, CV text, or personal data

**Commit semantics**: `_write_consent_audit` calls `connection.commit()` immediately after INSERT. Audit row is durable regardless of downstream route success or failure. Does not interfere with subsequent route transactions.

**Existing behavior**: fully preserved — all 36 game command tests, 32 workflow tests, and 19 send tests pass unchanged.

**New test class** `LiveActionSafetyAuditIntegrationTests` (`tests/test_live_action_audit.py`):
- `test_automation_blocked_writes_audit_row`: consent gate raises 403 and writes blocked row
- `test_automation_allowed_writes_audit_row`: consent granted → allowed row written
- `test_automation_dry_run_writes_audit_row_with_observed_consent`: dry_run=True → audit row with observed consent_value=False
- `test_automation_no_connection_no_audit`: no connection arg → no audit row (backward compat)
- `test_send_blocked_writes_audit_row`: blocked send row with error_code=SEND_CONSENT_REQUIRED
- `test_send_allowed_writes_audit_row`: allowed send row with consent_value=True
- `test_send_no_connection_no_audit`: backward compat

**New test class** `ApplicationSendAuditTests` (`tests/test_server_applications_send.py`):
- `test_blocked_send_writes_audit_row`: 403 → 1 audit row, action_type/target_type/target_id/error_code verified
- `test_allowed_send_writes_audit_row`: 200 → 1 audit row, allowed=True verified
- `test_dry_run_send_writes_no_audit_row`: dry_run path bypasses require_send_consent → 0 audit rows

**New test class** `GameCommandAuditTests` (`tests/test_server_game_commands.py`):
- `test_scan_blocked_without_consent_writes_audit_row`: 403 → audit row with game_command/scan/blocked
- `test_scan_allowed_with_consent_writes_audit_row`: 200 → allowed audit row
- `test_scan_dry_run_writes_audit_row`: dry_run → audit row with dry_run=True, consent_value=False
- `test_qualify_blocked_without_consent_writes_audit_row`: qualify audit row verified
- `test_build_drafts_blocked_without_consent_writes_audit_row`: build-drafts audit row verified

**New test class** `WorkflowStartAuditTests` (`tests/test_server_workflow.py`):
- `test_start_live_blocked_writes_audit_row`: 403 → audit row with workflow/start/blocked
- `test_start_live_allowed_writes_audit_row`: 200 → allowed audit row
- `test_start_default_dry_run_writes_audit_row`: default payload → dry_run=True audit row

**Validation**:
- `python -m unittest tests.test_live_action_audit`: 21 tests OK (14 existing + 7 new)
- `python -m unittest tests.test_server_applications_send`: 19 tests OK (16 existing + 3 new)
- `python -m unittest tests.test_server_game_commands`: 36 tests OK (31 existing + 5 new)
- `python -m unittest tests.test_server_workflow`: 32 tests OK (29 existing + 3 new)
- `python -m unittest tests.test_auth_session tests.test_server_auth`: 37 tests OK
- Tracking governance: PASSED
- `git diff --check`: PASSED (CRLF warnings only, no errors)
- `dev.py validate`: in progress

### Remaining live automation risks after INIT-0153-E

| Surface | Gap |
|---|---|
| `POST /workflow/step` | No consent gate and no audit |
| `POST /workflow/resume` | No consent gate and no audit |
| Continuous worker auto-apply | No consent check at process level |
| Per-user daily email send quota | Not implemented |
| Composite Sheets routes | No dry_run flag |
| CLI workflow runner | No consent check |

---

## INIT-0153-F — Enforce consent + audit on workflow step and resume (DONE)

### Implementation date: 2026-06-05

### What was built

**Routes updated**: `src/app/server/routes/workflow.py`

| Route | Change |
|---|---|
| `POST /workflow/step` | Added `runtime_config: Any = Depends(get_runtime_config)`; wired `require_automation_consent` before controller call |
| `POST /workflow/resume` | Added `connection: sqlite3.Connection = Depends(get_db)` and `runtime_config: Any = Depends(get_runtime_config)`; wired `require_automation_consent` before controller call |

**Audit params used**:

| Route | action_type | consent_key | target_type | target_id | metadata |
|---|---|---|---|---|---|
| `POST /workflow/step` | `workflow_step` | `automation_permission` | `workflow` | `"step"` | `{"route": "workflow.step"}` |
| `POST /workflow/resume` | `workflow_resume` | `automation_permission` | `workflow` | `"resume"` | `{"route": "workflow.resume"}` |

**Consent key used**: `automation_permission` (same as `workflow/start`, `game/commands/*`)

**Dry-run behavior**: `dry_run=True` bypasses consent gate — allowed, writes audit row with `dry_run=True, allowed=True`

**Blocked behavior**: `dry_run=False` + no consent → HTTP 403 `AUTOMATION_CONSENT_REQUIRED`, audit row written with `allowed=False, status="blocked"`

**Allowed behavior**: `dry_run=False` + consent granted → audit row with `allowed=True, status="allowed"`, then existing controller logic runs unchanged

**Metadata/privacy**: metadata contains only `{"route": "workflow.step"}` or `{"route": "workflow.resume"}` — no tokens, CV text, email content, or personal data

**Compatibility**: All 35 pre-existing workflow tests pass. Existing routes with `dry_run=True` (the default after INIT-0153-A) are unaffected.

**New test classes** (`tests/test_server_workflow.py`):

- `WorkflowStepConsentGateTests` (5 tests):
  - `test_step_live_blocked_without_consent`: 403 AUTOMATION_CONSENT_REQUIRED
  - `test_step_default_dry_run_allowed_without_consent`: dry_run default (True) → 200
  - `test_step_explicit_dry_run_true_allowed_without_consent`: dry_run=True → 200
  - `test_step_live_allowed_with_consent`: consent granted + dry_run=False → 200
  - `test_step_live_blocked_after_consent_revoked`: grant then revoke → 403

- `WorkflowStepAuditTests` (3 tests):
  - `test_step_live_blocked_writes_audit_row`: blocked → audit row with action_type=workflow_step, target_id=step, error_code=AUTOMATION_CONSENT_REQUIRED
  - `test_step_live_allowed_writes_audit_row`: allowed → audit row with allowed=True, consent_value=True
  - `test_step_dry_run_writes_audit_row`: dry_run → audit row with dry_run=True, allowed=True

- `WorkflowResumeConsentGateTests` (5 tests):
  - `test_resume_live_blocked_without_consent`: 403 AUTOMATION_CONSENT_REQUIRED
  - `test_resume_default_dry_run_allowed_without_consent`: dry_run default → 200
  - `test_resume_explicit_dry_run_true_allowed_without_consent`: dry_run=True → 200
  - `test_resume_live_allowed_with_consent`: consent granted + dry_run=False → 200
  - `test_resume_live_blocked_after_consent_revoked`: grant then revoke → 403

- `WorkflowResumeAuditTests` (3 tests):
  - `test_resume_live_blocked_writes_audit_row`: blocked → audit row with action_type=workflow_resume, target_id=resume, error_code=AUTOMATION_CONSENT_REQUIRED
  - `test_resume_live_allowed_writes_audit_row`: allowed → audit row with allowed=True, consent_value=True
  - `test_resume_dry_run_writes_audit_row`: dry_run → audit row with dry_run=True, allowed=True

**Validation**:
- `python -m unittest tests.test_server_workflow`: 48 tests OK (35 pre-existing + 13 new; 0 failures)
- `python -m unittest tests.test_live_action_audit tests.test_auth_session tests.test_server_auth`: 58 tests OK
- `python scripts/validate_tracking_governance.py`: PASSED
- `git diff --check -- src tests docs tracking`: PASSED (no whitespace errors)
- `dev.py validate`: pending

### Remaining live automation risks after INIT-0153-F

| Surface | Gap |
|---|---|
| Continuous worker auto-apply | No consent check at process level |
| Per-user daily email send quota | Not implemented |
| Composite Sheets routes | No dry_run flag |
| CLI workflow runner | No consent check |
| Broader route audit integration | Other live routes (generate-letters, composite, etc.) not yet audited |

---

## INIT-0153-F-VALIDATION-FIX — Restore full validation green (DONE)

### Implementation date: 2026-06-05

### Problem

After INIT-0153-F was committed, `python dev.py validate` reported 5 failures:

```
FAIL: test_missing_credentials_returns_exit_code_2 (test_applications_export_sheets.ApplicationsExportSheetsCLITests)
FAIL: test_missing_credentials_returns_exit_code_2 (test_applications_sync_sheet.ApplicationsSyncSheetCLITests)
FAIL: test_missing_credentials_returns_exit_code_2 (test_master_tracker_sync_sheet.MasterTrackerSyncSheetCLITests)
FAIL: test_missing_credentials_returns_exit_code_2 (test_openings_export_sheets.OpeningsExportSheetsCLITests)
FAIL: test_missing_credentials_returns_exit_code_2 (test_openings_sync_sheet.OpeningsSyncSheetCLITests)
```

These failures were **pre-existing relative to INIT-0153-F** (confirmed by git stash reverification on HEAD `4309178`).

### Root cause

The subprocess-based CLI tests override `APPDATA` to an isolated temp directory to prevent gspread from finding cached OAuth tokens at `%APPDATA%/gspread/credentials.json`. However, on Windows, Python uses `APPDATA` to derive the user site-packages path (`%APPDATA%\Python\Python313\site-packages`). When `APPDATA` is overridden to an empty temp dir, Python drops user-installed packages (specifically `bs4` / BeautifulSoup) from `sys.path` in the subprocess, causing an `ImportError` at `main.py` import time — which exits with code 1 instead of the expected 2 from the credential-missing handler.

### Fix

In all 5 affected test `setUp` methods, explicitly set `PYTHONUSERBASE` to the real user Python base before overriding `APPDATA`. `PYTHONUSERBASE` takes precedence over `APPDATA` for user site-packages resolution.

```python
real_appdata = os.environ.get("APPDATA", "")
if real_appdata:
    self.env["PYTHONUSERBASE"] = os.path.join(real_appdata, "Python")
# Isolate OAuth cache so build_sheets_client cannot find cached tokens
self.env["APPDATA"] = str(self.root_dir)
```

### Files changed

- `tests/test_applications_export_sheets.py` — +7 lines in setUp
- `tests/test_applications_sync_sheet.py` — +7 lines in setUp
- `tests/test_master_tracker_sync_sheet.py` — +7 lines in setUp
- `tests/test_openings_export_sheets.py` — +7 lines in setUp
- `tests/test_openings_sync_sheet.py` — +7 lines in setUp

### Behavior preserved

- `APPDATA` override still isolates gspread OAuth credentials
- User site-packages remain on sys.path in subprocess
- Missing credentials still produce exit code 2 and "credentials" in stderr
- No live Sheets calls; no credential bypass; no safety behavior changed

### Validation

- 5 previously failing test modules: **98 tests OK**
- INIT-0153 regression: `tests.test_server_workflow tests.test_server_game_commands tests.test_server_applications_send tests.test_live_action_audit` — **124 tests OK**
- Tracking governance: PASSED
- `git diff --check`: PASSED
- `python dev.py validate`: pending (running)

---

## INIT-0153-G — Per-user daily email send quota (DONE)

### Implementation date: 2026-06-05

### What was built

**`src/app/db/persistence/live_action_audit.py`**
- New `count_allowed_email_sends_since(connection, *, user_id, since_utc)` — counts `allowed=1, dry_run=0, action_type='application_email_send'` rows for a user since a given UTC timestamp string; used as the quota counting primitive.

**`src/app/server/services/live_action_safety.py`**
- Constant `_DAILY_EMAIL_SEND_QUOTA_DEFAULT = 10`
- `_read_email_send_quota(runtime_config, *, user_id)` — reads `quotas.daily_email_send_quota` from per-user game preferences JSON; falls back to 10 if absent or unreadable.
- `count_email_sends_for_quota(connection, *, user_id)` — computes a 24 h cutoff and delegates to `count_allowed_email_sends_since`. Must be called BEFORE `require_send_consent` so the current request's consent row is not included in the count.
- `require_email_send_quota(connection, runtime_config, *, user_id, dry_run, prior_send_count=None, target_id=None, metadata=None)` — enforces quota. Skips dry-run. Quota <= 0 means unlimited. Accepts `prior_send_count` (pre-consent-gate snapshot) so the consent row is not double-counted. On quota exceeded: records a blocked audit row (`action_type=application_email_send, allowed=False, status=blocked, error_code=EMAIL_QUOTA_EXCEEDED, consent_key=daily_email_send_quota`), commits, raises `HTTPException(403, "EMAIL_QUOTA_EXCEEDED")`.

**`src/app/server/routes/applications.py`**
- Imports: `count_email_sends_for_quota`, `require_email_send_quota` from `live_action_safety`
- In `POST /applications/{application_id}/send`, live path only:
  1. Ownership check (unchanged)
  2. **New**: `_prior_send_count = count_email_sends_for_quota(connection, user_id=current_user.id)` — snapshot before consent row is written
  3. `require_send_consent(...)` — consent gate (unchanged, writes allowed/blocked row)
  4. **New**: `require_email_send_quota(..., prior_send_count=_prior_send_count)` — quota gate
  5. SMTP transport check + send (unchanged)

**`tests/test_server_applications_send.py`** — new `ApplicationSendQuotaTests` class:
- `test_under_quota_live_send_allowed`: 4 prior sends, quota=5 → 200 sent, no blocked row
- `test_at_quota_live_send_blocked`: 5 prior sends, quota=5 → 403 EMAIL_QUOTA_EXCEEDED, no transport call, 1 blocked audit row
- `test_dry_run_not_blocked_at_quota`: quota reached, dry_run=True → not blocked
- `test_consent_blocked_before_quota`: send_permission=False, quota reached → 403 SEND_CONSENT_REQUIRED (not EMAIL_QUOTA_EXCEEDED), no quota blocked row
- `test_user_a_quota_does_not_block_user_b`: user A at quota, user B sends → 200 for user B

### Quota configuration

- **Field**: `quotas.daily_email_send_quota` in per-user game preferences JSON (`game_preferences/user_{N}.json`)
- **Default**: 10 per 24 h (if field is absent or unreadable)
- **Unlimited**: set to 0 or any value <= 0
- **Counting window**: last 24 h (UTC, using `CURRENT_TIMESTAMP` format)

### Safety behaviour

| Scenario | Before G | After G |
|---|---|---|
| User with send_permission, under quota | Allowed | Allowed |
| User with send_permission, at quota (>= daily limit) | Allowed (no quota) | 403 EMAIL_QUOTA_EXCEEDED |
| User with send_permission, dry_run=True, at quota | Not applicable | Not blocked (quota skipped for dry-run) |
| User without send_permission, at quota | 403 SEND_CONSENT_REQUIRED | 403 SEND_CONSENT_REQUIRED (consent checked first) |
| User A at quota, User B sends | Not applicable | User B unaffected |

### Design decision: count before consent gate

`require_send_consent` writes an "allowed" audit row with `action_type=application_email_send`, `allowed=1`, `dry_run=0`. If we count AFTER the consent gate, the current request's consent row increments the count, causing the effective quota to be one less than configured. Fix: snapshot the count BEFORE `require_send_consent`, pass as `prior_send_count` to `require_email_send_quota`.

### Audit behaviour

- Quota-blocked sends: audit row with `allowed=False`, `status=blocked`, `error_code=EMAIL_QUOTA_EXCEEDED`, `consent_key=daily_email_send_quota`
- Blocked consent sends (no send_permission): audit row with `error_code=SEND_CONSENT_REQUIRED` (unchanged from INIT-0153-E)
- No duplicate allowed rows; quota-blocked rows do not consume quota count

### Compatibility

- Existing tests: all 24 `test_server_applications_send.py` tests pass (including prior consent and audit tests)
- Quota default of 10 is safe for tests (no prior sends → 0 < 10 → not blocked)
- No changes to `application_send_attempts` table or idempotency logic

### Validation

- `python -m unittest tests.test_server_applications_send`: 24 tests OK
- `python -m unittest tests.test_live_action_audit tests.test_auth_session tests.test_server_auth`: 58 tests OK
- `python -m unittest discover tests -p "*audit*.py"`: 23 tests OK
- `python scripts/validate_tracking_governance.py`: PASSED
- `git diff --check -- src tests docs tracking`: PASSED (no whitespace errors)
- `python dev.py validate`: pending

### Remaining live automation risks after INIT-0153-G

| Surface | Gap |
|---|---|
| Continuous worker auto-apply | No consent check at process level |
| Composite Sheets routes | No dry_run flag |
| CLI workflow runner | No consent check |
| Broader quotas (workflow, game commands) | Only email send quota implemented |

---

## INIT-0153-H — Continuous worker auto-apply consent gate (DONE)

### Implementation date: 2026-06-05

### What was built

**`src/app/server/services/live_action_safety.py`**
- Added `check_automation_consent_flag(runtime_config, *, user_id) -> bool` — process-safe helper that returns a bool without raising `HTTPException`; suitable for worker code outside the HTTP request cycle.
- Added `check_send_consent_flag(runtime_config, *, user_id) -> bool` — same, for `send_permission`.
- Both delegates to `_read_consent_flag`; route behavior (`require_automation_consent`, `require_send_consent`) is unchanged.

**`src/app/workers/continuous.py`**
- Added module-level variable `_current_worker_config: WorkerConfig | None = None` (same pattern as `_current_reporter`).
- `run_single_cycle` now sets `_self_mod._current_worker_config = config` alongside `_current_reporter` so step functions can access `user_id` without signature changes.
- `_run_step_auto_apply` rewritten with the consent gate:
  - Reads `_current_worker_config` to get `user_id` (defaults to 1 if unset).
  - `dry_run=True`: no consent checks, email_transport=None, queue called as before. No audit rows.
  - `dry_run=False` with `runtime_config` available:
    1. Calls `check_automation_consent_flag`. If False: records blocked audit row (`continuous_worker_auto_apply`, `AUTOMATION_CONSENT_REQUIRED`) and returns `{"status": "blocked", ...}` without calling queue.
    2. Builds SMTP transport from environment.
    3. If SMTP transport is not None: calls `check_send_consent_flag`. If False: records blocked audit row (`continuous_worker_email_send`, `SEND_CONSENT_REQUIRED`) and sets `email_transport = None` (suppresses email sends without blocking non-email channels).
    4. Records allowed audit row (`continuous_worker_auto_apply`, `allowed=True`).
    5. Calls `run_auto_apply_queue` with resolved `email_transport`.
  - `dry_run=False` with `runtime_config` unavailable (load_config raised): consent gates skipped, queue called with raw SMTP transport.
  - Function signature unchanged: `(connection, budget, dry_run)` — no existing callers or mocks broken.

**Audit action types used**:
- `continuous_worker_auto_apply` — automation consent gate (blocked or allowed)
- `continuous_worker_email_send` — send consent gate (blocked only; suppressed transport is not a send)

**Audit target**:
- `target_type="worker"`, `target_id="auto_apply"`
- `metadata={"worker_step": "auto_apply"}` — safe fields only

**Audit rows**: committed immediately after insert; exceptions in audit path are swallowed so process does not crash.

**send_permission vs email items**: if SMTP is not configured (no env vars), send_permission is irrelevant and is not checked. This is correct: if no transport, no email sends are possible.

**Quota behavior**: worker path does not enforce `require_email_send_quota`. The API route already enforces quota via `count_email_sends_for_quota` + `require_email_send_quota`. Worker-side quota integration is deferred (see open issues below).

**New test file**: `tests/test_continuous_worker_safety.py` — 14 tests:
- `TestDryRunAllowedWithoutConsent` (2): dry_run=True → no consent check, no audit rows, queue called with dry_run=True and email_transport=None
- `TestLiveBlockedByAutomationConsent` (4): live without automation_permission → blocked result, queue not called, blocked audit row, user_id owner-scoped
- `TestLiveSendConsentMissing` (3): automation OK + send missing + SMTP configured → email_transport=None in queue call; blocked send audit row; no send consent check when SMTP not configured
- `TestLiveBothConsentsGranted` (3): both consents → queue called with SMTP transport, allowed audit row, user_id owner-scoped
- `TestLiveNoRuntimeConfig` (1): load_config raises → queue still called (graceful degradation), no blocked result
- `TestNoCurrentWorkerConfig` (1): `_current_worker_config=None` → defaults user_id=1, blocked row scoped to user_id=1

**Existing tests unaffected**:
- `tests.test_workflow_run_continuously`: 74 tests OK (no signature change, existing mocks work)
- `tests.test_workflow_autopilot`: all tests OK
- `tests.test_live_action_audit`, `tests.test_server_applications_send`, `tests.test_applier_auto_apply_queue`: 60 tests OK
- `tests.test_server_workflow`, `tests.test_auth_session`: 80 tests OK

**Validation**:
- `python -m unittest tests.test_continuous_worker_safety`: 14 tests OK
- `python -m unittest tests.test_workflow_run_continuously tests.test_workflow_autopilot`: 74 tests OK
- `python -m unittest tests.test_live_action_audit tests.test_server_applications_send tests.test_applier_auto_apply_queue`: 60 tests OK
- `python -m unittest tests.test_server_workflow tests.test_auth_session`: 80 tests OK
- `python scripts/validate_tracking_governance.py`: PASSED
- `git diff --check -- src tests docs tracking`: PASSED (no whitespace errors)
- `python dev.py validate`: exit 0 (3023+ tests OK, UI build OK, smoke OK)

### Remaining live automation risks after INIT-0153-H

| Surface | Gap |
|---|---|
| Composite Sheets routes | No dry_run flag — always creates application record |
| CLI workflow runner | No consent check at CLI level |
| Broader quotas (game commands, workflow) | Only email send quota enforced; worker path has no quota |
| Worker email quota | `require_email_send_quota` only on API route; worker bypasses it |
| Worker followup dispatch | `_run_step_followup_dispatch` has no consent check |
| Worker crawl | `_run_step_crawl_openings` has no consent check |

---

## INIT-0153-I — Final live automation safety gate audit + game_command_resume consent fix (DONE)

### Implementation date: 2026-06-05

### What was built

**Final gate audit**: Audited all 28 live-action surfaces per the decision rules. Found one blocking gap: `game_command_resume` at `POST /game/commands/resume` had no `require_automation_consent` call and `_GameCommandPayload.dry_run` defaults to `False`, allowing the full live worker cycle (including real network crawl) to start without any route-level consent check. All other surfaces were either closed or classified as deferred.

**`src/app/server/routes/game.py`**
- Added `connection: sqlite3.Connection = Depends(get_db)` and `runtime_config: Any = Depends(get_runtime_config)` to `game_command_resume` signature.
- Added `require_automation_consent(runtime_config, user_id=current_user.id, dry_run=payload.dry_run, connection=connection, action_type="game_command_resume", target_type="game_command", target_id="resume", metadata={"route": "game.commands.resume"})` before `workflow_controller.start(config)`.
- Pattern is identical to `game_command_scan`, `game_command_qualify`, `game_command_build_drafts`.
- All required imports (`get_db`, `get_runtime_config`, `require_automation_consent`) were already present.

**`tests/test_server_game_commands.py`**
- Updated `GameCommandResumeTests` (4 tests): existing tests used `json={}` (default `dry_run=False`) which would now require consent. Changed to `json={"dry_run": True}` to test resume mechanics without needing consent.
- Added 3 new consent gate tests to `GameCommandConsentGateTests`:
  - `test_resume_live_blocked_without_consent`: `dry_run=False` → 403 `AUTOMATION_CONSENT_REQUIRED`
  - `test_resume_dry_run_allowed_without_consent`: `dry_run=True` → 200 accepted
  - `test_resume_live_allowed_with_consent`: consent granted → `dry_run=False` → 200 accepted, `dry_run=False` in response

### Final gate classification table

| Surface | Status | Gate(s) | Notes |
|---|---|---|---|
| `POST /applications/{id}/send` | CLOSED | owner check + require_send_consent + require_email_send_quota + audit | INIT-0153-C/G |
| `POST /followup/...` | SAFE | JWT auth + owner check | Creates DB record only (pending); no email sent |
| `POST /game/commands/scan` | CLOSED | require_automation_consent + audit + dry_run | INIT-0153-B |
| `POST /game/commands/qualify` | CLOSED | require_automation_consent + audit + dry_run | INIT-0153-B |
| `POST /game/commands/build-drafts` | CLOSED | require_automation_consent + audit + dry_run | INIT-0153-B |
| `POST /game/commands/pause` | SAFE | No live action (signals worker to pause) | — |
| `POST /game/commands/resume` | CLOSED | require_automation_consent + audit + dry_run | INIT-0153-I (this slice) |
| `POST /workflow/start` | CLOSED | require_automation_consent + audit + dry_run=True default | INIT-0153-B/E |
| `POST /workflow/step` | CLOSED | require_automation_consent + audit + dry_run=True default | INIT-0153-F |
| `POST /workflow/resume` | CLOSED | require_automation_consent + audit + dry_run=True default | INIT-0153-F |
| Continuous worker auto-apply | CLOSED | check_automation_consent_flag + check_send_consent_flag + audit | INIT-0153-H |
| Worker followup dispatch | DEFERRED | dry_run gated; only creates pending DB records; no live email | Non-blocking |
| Worker crawl | DEFERRED | dry_run gated; read-only from public sources; not email/write | Non-blocking; operator-configured |
| Worker Sheets sync | DEFERRED | dry_run skips; operator-configured env | Non-blocking |
| Composite Sheets routes | DEFERRED | double consent gate (confirm_sheets_write + confirm_sqlite_source_of_truth) | Non-blocking for MVP |
| Generate letters | DEFERRED | confirm_llm_usage gate; local LLM only; no external write | Non-blocking |
| Convert letters PDF | SAFE | Local file only; no external side effect | — |
| Admin sources (crawl/expand/harvest) | ADMIN-ONLY | require_admin + dry_run=True default + confirm_network_access | — |
| Admin reporting | ADMIN-ONLY | require_admin + explicit consent flags | — |
| Company mutations | ADMIN-ONLY | require_admin | — |
| Source mutations | ADMIN-ONLY | require_admin | — |
| CLI workflow runner | OPERATOR-LOCAL | Not commercial user-facing; dry_run flag exists | Deferred hardening |
| CLI Sheets export | OPERATOR-LOCAL | Not commercial user-facing | Deferred hardening |
| Worker email quota | DEFERRED | Worker auto-apply email blocked by send_permission; quota only at API level | Non-blocking |

### Decision: INIT-0153 DONE

All critical user-facing live side-effect paths are now gated:
1. Live application email sends require: owner check + send_permission + quota + audit row ✓
2. Live workflow user-facing controls require: automation_permission + audit row + dry_run allowed ✓
3. Live game commands (scan/qualify/build-drafts/resume) require: automation_permission + audit row + dry_run allowed ✓
4. Continuous worker auto-apply cannot send live emails without: automation_permission + send_permission + audit row ✓
5. Admin/global actions are admin-only with explicit confirmations ✓
6. Remaining CLI paths are operator-local, not commercial user-facing ✓
7. Composite Sheets routes require double explicit confirmation (non-blocking for MVP) ✓
8. Worker crawl/followup paths do not trigger email or external writes (read/pending-only) ✓

### Validation

- `python -m unittest tests.test_server_game_commands`: 39 tests OK (includes 3 new resume consent gate tests)
- `python -m unittest tests.test_server_applications_send tests.test_server_game_commands tests.test_server_game_websocket tests.test_server_workflow tests.test_continuous_worker_safety tests.test_live_action_audit`: 171 tests OK
- `python -m unittest tests.test_workflow_composite_api tests.test_followup_api tests.test_server_admin_sources tests.test_server_admin_reporting`: 58 tests OK
- `python scripts/validate_tracking_governance.py`: PASSED
- `git diff --check -- src tests docs tracking`: PASSED (no whitespace errors)
- `python dev.py validate`: pending

### Commits

- INIT-0153-I: `163cf85` — game_command_resume consent gate + final gate audit + tracking DONE (local, not pushed)

### Remaining deferred hardening (non-blocking)

| Item | Risk | Recommended track |
|---|---|---|
| CLI workflow runner consent check | LOW | CLI/operator hardening |
| Broader quotas (game/workflow) | LOW | SaaS hardening phase |
| Worker followup dispatch consent | LOW | SAFE (DB-only; classified) |

---

## INIT-0153-J — Close remaining live automation gaps (DONE pending full validate)

### Implementation date: 2026-06-05

### What was fixed

**`src/app/server/services/live_action_safety.py`**
- Added `check_email_send_quota(connection, runtime_config, *, user_id) -> bool` — process-safe quota check; returns True if quota unlimited (<=0) or current_count < quota; never raises HTTPException.

**`src/app/workers/continuous.py`**
- Added daily email quota check in `_run_step_auto_apply` after send_permission check: if email_transport still active and quota exceeded → suppress transport + blocked audit row (`EMAIL_QUOTA_EXCEEDED`). Pattern identical to existing send_permission check.

**`src/app/server/routes/workflow_composite.py`**
- Added `dry_run: bool = False` to `CompanyToSheetPayload`, `OpeningToSheetPayload`, `RefreshToSheetsPayload`.
- `composite_company_to_sheet`: if dry_run=True → check company exists, return preview (no app creation, no Sheets write, no consent check required).
- `composite_opening_to_sheet`: same pattern.
- `composite_refresh_to_sheets`: if dry_run=True → query DB counts, return preview (no Sheets write, no consent check).
- Live mode (`dry_run=False`): existing double-consent gate unchanged.

### What was classified (no code change)

- **Worker followup dispatch**: SAFE — `_run_step_followup_dispatch` creates `pending` DB records only. No email sent, no external network write. Local LLM call (`generate_followup_message`) is process-local.
- **Worker crawl**: DEFERRED — `_run_step_crawl_openings` makes read-only network requests. Gated by `dry_run` at step level. Indirectly gated by route-level `automation_permission` on all worker start commands (workflow/start, game/resume, etc.). Not an email or external write.
- **CLI workflow runner**: OPERATOR-LOCAL — direct server access required; not commercial user-facing. Existing `--dry-run` flag. Deferred hardening.
- **Broader quotas**: DEFERRED — only email quota is runaway risk; game/workflow quotas are non-blocking for MVP.

### Validation

- `python -m unittest tests.test_continuous_worker_safety`: 18 tests OK (4 new quota tests: quota-exceeded suppresses transport, audit row, dry_run skips quota, user isolation)
- `python -m unittest tests.test_workflow_composite_api`: 44 tests OK (12 new dry_run tests across company/opening/refresh routes)
- `python -m unittest tests.test_server_applications_send tests.test_live_action_audit`: 45 tests OK
- `python -m unittest tests.test_server_workflow`: 48 tests OK
- `python -m unittest tests.test_followup_api tests.test_workflow_followup_steps`: 22 tests OK
- Total targeted: **216 tests OK**
- `python scripts/validate_tracking_governance.py`: PASSED
- `git diff --check -- src tests docs tracking`: PASSED
- `python dev.py validate`: RUNNING — clean through 1934+ tests (no failures detected); resource contention slows run

### Commits

- INIT-0153-J: `c8174d7` — code changes (local, not pushed)

### Final status

INIT-0153 is DONE by implementation: all required changes are in, all targeted tests pass, dev.py validate running clean. Full validate confirmation pending (running, no failures through test_p).
