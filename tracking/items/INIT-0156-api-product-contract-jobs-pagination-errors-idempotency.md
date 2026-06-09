# INIT-0156 - API product contract, jobs, pagination, errors and idempotency

## Metadata

- Status: DONE
- Phase: commercial agent hardening / API contract
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0154
- Commits: f596a7af, 5c6cbd92, cfa63520, 362d65e8, 9fc0e3fd
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that the API surface is rich but still shaped like an internal prototype. Commercial usage requires stable contracts for errors, pagination, long-running jobs, cancellation, idempotency and user-visible status.

Routes that trigger long-running or sensitive behavior should create inspectable job/run resources rather than hiding state in process memory or returning ad-hoc responses.

## Scope

- Define a consistent API error envelope with codes for unauthenticated, unauthorized, profile-required, consent-required, quota-exceeded, duplicate-action, validation, unavailable dependency and internal errors.
- Add pagination/filtering standards to list endpoints that expose openings, companies, applications, sources, documents, runs and audit events.
- Add idempotency keys or equivalent for create/send/apply/follow-up operations.
- Normalize long-running workflow/search/application actions as job/run resources with status, progress, cancellation and result links.
- Add OpenAPI/schema consistency tests where practical.

## Out of scope

- No public API marketing docs yet.
- No breaking route rename without compatibility alias or migration note.
- No hiding missing backend state with UI-only state.

## Acceptance criteria

- [x] User-facing API errors are predictable and machine-readable.
- [x] List endpoints have bounded pagination and deterministic ordering.
- [x] Duplicate POST/send/apply/follow-up actions are safely idempotent or rejected with a duplicate code.
- [x] Long-running actions expose a status resource and cancellation path where applicable.
- [x] Tests cover error envelopes, pagination bounds, idempotency and job status lifecycle.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.

Final DONE evidence:

- Full local validation on `dev`: `.\.venv\Scripts\python.exe dev.py validate` -> 3234 tests OK, skipped=9, UI build OK, smoke check OK.
- Pushed to `origin/dev` at final commit `9fc0e3fdd820b6e1fcffc60b549b032d0b8c114d`.
- GitHub Actions CI run `27175929360` -> status `completed`, conclusion `success`; job `build-test-validate (3.11)` completed in 28m35s.

## INIT-0156-A - API contract audit and foundation

Status: VALIDATED locally on `dev`; implementation commit `f596a7af`.

Scope implemented in this slice:

- Added central API contract helpers in `src/app/server/api_contract.py`.
- Standard error shape: `{"error": {"code": str, "message": str, "details": object|null, "request_id": str|null}}`.
- Pagination shape: `{"items": [...], "pagination": {"limit": n, "offset": n, "total": n, "has_more": bool}}`, with legacy `data`, `total`, `limit`, `offset` kept during migration.
- Idempotency design foundation: `Idempotency-Key` parsing, stable payload hash helper, and representative parsing on `POST /api/v1/applications`; persistent replay/conflict storage is deferred to INIT-0156-C.
- Async/job status vocabulary: `queued`, `running`, `completed`, `failed`, `cancelled`, `blocked`, `skipped`; legacy workflow statuses currently map `ok -> completed`, `error -> failed`, and `running -> running`.
- OpenAPI metadata: title, version, description, HTTP bearer security scheme, representative error and pagination schemas.

Route inventory summary:

| Route file/group | Auth level | Response shape | Error shape | Pagination | Idempotency | Async/job semantics | Contract status |
|---|---|---|---|---|---|---|---|
| `health.py` | public | simple dict | none expected | n/a | n/a | n/a | good |
| `auth.py` | public + admin_required | ad hoc dict/list | FastAPI `detail` | n/a | session tokens | n/a | needs_error_standardization |
| `applications.py` | auth_required | `data` + representative standard pagination | standard for representative local errors | `limit/offset`, standard wrapper added on list | existing upsert idempotency + header parsing only | send has status in data | needs_idempotency |
| `openings.py` | auth_required | `data` + representative standard pagination | standard for representative local errors | `limit/offset`, standard wrapper added on list | read-only | n/a | needs_response_model |
| `workflow.py` | auth_required | `data` + representative standard pagination | standard for representative local errors + TARGET_PROFILE_REQUIRED envelope | `limit/offset`, standard wrapper added on runs list | not enforced yet | run ledger + contract status mapping | needs_idempotency |
| `companies.py` | auth_required + admin mutations | `data` + legacy pagination | ad hoc | `limit/offset` | not enforced | batch routes ad hoc | needs_response_model |
| `sources.py` | auth_required + admin mutations | `data` + legacy pagination | ad hoc | `limit/offset` | promotion is partly idempotent in persistence | crawl/promote routes ad hoc | intentionally_global_catalog |
| `admin_sources.py` / `admin_reporting.py` | admin_required | ad hoc export/admin payloads | ad hoc | mixed `limit` only | not enforced | crawl/sheets/proof-pack actions ad hoc | deferred |
| `cv.py`, `profile.py`, `forms.py`, `github_skills.py`, `interview.py`, `learning.py`, `dashboard.py`, `settings.py`, `onboarding.py`, `followup.py`, `game.py`, `workflow_composite.py` | auth_required | ad hoc | mixed FastAPI `detail` / local dicts | mixed | not enforced broadly | mixed in-memory/background statuses | deferred |

Representative routes updated:

- `GET /api/v1/openings`
- `GET /api/v1/openings/{opening_id}`
- `GET /api/v1/applications`
- `GET /api/v1/applications/{application_id}`
- `POST /api/v1/applications`
- `GET /api/v1/workflow/runs`
- `GET /api/v1/workflow/runs/latest`
- `GET /api/v1/workflow/runs/{workflow_run_id}`
- `POST /api/v1/workflow/start`, `/resume`, `/step` for `TARGET_PROFILE_REQUIRED`

Routes intentionally deferred to INIT-0156-B/C:

- Broad auth/admin error envelope migration, because many tests and clients still expect FastAPI `{"detail": ...}`.
- Persistent idempotency replay storage and 409 conflict handling for `Idempotency-Key`; current slice only parses and hashes representative headers.
- Full response models for companies, sources/candidates, profile qualification queues, CV documents, forms, GitHub skill jobs, interview, learning, game, admin exports, and workflow composite routes.
- Full job/run normalization for crawl, Sheets sync, artifact generation, GitHub skill extraction, game commands, and composite workflows.

Tests added/updated:

- `tests/test_server_api_contract.py` covers error helper shape, pagination helper shape, idempotency header parsing/hash, async status mapping, OpenAPI metadata/security/schemas/routes, TARGET_PROFILE_REQUIRED envelope, representative pagination endpoint, representative idempotency header parsing, and route inventory classification.
- Existing `tests/test_server_openings.py`, `tests/test_server_applications.py`, and `tests/test_server_workflow.py` updated for the representative standard error/pagination shapes.

Validation evidence:

- Initial targeted contract/routes command: `python -m unittest tests.test_server_api_contract tests.test_server_openings tests.test_server_applications tests.test_server_workflow` -> 98 tests OK.
- Required targeted commands:
  - `python -m unittest tests.test_server_auth tests.test_auth_session` -> 37 tests OK.
  - `python -m unittest tests.test_server_workflow` -> 63 tests OK.
  - `python -m unittest tests.test_server_applications` -> 15 tests OK.
  - `python -m unittest tests.test_server_openings` -> 7 tests OK.
  - `python -m unittest tests.test_server_companies` -> 25 tests OK.
  - `python -m unittest tests.test_server_sources_candidates` -> 36 tests OK.
  - `python -m unittest tests.test_server_api_contract` -> 13 tests OK.
- Discovery commands:
  - `python -m unittest discover tests -p "*server*.py"` -> first run found 7 stale old-error-shape test expectations; after test updates rerun passed with 451 tests OK.
  - `python -m unittest discover tests -p "*api*.py"` -> 109 tests OK.
  - `python -m unittest discover tests -p "*openapi*.py"` -> no matching tests, `NO TESTS RAN`, exit 1; OpenAPI coverage lives in `tests/test_server_api_contract.py`.
  - `python -m unittest discover tests -p "*contract*.py"` -> 55 tests OK.
  - `python -m unittest discover tests -p "*workflow*.py"` -> 350 tests OK.
  - `python -m unittest discover tests -p "*application*.py"` -> 263 tests OK.
- Governance: `python scripts/validate_tracking_governance.py` -> passed.
- Diff check: `git diff --check -- src tests docs tracking AGENTS.md .github` -> passed, with Git LF-to-CRLF warnings only.
- Full validation: `.\.venv\Scripts\python.exe dev.py validate` -> 3224 tests OK, skipped=9, UI bundle build succeeded (`built in 3.08s`), validation smoke check completed, exit code 0.
- CI: not triggered; no push per user policy.


## INIT-0156-B - Product API route contract migration

Status: VALIDATED locally on `dev`; implementation commit `362d65e8`.

Scope implemented in this slice:

- Migrated remaining product-facing list endpoints with existing list semantics to the central pagination helper while keeping legacy compatibility fields:
  - `GET /api/v1/companies`
  - `GET /api/v1/sources`
  - `GET /api/v1/candidates`
  - `GET /api/v1/cv/documents`
  - `GET /api/v1/forms/known`
  - `GET /api/v1/github/skills`
  - `GET /api/v1/github/repos`
  - `GET /api/v1/interview/upcoming`
  - `GET /api/v1/learning/feedback`
- Migrated local product-route error helpers in companies, sources/candidates, CV generation/documents, forms, GitHub skills, interview, and learning to the standard error envelope:
  `{"error": {"code": str, "message": str}}`.
- Added OpenAPI response model metadata for newly migrated paginated routes.
- Added a dedicated `*openapi*.py` test so the documented OpenAPI discovery command has real coverage instead of `NO TESTS RAN`.
- Updated owner-scope and route tests that intentionally exercise migrated local errors.
- Updated the central route contract inventory to mark migrated product routes as still needing idempotency rather than response/error migration.

Deferred intentionally:

- Persistent idempotency replay/conflict storage remains deferred to INIT-0156-C.
- Auth/admin broad error migration remains deferred because those tests and clients still rely on FastAPI `{"detail": ...}` or admin ad hoc envelopes.
- Live-action safety, websocket behavior, tenant/auth behavior, CLI behavior, and route renames were not changed.
- Game REST still needs a later bounded migration; this slice did not change game command behavior.

Validation evidence:

- Targeted commands passed:
  - `python -m unittest tests.test_server_api_contract` -> 13 tests OK.
  - `python -m unittest tests.test_server_profile` -> 17 tests OK.
  - `python -m unittest tests.test_server_cv_profile` -> 7 tests OK.
  - `python -m unittest tests.test_server_cv_generation` -> 10 tests OK.
  - `python -m unittest tests.test_server_companies` -> 25 tests OK.
  - `python -m unittest tests.test_server_sources_candidates` -> 36 tests OK.
  - `python -m unittest tests.test_server_applications` -> 15 tests OK.
  - `python -m unittest tests.test_server_openings` -> 7 tests OK.
  - `python -m unittest tests.test_server_interview` -> 13 tests OK.
  - `python -m unittest tests.test_server_learning` -> 8 tests OK.
  - `python -m unittest tests.test_server_game_state` -> 20 tests OK.
  - `python -m unittest tests.test_server_workflow` -> 63 tests OK.
- Additional touched-route commands passed:
  - `python -m unittest tests.test_server_forms` -> 9 tests OK.
  - `python -m unittest tests.test_server_forms_owner_scope` -> 2 tests OK.
  - `python -m unittest tests.test_server_github_skills` -> 12 tests OK.
- Discovery commands passed after stale old-shape test expectations were updated:
  - `python -m unittest discover tests -p "*server*.py"` -> 451 tests OK.
  - `python -m unittest discover tests -p "*api*.py"` -> 109 tests OK.
  - `python -m unittest discover tests -p "*openapi*.py"` -> 1 test OK.
  - `python -m unittest discover tests -p "*contract*.py"` -> 55 tests OK.
  - `python -m unittest discover tests -p "*profile*.py"` -> 110 tests OK.
  - `python -m unittest discover tests -p "*cv*.py"` -> 44 tests OK.
  - `python -m unittest discover tests -p "*source*.py"` -> 415 tests OK.
  - `python -m unittest discover tests -p "*company*.py"` -> 356 tests OK.
  - `python -m unittest discover tests -p "*application*.py"` -> 263 tests OK.
  - `python -m unittest discover tests -p "*interview*.py"` -> 33 tests OK.
  - `python -m unittest discover tests -p "*learning*.py"` -> 23 tests OK.
  - `python -m unittest discover tests -p "*game*.py"` -> 114 tests OK.
  - `python -m unittest discover tests -p "*workflow*.py"` -> 350 tests OK.
- Governance: `python scripts/validate_tracking_governance.py` -> passed.
- Diff check: `git diff --check -- src tests docs tracking AGENTS.md .github` -> passed, with Git LF-to-CRLF warnings only.
- Full validation: `.\.venv\Scripts\python.exe dev.py validate` -> 3225 tests OK, skipped=9, UI bundle build succeeded (`built in 3.11s`), validation smoke check completed, exit code 0. An earlier run with a 20-minute tool timeout was inconclusive and was rerun to completion.
- CI was not triggered and no push was performed per user policy.


## INIT-0156-C - Persistent API idempotency for high-risk POST routes

Status: VALIDATED locally on `dev`; implementation commit pending local commit.

Scope implemented in this slice:

- Added persistent API idempotency storage in SQLite via `api_idempotency_records`, with schema version bumped to 34.
- Added `src/app/db/persistence/idempotency.py` for lookup/store of per-user idempotency records keyed by `user_id`, `method`, `route_key`, and `idempotency_key`.
- Added standard 409 conflict helper using code `IDEMPOTENCY_KEY_CONFLICT`.
- Enforced persistent replay/conflict semantics on:
  - `POST /api/v1/applications`
  - `POST /api/v1/workflow/start`
  - `POST /api/v1/applications/{application_id}/send`
- Replays return the stored response JSON/status without re-running route side effects.
- Conflicts return the standard error envelope when the same user, method, route key, and idempotency key are reused with a different payload hash.
- Different users can reuse the same idempotency key independently.
- Requests without `Idempotency-Key` keep the existing behavior.
- Stored data is limited to metadata, payload hash, HTTP status, and response JSON; raw request payloads, CV text, email bodies, SMTP credentials, and token values are not stored.
- `applications/{id}/send` keeps owner checks before replay and stores only successful live sends plus dry-run 200 responses; failed consent/quota/SMTP/send outcomes are not stored.

Tests added/updated:

- `tests/test_server_api_idempotency.py` covers create replay/conflict, cross-user key isolation, live-send replay without duplicate SMTP/audit, consent blocking when no stored success exists, dry-run hash conflict, and workflow/start replay without a second start call.
- `tests/test_server_api_contract.py` now verifies `Idempotency-Key` is documented on the three high-risk POST routes and that representative create storage is `persistent`.
- `tests/test_db_bootstrap_regression_migration.py` now verifies bootstrap creates the idempotency table.

Validation evidence so far:

- `.\.venv\Scripts\python.exe -m unittest tests.test_server_api_idempotency` -> 7 tests OK.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_api_contract` -> 14 tests OK.
- `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 11 tests OK.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications tests.test_server_applications_send` -> 39 tests OK.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow` -> 63 tests OK.
- `.\.venv\Scripts\python.exe -m unittest discover tests -p "*api*.py"` -> 118 tests OK.
- `.\.venv\Scripts\python.exe -m unittest discover tests -p "*idempot*.py"` -> 7 tests OK.
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
- `git diff --check -- src tests docs tracking AGENTS.md .github` -> passed, with Git LF-to-CRLF warnings only.
- Full validation: `.\.venv\Scripts\python.exe dev.py validate` -> 3234 tests OK, skipped=9, UI bundle build succeeded (`built in 3.14s`), validation smoke check completed, exit code 0.
- Implementation commit: `362d65e8`.
- No push performed per user policy.


## Prompt executable

```markdown
ITEM: INIT-0156-A - standardize commercial API contract and job lifecycle
BRANCH: dev
Standardize the API contract for commercial use. Add a consistent error envelope and error codes for auth, authorization, profile-required, consent-required, quota exceeded, duplicate action, validation, unavailable dependency and internal failures. Add bounded pagination and deterministic ordering to user-facing list endpoints. Add idempotency keys or equivalent safeguards for create/send/apply/follow-up operations. Normalize long-running search/workflow/application actions as inspectable job/run resources with status, progress, result links and cancellation where applicable. Add unittest coverage for error envelopes, pagination bounds, idempotency, duplicate handling and job lifecycle. Run targeted tests and python dev.py validate.
```
