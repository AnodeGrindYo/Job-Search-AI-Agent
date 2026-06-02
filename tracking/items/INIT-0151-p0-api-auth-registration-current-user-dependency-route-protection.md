# INIT-0151 - P0 API auth registration, current-user dependency and route protection

## Metadata

- Status: DONE
- Phase: commercial agent hardening / API security foundation
- Branch: dev
- Depends on: INIT-0150, INIT-0131, INIT-0133
- Commits: INIT-0151-A through INIT-0151-N on `dev`
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

`src/app/server/routes/auth.py` exists, but the audit found that `auth_router` is not included in `src/app/server/routes/__init__.py`. The created FastAPI app therefore does not expose `/api/v1/auth/*` routes.

The audit also found that `src/app/auth/session.py` resolves the current user from `request.state.db`, while the rest of the API generally uses `Depends(get_db)`. If the auth router is mounted without fixing this boundary, authenticated routes can fail because no DB connection exists on `request.state.db`.

Finally, sensitive routers are mounted without current-user or admin dependencies. A commercial API cannot expose profile, CV, workflow, applications, settings, GitHub skills, sources, admin reporting or WebSocket surfaces without authentication and authorization.

## Scope

- Mount `auth_router` under the existing `/api/v1` router surface.
- Fix current-user resolution so it uses the same DB dependency model as the rest of the app, or add a tested request DB middleware if that is the chosen architecture.
- Add explicit route protection for every sensitive router and endpoint.
- Keep `/health` public and deliberately document any other public route.
- Add `require_admin` or equivalent guard for admin/reporting/operator routes.
- Add WebSocket authentication or reject unauthenticated WS connections cleanly.
- Preserve local development mode only as a clearly named, tested, opt-in compatibility mode.

## Out of scope

- No billing or paid account system.
- No public self-registration unless it already exists and is explicitly gated.
- No UI redesign in this item.
- No fake user injection in production/beta mode.

## Acceptance criteria

- [x] `create_app()` exposes `/api/v1/auth/me`, `/api/v1/auth/sessions` and related intended auth routes.
- [x] Auth routes do not crash because of missing `request.state.db`.
- [x] Unauthenticated requests to profile, CV, applications, workflow, settings, GitHub skills, sources, admin/reporting and write endpoints are rejected in multi-user/beta mode.
- [x] Admin routes require an admin user/session or are disabled in non-admin mode.
- [x] WebSocket connections require a valid auth token/session or fail with a clear unauthorized close/error.
- [x] Public routes are documented and covered by tests.
- [x] Local dev mode remains usable but cannot silently leak into beta/commercial mode.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.

## Progress notes

- 2026-06-01 INIT-0151-A:
  - Inspected `src/app/server/routes/__init__.py`: `auth_router` is already mounted under the API router, so no router include change was needed.
  - Changed `src/app/auth/session.py::get_current_user` to use `Depends(get_db)` instead of opening an unmanaged SQLite connection from app state. This aligns current-user resolution with the repository DB dependency lifecycle and fixed a Windows temp DB handle leak exposed by the new test.
  - Added `tests/test_server_auth.py` proving `create_app()` exposes `/api/v1/auth/me`; unauthenticated beta-mode requests return `401` with the expected Bearer-token detail, not `404`.
  - Validation evidence:
    - `python -m unittest tests.test_server_auth -v` â€” OK, 1 test.
    - `python -m unittest tests.test_server_health -v` â€” OK, 5 tests.
    - `python -m unittest tests.test_server_auth tests.test_admin_console tests.test_server_admin_reporting -v` â€” RED: `tests.test_admin_console` has existing direct route-function tests that call FastAPI handlers without injecting `connection`, producing `AttributeError: 'Depends' object has no attribute 'execute/executescript'`; `tests.test_server_auth` and `tests.test_server_admin_reporting` passed inside that run. Not broadened in INIT-0151-A.
    - `python -m unittest tests.test_server_auth tests.test_server_health tests.test_server_admin_reporting -v` â€” OK, 13 tests.
    - `python scripts/validate_tracking_governance.py` â€” OK.
    - `git diff --check -- tracking docs src tests` â€” OK with CRLF warnings only.
    - `python dev.py validate` â€” TIMED OUT after 20 minutes; full repository validation did not complete, so this item is not ready/DONE.
  - INIT-0151 is not DONE. Remaining work includes full auth route coverage, sensitive route protection, admin route dependency repair/coverage, WebSocket auth, and public route documentation.

- 2026-06-01 INIT-0151-B:
  - Repaired `GET /api/v1/auth/users`: the route now declares `connection: sqlite3.Connection = Depends(get_db)` instead of referencing an undeclared `connection` local.
  - Preserved `src/app/auth/session.py` boundary: no `from app.server.dependencies import get_db`; `get_current_user` still closes its SQLite connection in `finally`.
  - Expanded `tests/test_server_auth.py` route coverage through `create_app()`:
    - `/api/v1/auth/me` unauthenticated returns `401`, not `404`.
    - `/api/v1/auth/users` unauthenticated returns `401` without crashing.
    - `/api/v1/auth/users` with a non-admin bearer token returns `403`.
    - `/api/v1/auth/users` with an admin bearer token receives a real DB connection and returns users.
    - `/api/v1/auth/sessions` with an admin bearer token receives a real DB connection and creates a session without a `Depends` object leak.
  - Validation evidence for this slice:
    - `python -m unittest tests.test_server_auth` — OK, 5 tests.
  - INIT-0151 is not DONE. Remaining work includes broader sensitive route protection, full admin surface dependency cleanup, WebSocket auth, and public-route documentation.

- 2026-06-01 INIT-0151-C:
  - Protected the first sensitive non-auth route group with the existing `get_current_user` dependency:
    - `src/app/server/routes/profile.py` for profile reads/writes, qualification views, profile enrichment, CV import, and diploma research.
    - `src/app/server/routes/settings.py` for runtime settings, local paths, Ollama and Google Sheets credential status.
    - `src/app/server/routes/github_skills.py` for GitHub token storage, extraction, skills, repos, and extraction status.
  - No public endpoint remains in this route group; unauthenticated requests now fail through the standard bearer-token `401`.
  - Preserved INIT-0152 boundary: this slice did not implement tenant `user_id` isolation or rewrite persistence semantics.
  - Added/updated focused API tests:
    - profile route unauthenticated `401` and authenticated existing profile/qualification behavior.
    - settings route unauthenticated `401` and authenticated existing settings behavior.
    - GitHub token route unauthenticated `401` and authenticated existing token/skills/repos/status/extraction behavior.
  - Validation evidence:
    - `python -m unittest tests.test_server_auth` — OK, 5 tests.
    - `python -m unittest tests.test_auth_session tests.test_onboarding_wizard` — OK, 69 tests.
    - `python -m unittest discover tests -p "*profile*.py"` — OK, 48 tests after installing declared dependency `markitdown[all]`.
    - `python -m unittest discover tests -p "*settings*.py"` — OK, 3 tests.
    - `python -m unittest discover tests -p "*github*.py"` — OK, 41 tests, 1 skipped.
  - INIT-0151 is not DONE. Remaining work includes CV/application/workflow route protection, admin surface dependency cleanup, WebSocket auth, and full public-route documentation.

- 2026-06-01 INIT-0151-D:
  - Protected the next sensitive non-auth route group with the existing `get_current_user` dependency:
    - `src/app/server/routes/cv.py` for CV profile reads/writes, CV generation, generated CV listing, and PDF reads.
    - `src/app/server/routes/applications.py` for application listing/detail/create/update/letter/send routes.
    - `src/app/server/routes/workflow.py` for workflow status, start/stop/pause/resume/step, and workflow run history.
    - `src/app/server/routes/workflow_composite.py` for workflow composite Sheets actions and letter artifact generation/conversion.
  - Preserved INIT-0152/INIT-0153 boundaries: this slice did not add tenant `user_id` isolation, change dry-run/live defaults, alter CLI behavior, or add live automation safety gates.
  - Added/updated focused API tests:
    - CV route unauthenticated `401` and authenticated existing CV profile/generation/document/PDF behavior.
    - applications route unauthenticated `401` and authenticated existing list/detail/create/update/letter/send behavior.
    - workflow route unauthenticated `401` and authenticated existing workflow control/run behavior.
    - composite workflow route unauthenticated `401` and authenticated existing consent-gated workflow behavior.
  - Kept workflow schema validation aligned with the current DB foundation by checking `PRAGMA user_version` against `SCHEMA_VERSION` instead of stale literal `28`.
  - Validation evidence:
    - `python -m unittest tests.test_server_auth` — OK, 5 tests.
    - `python -m unittest tests.test_auth_session tests.test_onboarding_wizard` — OK, 69 tests.
    - `python -m unittest discover tests -p "*cv*.py"` — OK, 38 tests.
    - `python -m unittest discover tests -p "*application*.py"` — OK, 193 tests with existing stdout noise; required `PYTHONUSERBASE` pinned because subprocess tests override `APPDATA`.
    - `python -m unittest discover tests -p "*workflow*.py"` — OK, 279 tests with existing stdout noise; required `PYTHONUSERBASE` pinned because subprocess tests override `APPDATA`.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes/cv.py src/app/server/routes/applications.py src/app/server/routes/workflow.py src/app/server/routes/workflow_composite.py tests tracking/items/INIT-0151-p0-api-auth-registration-current-user-dependency-route-protection.md tracking/items/EVO-MASTER.md` — OK with CRLF warnings only.
  - INIT-0151 is not DONE. Remaining work includes the next minimal sensitive route group, full admin surface dependency cleanup, WebSocket auth, and public-route documentation.

- 2026-06-01 INIT-0151-E:
  - Audited mounted REST route groups in `src/app/server/routes`.
  - Protected the admin/reporting/source operations route group with `require_admin`:
    - `src/app/server/routes/admin_reporting.py` for admin exports, proof packs, and Google Sheets sync/init endpoints.
    - `src/app/server/routes/admin_sources.py` for source seeding, readiness, coverage/catalog reports, crawl runs, registry expansion, harvest discovery, and active discovery.
  - Added `docs/evolution/29_public_and_protected_rest_routes.md` to explicitly document public, auth-required, admin-required, and deferred REST groups. WebSocket auth remains deferred.
  - Preserved INIT-0152/INIT-0153 boundaries: this slice did not add tenant `user_id` isolation, alter dry-run/live defaults, or implement live automation gates.
  - Added/updated focused API tests:
    - admin reporting routes return unauthenticated `401`, non-admin `403`, and existing admin behavior remains non-crashing.
    - admin sources routes return unauthenticated `401`, non-admin `403`, and existing admin behavior remains non-crashing.
  - Validation evidence:
    - `python -m unittest tests.test_server_auth` — OK, 5 tests.
    - `python -m unittest tests.test_auth_session tests.test_onboarding_wizard` — OK, 69 tests.
    - `python -m unittest discover tests -p "*admin*.py"` — OK, 20 tests.
    - `python -m unittest discover tests -p "*source*.py"` — OK, 387 tests with existing `ResourceWarning` messages for unclosed SQLite connections.
    - `python -m unittest discover tests -p "*report*.py"` — OK, 11 tests.
    - `python -m unittest discover tests -p "*follow*.py"` — OK, 56 tests.
  - INIT-0151 is not DONE. Remaining work includes deferred REST groups, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-01 INIT-0151-F:
  - Protected the candidate/recruiter interaction REST group with the existing `get_current_user` dependency:
    - `src/app/server/routes/followup.py` for manual follow-up creation on applications.
    - `src/app/server/routes/forms.py` for known forms, form analysis, and fill-plan generation.
    - `src/app/server/routes/interview.py` for interview scheduling, evidence briefs, salary preparation, simulation, feedback, and technique library access.
  - Kept all routes in this group user-authenticated rather than admin-only; no route in this group is purely operator/admin control.
  - Preserved INIT-0152/INIT-0153 boundaries: this slice did not add tenant `user_id` isolation, alter live/dry-run semantics, or add automation safety gates.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move follow-up, forms, and interview from deferred to auth-required while keeping WebSocket auth deferred.
  - Added/updated focused API tests:
    - follow-up route unauthenticated `401` and authenticated existing follow-up behavior.
    - forms route unauthenticated `401` and authenticated existing form analysis/fill-plan behavior.
    - interview route unauthenticated `401` and authenticated existing schedule/detail/simulation/brief/prep/technique behavior.
  - Validation evidence:
    - `python -m unittest tests.test_followup_api` — OK, 9 tests.
    - `python -m unittest tests.test_server_forms` — OK, 9 tests.
    - `python -m unittest tests.test_server_interview` — OK, 13 tests.
    - `python -m unittest tests.test_server_auth` — OK, 5 tests.
    - `python -m unittest tests.test_auth_session tests.test_onboarding_wizard` — OK, 69 tests.
    - `python -m unittest discover tests -p "*follow*.py"` — OK, 57 tests.
    - `python -m unittest discover tests -p "*form*.py"` — OK, 44 tests.
    - `python -m unittest discover tests -p "*interview*.py"` — OK, 27 tests.
  - INIT-0151 is not DONE. Remaining work includes deferred REST groups, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-01 INIT-0151-G:
  - Audited the dashboard/analytics REST group in `src/app/server/routes/dashboard.py`.
  - Protected the group with the existing `get_current_user` dependency:
    - `GET /api/v1/dashboard` for operational counts, machine status, worker state, latest cycle, and discovery monitoring.
    - `GET /api/v1/analytics/discovery`, `/discovery-monitoring`, `/pipeline`, `/sources`, `/funnel`, and `/machine` for pipeline, discovery, source, funnel, and machine metrics.
  - Kept the group user-authenticated rather than admin-only; this slice did not introduce role logic.
  - Preserved INIT-0152/INIT-0153 boundaries: no tenant `user_id` isolation, live/dry-run change, scoring/source-discovery internals, or workflow internals were changed.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move dashboard/analytics from deferred to auth-required while keeping WebSocket auth deferred.
  - Added/updated focused API tests:
    - dashboard route unauthenticated `401`.
    - analytics route unauthenticated `401`.
    - authenticated existing dashboard/analytics behavior remains non-crashing.
  - Validation evidence:
    - `python -m unittest tests.test_server_dashboard_analytics` — OK, 9 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python -m unittest tests.test_server_auth` — OK, 5 tests.
    - `python -m unittest tests.test_auth_session` — OK, 32 tests.
    - `python -m unittest discover tests -p "*dashboard*.py"` — OK, 9 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python -m unittest discover tests -p "*analytics*.py"` — OK, 9 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python -m unittest discover tests -p "*auth*.py"` — OK, 37 tests.
  - INIT-0151 is not DONE. Remaining work includes deferred REST groups, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-01 CI repair after INIT-0151 route protection:
  - GitHub Actions run `26779985003` for commit `6e2b1a7` failed in `python dev.py test` with two `tests/test_server_onboarding.py` errors. Both tests still read protected `/api/v1/profile` or `/api/v1/cv/profile` routes without a bearer token and then indexed fields from the `401` response body.
  - Updated `tests/test_server_onboarding.py` to create a real test session through `create_session` and pass `Authorization: Bearer ...` only to the profile/CV routes protected by INIT-0151.
  - Validation evidence:
    - `python -m unittest tests.test_server_onboarding tests.test_server_profile tests.test_server_auth` — OK, 21 tests.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- tests/test_server_onboarding.py tracking/items/INIT-0151-p0-api-auth-registration-current-user-dependency-route-protection.md tracking/items/EVO-MASTER.md` — OK with CRLF warnings only.
    - `python dev.py test` — local Windows run timed out after 20 minutes without a final result; the CI failure itself was reproduced from GitHub Actions logs and the exact failing tests now pass locally.
  - INIT-0151 is not DONE. Remaining work and the next executable prompt stay on INIT-0151-H unless CI reports another blocker.

- 2026-06-02 INIT-0151-H:
  - Audited the companies/openings REST group:
    - `src/app/server/routes/companies.py` exposes company list/detail/update, intelligence snapshot, recrawl, openings/applications linkage, import, sync, intelligence build, and evidence harvest routes.
    - `src/app/server/routes/openings.py` exposes openings list/detail routes.
  - Decision: both groups are `auth-required`; no route in this slice is admin-only.
  - Protected both routers with router-level `Depends(get_current_user)` using the same pattern as previous INIT-0151 route groups.
  - Preserved INIT-0152/INIT-0153 boundaries: no tenant `user_id` isolation, admin role conversion, scoring changes, source discovery/crawling changes, CV generation changes, workflow internals, or CLI changes.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move companies and openings from deferred to auth-required while keeping WebSocket auth deferred.
  - Added/updated focused API tests:
    - companies route unauthenticated `401` and authenticated existing company list/detail/update/intelligence/recrawl/linkage behavior.
    - openings route unauthenticated `401` and authenticated existing opening list/detail/error behavior.
    - company enrichment/import routes use a real bearer token and preserve existing consent/error behavior.
  - Validation evidence:
    - `python -m unittest tests.test_server_companies` — OK, 15 tests.
    - `python -m unittest tests.test_companies_enrichment_api` — OK, 15 tests.
    - `python -m unittest tests.test_server_openings` — OK, 7 tests.
    - `python -m unittest discover tests -p "*compan*.py"` — OK, 454 tests, with existing stdout API error messages for `Company not found: 999`.
    - `python -m unittest discover tests -p "*opening*.py"` — RED on first local Windows run because subprocess tests isolated `APPDATA` and lost user-site package `bs4`; rerun with `PYTHONUSERBASE=(Join-Path $env:APPDATA 'Python')` was OK, 112 tests, with existing stdout API error messages for `Opening not found: 999`.
    - `python -m unittest tests.test_server_auth tests.test_auth_session tests.test_server_onboarding tests.test_server_dashboard_analytics` — OK, 51 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes tests docs tracking` — OK with CRLF warnings only.
  - INIT-0151 is not DONE. Remaining work includes sources/candidates, learning, onboarding, game REST, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-02 INIT-0151-I:
  - Audited the learning REST group in `src/app/server/routes/learning.py`:
    - `GET /api/v1/learning/feedback/summary`
    - `GET /api/v1/learning/feedback`
    - `POST /api/v1/learning/feedback`
  - Decision: learning is `auth-required`; no route in this slice is admin-only.
  - Protected the learning router with router-level `Depends(get_current_user)` using the same pattern as previous INIT-0151 route groups.
  - Preserved INIT-0152/INIT-0153 boundaries: no tenant `user_id` isolation, admin role conversion, learning aggregation/scoring changes, feedback attribution changes, source discovery/crawling changes, CV generation changes, workflow internals, or CLI changes.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move learning from deferred to auth-required while keeping WebSocket auth deferred.
  - Added/updated focused API tests:
    - learning feedback list route unauthenticated `401`.
    - learning feedback create route unauthenticated `401`.
    - authenticated existing feedback creation, listing, summary, error mapping, and WebSocket event behavior remains non-crashing.
  - Validation evidence:
    - `python -m unittest tests.test_server_learning` — OK, 8 tests.
    - `python -m unittest tests.test_learning_feedback` — OK, 8 tests.
    - `python -m unittest tests.test_learning_feedback_summary` — OK, 3 tests.
    - `python -m unittest discover tests -p "*learn*.py"` — OK, 19 tests.
    - `python -m unittest discover tests -p "*feedback*.py"` — OK, 32 tests.
    - `python -m unittest tests.test_server_auth tests.test_auth_session tests.test_server_onboarding tests.test_server_dashboard_analytics tests.test_server_companies tests.test_server_openings` — OK, 73 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes tests docs tracking` — OK with CRLF warnings only.
  - INIT-0151 is not DONE. Remaining work includes sources/candidates, onboarding, game REST, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-02 INIT-0151-J:
  - Audited the onboarding REST group in `src/app/server/routes/onboarding.py`:
    - `POST /api/v1/onboarding/step/{step}`
    - `GET /api/v1/onboarding/progress`
    - `PUT /api/v1/onboarding/complete`
  - Decision: onboarding is `auth-required`; no route in this slice is admin-only, and no onboarding endpoint appeared intentionally public for account bootstrap.
  - Protected the onboarding router with router-level `Depends(get_current_user)` using the same pattern as previous INIT-0151 route groups.
  - Preserved INIT-0152/INIT-0153 boundaries: no tenant `user_id` isolation, admin role conversion, onboarding parsing/reformulation/profile consolidation changes, profile/CV internals, source discovery/crawling changes, CV generation changes, workflow internals, or CLI changes.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move onboarding from deferred to auth-required while keeping WebSocket auth deferred.
  - Added/updated focused API tests:
    - onboarding progress route unauthenticated `401`.
    - onboarding step route unauthenticated `401`.
    - authenticated existing onboarding step/progress/complete/error behavior remains non-crashing.
  - Validation evidence:
    - `python -m unittest tests.test_server_onboarding` — OK, 7 tests.
    - `python -m unittest tests.test_onboarding_wizard` — OK, 37 tests.
    - `python -m unittest discover tests -p "*onboarding*.py"` — OK, 54 tests.
    - `python -m unittest tests.test_server_auth tests.test_auth_session` — OK, 37 tests.
    - `python -m unittest tests.test_server_profile tests.test_server_dashboard_analytics tests.test_server_companies tests.test_server_openings tests.test_server_learning` — OK, 50 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `tests.test_server_cv` — not present in this repository.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes tests docs tracking` — OK with CRLF warnings only.
  - INIT-0151 is not DONE. Remaining work includes sources/candidates, game REST, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-02 INIT-0151-K:
  - Audited the game REST group in `src/app/server/routes/game.py`:
    - `GET /api/v1/game/session`
    - `PUT /api/v1/game/session`
    - `GET /api/v1/game/consent`
    - `PUT /api/v1/game/consent`
    - `GET /api/v1/game/state`
    - `POST /api/v1/game/commands/scan`
    - `POST /api/v1/game/commands/qualify`
    - `POST /api/v1/game/commands/build-drafts`
    - `POST /api/v1/game/commands/pause`
    - `POST /api/v1/game/commands/resume`
  - Decision: game REST is `auth-required`; no route in this slice is admin-only or intentionally public.
  - Confirmed WebSocket routes live separately in `src/app/server/websocket/router.py` and were left deferred.
  - Protected the game REST router with router-level `Depends(get_current_user)` using the same pattern as previous INIT-0151 route groups.
  - Preserved INIT-0152/INIT-0153 boundaries: no tenant `user_id` isolation, admin role conversion, game mechanics/snapshot semantics, consent rules, workflow mapping, command handling, source discovery/crawling, CV generation, WebSocket auth, or CLI changes.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move game REST from deferred to auth-required while keeping WebSocket auth deferred.
  - Added/updated focused API tests:
    - game session read route unauthenticated `401`.
    - game state read route unauthenticated `401`.
    - game command route unauthenticated `401`.
    - authenticated existing game session, state, command, bridge contract, and WebSocket event-trigger behavior remains non-crashing.
  - Validation evidence:
    - `python -m unittest tests.test_server_game_session` — OK, 15 tests.
    - `python -m unittest tests.test_server_game_state` — OK, 20 tests.
    - `python -m unittest tests.test_server_game_commands` — OK, 21 tests.
    - `python -m unittest tests.test_game_bridge_contract tests.test_server_game_websocket` — OK, 35 tests.
    - `python -m unittest discover tests -p "*game*.py"` — OK, 91 tests.
    - `python -m unittest discover tests -p "*hud*.py"` — no HUD tests found; command returned `NO TESTS RAN`.
    - `python -m unittest tests.test_server_auth tests.test_auth_session tests.test_server_onboarding tests.test_server_learning tests.test_server_dashboard_analytics tests.test_server_companies tests.test_server_openings` — OK, 83 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes tests docs tracking` — OK with CRLF warnings only.
  - INIT-0151 is not DONE. Remaining work includes sources/candidates REST, WebSocket auth, and any route-specific public contract cleanup.

- 2026-06-02 INIT-0151-L:
  - Audited the non-admin sources/candidates REST group in `src/app/server/routes/sources.py`:
    - sources: `GET /api/v1/sources`, `GET /api/v1/sources/{source_id}`, `POST /api/v1/sources`, `PUT /api/v1/sources/{source_id}`, `PATCH /api/v1/sources/{source_id}/status`, `POST /api/v1/sources/{source_id}/crawl`, `PUT /api/v1/sources/{source_id}/planning`, `DELETE /api/v1/sources/{source_id}/planning`
    - candidates: `GET /api/v1/candidates`, `GET /api/v1/candidates/{candidate_id}`, `PATCH /api/v1/candidates/{candidate_id}/review`, `POST /api/v1/candidates/{candidate_id}/promote`, `POST /api/v1/candidates/bulk-promote`
  - Decision: sources and candidates are `auth-required`; no route in this slice appeared intentionally public.
  - Confirmed `src/app/server/routes/admin_sources.py` is separate, already uses router-level `Depends(require_admin)`, and was left unchanged.
  - Protected `sources_router` and `candidates_router` with router-level `Depends(get_current_user)` using the same pattern as previous INIT-0151 route groups.
  - Preserved INIT-0152/INIT-0153 boundaries: no tenant `user_id` isolation, admin role conversion, source discovery/crawl/parser/promotion/readiness/catalog business logic changes, consent gate changes, WebSocket auth, CV generation, workflow internals, or CLI changes.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to move sources and candidates from deferred to auth-required while keeping admin sources admin-required and WebSocket auth deferred.
  - Added/updated focused API tests:
    - sources list route unauthenticated `401`.
    - sources create route unauthenticated `401`.
    - candidates list route unauthenticated `401`.
    - candidate review route unauthenticated `401`.
    - authenticated existing sources/candidates read, mutation, crawl, planning, review, promote, and bulk-promote behavior remains non-crashing.
  - Validation evidence:
    - `python -m unittest tests.test_server_sources_candidates` — OK, 23 tests.
    - `python -m unittest tests.test_server_sources_candidates tests.test_server_admin_sources` — OK, 34 tests.
    - `python -m unittest discover tests -p "*source*.py"` — OK, 391 tests, with existing `ResourceWarning` messages for unclosed SQLite connections in discovered source suites.
    - `python -m unittest discover tests -p "*candidate*.py"` — OK, 147 tests.
    - `python -m unittest discover tests -p "*discovery*.py"` — OK, 170 tests.
    - `python -m unittest tests.test_server_auth tests.test_auth_session` — OK, 37 tests.
    - `python -m unittest tests.test_server_game_session tests.test_server_game_state tests.test_server_game_commands` — OK, 56 tests.
    - `python -m unittest tests.test_server_onboarding tests.test_server_learning tests.test_server_dashboard_analytics tests.test_server_companies tests.test_server_openings` — OK, 46 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes tests docs tracking` — OK with CRLF warnings only.
  - INIT-0151 REST route protection is ready for a final public/protected REST contract audit. Remaining work includes WebSocket auth and final route-specific public contract cleanup.

- 2026-06-02 INIT-0151-M:
  - Performed a final REST public/protected contract audit after all REST route groups were protected.
  - Audit methods:
    - static route scan of `APIRouter`, `include_router`, route decorators, `Depends(get_current_user)`, and `Depends(require_admin)` under `src/app/server/routes`.
    - dynamic FastAPI inspection via `create_app(root_dir=...)`, enumerating mounted `/api/v1` REST routes.
    - contract unittest coverage in `tests/test_rest_route_protection_contract.py`.
  - Public REST contract verified:
    - `GET /api/v1/health` remains public.
    - no auth bootstrap route is public in the current private-beta contract; `POST /api/v1/auth/sessions`, `POST /api/v1/auth/users`, and `GET /api/v1/auth/users` remain admin-required.
  - Auth-required REST groups verified by representative unauthenticated `401` coverage:
    - auth current user, profile, settings, GitHub, CV, applications, dashboard/analytics, companies, openings, sources, candidates, learning, onboarding, game REST, workflow, forms, and interview.
  - Admin-required REST groups verified by representative unauthenticated `401` and authenticated non-admin `403` coverage:
    - auth admin, admin reporting, admin sources.
  - No ambiguous `/api/v1` REST route was found in the final route-prefix audit.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to state REST route group protection is complete after INIT-0151-M and WebSocket auth remains deferred.
  - Validation evidence:
    - `python -m unittest tests.test_rest_route_protection_contract` — OK, 5 tests.
    - `python -m unittest tests.test_server_auth tests.test_auth_session` — OK, 37 tests.
    - `python -m unittest tests.test_server_profile tests.test_server_onboarding tests.test_server_learning tests.test_server_dashboard_analytics tests.test_server_companies tests.test_server_openings tests.test_server_sources_candidates` — OK, 80 tests, with existing `datetime.utcnow()` deprecation warnings.
    - `python -m unittest tests.test_server_game_session tests.test_server_game_state tests.test_server_game_commands tests.test_server_admin_sources tests.test_server_admin_reporting` — OK, 76 tests.
    - `python -m unittest discover tests -p "*auth*.py"` — OK, 37 tests.
    - `python -m unittest discover tests -p "*admin*.py"` — OK, 20 tests.
    - `python scripts/validate_tracking_governance.py` — OK.
    - `git diff --check -- src/app/server/routes tests docs tracking` — OK with CRLF warnings only.
  - INIT-0151 REST route protection is complete. Remaining INIT-0151 work is WebSocket auth.

- 2026-06-02 INIT-0151-N:
  - Audited WebSocket registration and found one FastAPI WebSocket endpoint:
    - `/ws`, declared in `src/app/server/websocket/router.py` and mounted directly in `src/app/server/app.py` with `app.include_router(websocket_router)`.
  - Before this slice, `/ws` accepted anonymous clients through `WebSocketManager.connect()` before any auth/session check.
  - Added shared auth token resolution in `src/app/auth/session.py` so WebSocket code can reuse the existing session-token validation path without importing `app.server.dependencies` or reintroducing an auth/server/routes import cycle.
  - Protected `/ws` by requiring a valid bearer token before accepting the WebSocket. Missing or invalid tokens now close the connection with WebSocket policy violation code `1008`.
  - Preserved authenticated WebSocket behavior and protocol messages for workflow, game, and learning subscribers.
  - Updated `docs/evolution/29_public_and_protected_rest_routes.md` to record `/ws` as auth-required and no longer deferred.
  - Added/updated focused tests:
    - `tests/test_server_websocket_auth.py` enumerates WebSocket routes, proves anonymous and invalid-token `/ws` connections are rejected with `1008`, and proves a real session token receives `connection.ready`.
    - `tests/test_server_websocket.py` now uses a real bearer token for existing authenticated WebSocket behavior.
  - Validation evidence:
    - `python -m unittest tests.test_server_websocket_auth tests.test_server_websocket` - OK, 11 tests.
    - `python -m unittest tests.test_server_game_websocket` - OK, 28 tests.
    - `python -m unittest tests.test_game_bridge_contract` - OK, 7 tests.
    - `python -m unittest tests.test_server_learning` - OK, 8 tests.
    - `python -m unittest tests.test_server_auth tests.test_auth_session` - OK, 37 tests.
    - `python scripts/validate_tracking_governance.py` - OK.
    - `git diff --check -- src tests docs tracking` - OK with CRLF warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` - OK, 2848 tests, 9 skipped, UI build and validation smoke check passed.
  - INIT-0151 route protection is complete. Follow-up hardening moves to INIT-0152 tenant isolation; WebSocket channel/user ownership remains separate INIT-0152 work.


## Prompt executable

```markdown
ITEM: INIT-0151-B - expand auth route coverage and repair auth dependency boundaries
BRANCH: dev
Continue INIT-0151 with a narrow auth/API boundary slice. Add route-registration tests for the remaining intended auth endpoints such as /api/v1/auth/sessions and /api/v1/auth/users. Repair any auth route dependency-injection bug exposed by those tests, including the current /auth/users list handler if it still references an undeclared DB connection. Keep the scope limited to auth route coverage and DB/auth dependency boundaries. Do not protect every sensitive route yet, do not touch CLI/scoring/source discovery/CV generation/live automation, and do not introduce fake fallback business data. Run the targeted unittest suite and tracking validation before updating this tracker.
```

```markdown
ITEM: INIT-0151-C - protect first sensitive API route group without broad hardening
BRANCH: dev
Continue INIT-0151 with the next minimal API security slice. Pick one sensitive route group with clear current-user or admin semantics, add the narrow auth dependency required for that group, and add focused unittest coverage for unauthenticated and authorized behavior. Do not attempt whole-API hardening, do not touch CLI/scoring/source discovery/CV generation/live automation, and do not change WebSocket auth yet unless the selected route group requires it. Run the targeted unittest suite and tracking validation before updating this tracker.
```

```markdown
ITEM: INIT-0151-D - protect CV, applications, and workflow API route group
BRANCH: dev
Continue INIT-0151 with the next minimal sensitive API route group. Protect CV profile/document routes, application routes, and workflow routes with the existing auth dependency model, preserving existing behavior for authenticated requests. Add focused unittest coverage for unauthenticated 401 responses and authenticated non-crashing behavior. Do not implement tenant isolation, WebSocket auth, CLI changes, scoring, source discovery, CV generation semantics, or live automation safety gates in this slice.
```

```markdown
ITEM: INIT-0151-E - protect remaining sensitive REST route group and document public routes
BRANCH: dev
Continue INIT-0151 with the next minimal API security slice. Inspect the remaining mounted REST route groups outside auth/profile/settings/github/CV/applications/workflow and protect only routes that expose candidate data, operational controls, admin/reporting state, credentials, or automation triggers. Preserve public health/UI routes explicitly. Do not implement WebSocket auth, tenant isolation, CLI changes, scoring, source discovery, CV generation semantics, or live automation safety gates in this slice. Add focused unittest coverage for unauthenticated refusal and authenticated non-crashing behavior, then run targeted unittest suites and tracking validation.
```

```markdown
ITEM: INIT-0151-F - protect deferred REST route group without WebSocket auth
BRANCH: dev
Continue INIT-0151 with one remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md. Choose the smallest coherent group, likely dashboard/analytics or sources/candidates/follow-up, and apply the existing auth/admin dependency model. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Add focused unittest coverage for unauthenticated refusal and authenticated/admin non-crashing behavior. Keep public health/UI routes accessible and update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-G - protect next deferred REST route group without WebSocket auth
BRANCH: dev
Continue INIT-0151 with one remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md. Choose the smallest coherent group, likely dashboard/analytics or companies/openings, and apply the existing auth/admin dependency model. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Add focused unittest coverage for unauthenticated refusal and authenticated/admin non-crashing behavior. Keep public health/UI routes accessible and update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-H - protect companies and openings REST routes without WebSocket auth
BRANCH: dev
Continue INIT-0151 with one remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md. Protect companies and openings REST routes with the existing auth/admin dependency model, keeping simple read routes auth-required and using admin-required only for clearly operator-only mutation or crawl/intelligence actions. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Add focused unittest coverage for unauthenticated refusal and authenticated/admin non-crashing behavior. Update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-I - protect next deferred REST route group without WebSocket auth
BRANCH: dev
Continue INIT-0151 with one remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md, likely learning or onboarding depending on observed test risk. Apply the existing auth/admin dependency model with focused unittest coverage for unauthenticated refusal and authenticated non-crashing behavior. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-J - protect next deferred REST route group without WebSocket auth
BRANCH: dev
Continue INIT-0151 with one remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md, likely onboarding if learning passed cleanly, otherwise sources/candidates depending on observed test risk. Apply the existing auth/admin dependency model with focused unittest coverage for unauthenticated refusal and authenticated non-crashing behavior. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-K - protect next deferred REST route group without WebSocket auth
BRANCH: dev
Continue INIT-0151 with one remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md, likely game REST if onboarding passed cleanly, or sources/candidates if the team wants to finish high-risk API data surfaces first. Apply the existing auth/admin dependency model with focused unittest coverage for unauthenticated refusal and authenticated/admin non-crashing behavior. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-L - protect sources/candidates REST routes without WebSocket auth
BRANCH: dev
Continue INIT-0151 with the remaining deferred REST group from docs/evolution/29_public_and_protected_rest_routes.md. Protect sources and candidates REST routes with the existing auth/admin dependency model, keeping reads auth-required and using admin-required only for clearly operator-only mutations/promotions. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Add focused unittest coverage for unauthenticated refusal and authenticated/admin non-crashing behavior. Update the public/protected route document plus tracker evidence.
```

```markdown
ITEM: INIT-0151-M - verify public/protected REST contract after route protection
BRANCH: dev
Continue INIT-0151 with a final REST-only audit slice. Enumerate all REST routes mounted through `src/app/server/routes`, compare the mounted surface against `docs/evolution/29_public_and_protected_rest_routes.md`, and add or adjust minimal unittest coverage only where the documented public/auth/admin contract is missing evidence. Do not treat WebSocket auth, tenant isolation, live automation safety gates, CLI, scoring, source discovery internals, CV generation internals, demo UI, tracking_viewer, tools/data, or PDFs. Keep WebSocket auth explicitly deferred to a separate slice.
```

```markdown
ITEM: INIT-0151-N - protect WebSocket connections with authenticated session/token validation
BRANCH: dev
Continue INIT-0151 with a WebSocket-only auth slice. Protect WebSocket connections using the existing session/token model without changing REST route protection, tenant isolation, business logic, source discovery, CV generation, workflow internals, live automation safety gates, CLI, demo UI, tracking_viewer, tools/data, or PDFs. Add focused unittest coverage for unauthenticated WebSocket rejection and authenticated WebSocket connection/subscription behavior. Keep the change minimal and do not broaden into tenant isolation.
```
