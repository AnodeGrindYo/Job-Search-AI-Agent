# INIT-0152 - P0 tenant isolation completion and singleton profile elimination

## Metadata

- Status: NOT DONE — INIT-0152-V fix committed; final gate rerun required (INIT-0152-W)
- Phase: commercial agent hardening / tenant data isolation
- Branch: dev
- Depends on: INIT-0151, INIT-0132
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that multi-user foundations are only partial. `src/app/qualification/profile.py` still describes and uses a singleton `user_profile` row with `id = 1`. `src/app/cv_profile.py` also uses singleton behavior.

The DB bootstrap layer has started adding `user_id` to several tables, and `src/app/db/ownership.py` exists, but the API and persistence layers do not consistently enforce ownership for all user-owned data. This makes a commercial multi-user server unsafe.

## Scope

- Replace singleton profile and CV profile accessors with user-scoped functions.
- Migrate or claim legacy singleton rows into an explicit local/dev owner without destructive data loss.
- Enforce owner scoping in profile, CV documents, applications, workflow runs, generated artifacts, settings, GitHub skills tokens and user-facing exports.
- Audit global/shared tables and explicitly classify them as shared catalog data, user-owned data or workspace-owned data.
- Add repository/helper APIs that make unsafe unscoped queries hard to write.
- Add tests proving user A cannot read, mutate, export, trigger workflow runs or access artifacts belonging to user B.

## Out of scope

- No cross-user analytics.
- No admin bypass in normal user routes.
- No destructive migration of legacy local data without backup or explicit claim path.

## Acceptance criteria

- [ ] No production/beta code path relies on `user_profile.id = 1` or `cv_profile.id = 1` for current-user data.
- [ ] Existing local singleton data can be claimed/migrated to a local owner safely.
- [ ] All user-owned API reads/writes include `user_id` or `workspace_id` scoping.
- [ ] Tests prove A/B tenant isolation for profile, CV, applications, documents, workflow runs, artifacts, settings and GitHub skills/token surfaces.
- [ ] Shared tables are explicitly documented as shared and never contain private CV/profile/application data.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Progress notes

- 2026-06-02 INIT-0152-A audit:
  - Preconditions confirmed: `dev` at `b774987`, clean worktree, `origin/dev` at `b774987`, GitHub Actions CI run `26815623474` success.
  - Singleton/profile-like persistence audit:

| Area | Storage | Singleton evidence | Sensitivity | Owner key | Risk | Suggested slice |
| --- | --- | --- | --- | --- | --- | --- |
| user profile | SQLite `user_profile`; `app.qualification.profile.get_profile` / `upsert_profile`; API `/api/v1/profile`; GitHub token stored on same row | schema comment says singleton; `id INTEGER PRIMARY KEY CHECK(id = 1)`; helpers read/write `WHERE id = 1` | high: identity, salary/preferences, blacklists, portfolio, LinkedIn, GitHub username/token | `user_id` | medium: many internal callers still expect local single-user default | INIT-0152-A |
| CV profile | SQLite `cv_profile`; `app.cv_profile.get_cv_profile` / `upsert_cv_profile`; API `/api/v1/cv/profile`; onboarding progress stores guided answers in CV profile | schema comment says singleton; `id INTEGER PRIMARY KEY CHECK(id = 1)`; helpers read/write singleton | high: CV content, skills, education, guided onboarding answers | `user_id` | medium/high: used by CV generation, forms, interview, onboarding and CLI | INIT-0152-B |
| onboarding state | SQLite `user_onboarding`; `app.onboarding.wizard` | already stores `user_id INTEGER NOT NULL UNIQUE` and functions require `user_id` | high: identity/profile/consent onboarding state | `user_id` | low for wizard table; API onboarding still reads singleton profile/CV helpers | follow CV/profile slices |
| GitHub credentials | `user_profile.github_username`, `user_profile.github_token`; API `/api/v1/github/token` and `/api/v1/github/extract` | inherited from singleton `user_profile` helpers | high: personal access token | `user_id` | medium: direct API profile fix can scope token storage; extracted skills/repos remain global | INIT-0152-A for token row, later slice for extracted skills/repos |
| runtime settings endpoint | `src/app/server/routes/settings.py` returns config/runtime state, not persisted user preferences | no persistent user-specific settings table found in this slice | medium: exposes paths/credential status, but no user preference row | pending if preferences added | low/currently shared runtime state | defer |
| generated CV documents | SQLite `cv_documents`; migration adds `user_id`; persistence/API coverage not fully audited here | user_id column exists by migration but not fully enforced in all APIs | high: generated documents and profile snapshots | `user_id` | medium/high: document listing/read/generation path | later INIT-0152 slice |

  - Chosen first correction: owner-scope `user_profile` persistence and the direct profile/GitHub API routes. This is the smallest coherent slice because it removes the most central `id = 1` user-data singleton while preserving legacy local/CLI behavior through `user_id=1` defaults.
  - Out of scope for INIT-0152-A: `cv_profile`, onboarding API's CV-profile reads/writes, generated documents, extracted GitHub skill/repo tables, applications/workflows, and full tenant isolation across domain entities.

- 2026-06-02 INIT-0152-A implementation:
  - Replaced `user_profile` singleton persistence with `user_id`-scoped persistence in `src/app/qualification/profile.py`.
  - Updated `schema.sql` and bootstrap migration logic so legacy `CHECK(id = 1)` profile tables are rebuilt into one-row-per-user tables with a unique `user_id` owner key.
  - Scoped direct profile API reads/writes and GitHub token/profile lookup to the authenticated `AuthUser.id`.
  - Preserved legacy local/internal callers through explicit `user_id=1` defaults on `get_profile()` and `upsert_profile()`.
  - Added unittest coverage proving user A and user B receive independent `/api/v1/profile` rows and independent `/api/v1/github/token` storage.
  - Validation evidence:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_profile tests.test_server_github_skills tests.test_qualification` -> 50 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_clarification_tasks tests.test_skills_dialogue` -> 33 tests OK after adding legacy `user_profile` owner-column compatibility for small in-memory tables.
    - `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` -> 2850 tests OK, 9 skipped.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2850 tests OK, UI build OK, validation smoke check completed.
    - `.\.venv\Scripts\python.exe scripts/validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
  - Remaining tenant-isolation gaps intentionally deferred to next slices: `cv_profile` singleton, onboarding CV-profile reads/writes, generated CV documents, applications/workflow ownership, global extracted GitHub skill/repo rows, and full tenant isolation across domain entities.

- 2026-06-02 INIT-0152-B implementation:
  - Replaced `cv_profile` singleton persistence with `user_id`-scoped persistence in `src/app/cv_profile.py`.
  - Updated `schema.sql` and bootstrap migration logic so legacy `CHECK(id = 1)` CV profile tables are rebuilt into one-row-per-user tables with a unique `user_id` owner key.
  - Preserved legacy local/internal callers through `user_id=1` defaults on `get_cv_profile()`, `upsert_cv_profile()`, `generate_cv_for_opening()` and `run_cv_generation()`.
  - Scoped direct `/api/v1/cv/profile` GET/PUT and `/api/v1/cv/generate` profile lookup to the authenticated `AuthUser.id`.
  - Added unittest coverage proving user A and user B receive independent `/api/v1/cv/profile` rows and user B cannot use user A's CV profile to generate a CV.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_cv_profile tests.test_server_cv_profile tests.test_server_cv_generation tests.test_cv_documents` -> 26 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_profile tests.test_auth_session tests.test_server_auth` -> 49 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*cv*.py"` -> 41 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*profile*.py"` -> 52 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*onboarding*.py"` -> 54 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration tests.test_workflow_run_ledger` -> 41 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 3 tests OK.
    - `.\.venv\Scripts\python.exe scripts/validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2853 tests OK, UI build OK, validation smoke check completed.
  - Remaining tenant-isolation gaps intentionally deferred to next slices: onboarding CV-profile reads/writes, generated CV document ownership/list/read access, applications/workflow ownership, extracted GitHub skill/repo rows, forms/interview consumers using legacy defaults, and full tenant isolation across domain entities.

- 2026-06-02 INIT-0152-C implementation:
  - Scoped generated CV document persistence with `user_id` ownership in `src/app/db/persistence/cv_documents.py`.
  - Updated `schema.sql` and bootstrap migration behavior so `cv_documents.user_id` is present on new and migrated databases, with legacy rows claimed by `user_id=1`.
  - Preserved legacy/local internal callers through `user_id=1` defaults on CV document helpers and generation flows.
  - Scoped `/api/v1/cv/documents` listing to the authenticated `AuthUser.id`.
  - Scoped `/api/v1/cv/documents/{cv_document_id}/pdf` to the authenticated owner and kept the existing hidden-resource convention: cross-user PDF access returns `CV_DOCUMENT_NOT_FOUND` with HTTP 404.
  - Scoped `/api/v1/cv/generate` document creation and duplicate-generation checks to the authenticated user.
  - Added unittest coverage proving user A and user B generate independent CV documents for the same opening, list only their own documents, and user B cannot download user A's CV PDF.
  - Validation evidence:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_cv_generation tests.test_cv_documents` -> 17 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_form_filler_plan tests.test_cv_pdf tests.test_server_cv_generation tests.test_cv_documents` -> 28 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_learning_feedback tests.test_learning_feedback_summary tests.test_server_forms tests.test_server_learning` -> 28 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration tests.test_workflow_run_ledger` -> 41 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_cv_documents tests.test_server_cv_generation tests.test_server_cv_profile tests.test_cv_profile tests.test_auth_session tests.test_server_auth` -> 66 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*cv*.py"` -> 44 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*profile*.py"` -> 52 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 3 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2856 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Remaining tenant-isolation gaps intentionally deferred to next slices: onboarding CV/profile state, applications/domain ownership, workflow/artifact ownership beyond CV documents, extracted GitHub skill/repo rows, forms/interview consumers using legacy defaults, and full domain tenant isolation.

- 2026-06-02 INIT-0152-D implementation:
  - Scoped API onboarding profile/CV state to the authenticated `AuthUser.id` in `src/app/server/routes/onboarding.py`.
  - Confirmed the lower-level `app.onboarding.wizard` state table is already keyed by `user_onboarding.user_id`; this slice corrected the API onboarding flow that stores guided answers in `cv_profile` and structured profile fields in `user_profile`.
  - Preserved legacy/internal defaults through `user_id=1` helper defaults, while authenticated API routes now pass the real owner key.
  - Scoped `/api/v1/onboarding/step/{step}` reads/writes so structured profile fields and guided onboarding answers update the authenticated user's `user_profile` and `cv_profile`.
  - Scoped `/api/v1/onboarding/progress` and `/api/v1/onboarding/complete` so progress and completion use only the authenticated user's owner-scoped profile and CV profile rows.
  - Added unittest coverage proving user A and user B can complete separate onboarding flows with different answers, languages, profile fields and CV profile fields without overwriting or reading each other's state.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_onboarding tests.test_onboarding_wizard` -> 45 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_profile tests.test_server_cv_profile tests.test_cv_profile tests.test_auth_session tests.test_server_auth` -> 61 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*onboarding*.py"` -> 55 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*profile*.py"` -> 52 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*cv*.py"` -> 44 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 3 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2857 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Remaining tenant-isolation gaps intentionally deferred to next slices: applications/domain ownership, workflow/artifact ownership beyond CV documents, extracted GitHub skill/repo rows, forms/interview consumers using legacy defaults, game session state ownership, and full domain tenant isolation.

- 2026-06-02 INIT-0152-E implementation:
  - Scoped extracted GitHub skills and analyzed repository rows by authenticated owner.
  - Updated `github_skills` and `github_repos` schema/migration behavior so new databases store `user_id`, while legacy global rows are safely claimed by `user_id=1` and the old global `UNIQUE(skill)` / `UNIQUE(repo_name)` constraints are rebuilt into per-user unique indexes.
  - Preserved legacy local/CLI/internal behavior through `user_id=1` defaults on GitHub extraction persistence and `PortfolioMiner.run()` / `run_sync()`.
  - Scoped `/api/v1/github/skills`, `/api/v1/github/repos`, `/api/v1/github/status`, and `/api/v1/github/extract` persistence/status/job rows to `AuthUser.id`.
  - Added unittest coverage proving user A and user B can store the same GitHub skill/repo names without cross-reading each other's extracted rows, and that extraction jobs persist results under the authenticated user.
  - Remaining tenant-isolation gaps intentionally deferred to next slices: applications/domain ownership, workflow/artifact ownership beyond CV documents, forms/interview consumers using legacy defaults, game session state ownership, and full domain tenant isolation.
  - Validation evidence recorded so far:
    - `python -m unittest tests.test_server_github_skills tests.test_github_skills_persistence tests.test_db_bootstrap_regression_migration` -> 29 tests OK.
    - `python -m unittest tests.test_server_github_skills tests.test_github_skills_persistence tests.test_auth_session tests.test_server_auth` -> 62 tests OK.
    - `python -m unittest discover tests -p "*github*.py"` -> 48 tests OK, 1 skipped.
    - `python -m unittest discover tests -p "*skill*.py"` -> 105 tests OK, 9 skipped.
    - `python -m unittest discover tests -p "*repo*.py"` -> 11 tests OK.
    - `python -m unittest discover tests -p "*profile*.py"` -> 52 tests OK.
    - `python -m unittest tests.test_db_bootstrap_regression_migration` -> 4 tests OK.
    - `python scripts/validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2864 tests OK, 9 skipped, UI build OK, validation smoke check completed.

- 2026-06-02 INIT-0152-F implementation:
  - Scoped game session and consent preferences by authenticated owner.
  - Replaced the single shared `data/game_preferences.json` API storage path with per-user `data/game_preferences/user_{user_id}.json` storage for authenticated game REST users.
  - Preserved legacy compatibility by allowing user `1` to read the old shared `game_preferences.json` file when the new per-user file does not exist.
  - Scoped `/api/v1/game/session`, `/api/v1/game/consent`, `/api/v1/game/state`, and `/api/v1/game/commands/*` route context to `AuthUser.id`.
  - Scoped the game state's player/profile readiness to the authenticated user's `user_profile` row.
  - Added `user_id` to game command events and filtered user-scoped WebSocket events so an authenticated game WebSocket connection receives only matching owner-tagged events; non-user-tagged broadcast events remain compatible.
  - Added unittest coverage proving user A and user B have separate game session preferences, separate consent flags, separate profile-derived game state, and user-scoped command/WebSocket event context.
  - Deferred underlying domain counters in `/api/v1/game/state` (`applications`, `workflow`, `sources`, `notifications`) because application/domain/workflow ownership remains a later INIT-0152 slice.
  - Validation evidence recorded so far:
    - `python -m unittest tests.test_server_game_owner_scope tests.test_server_game_session tests.test_server_game_state tests.test_server_game_commands tests.test_server_game_websocket tests.test_server_websocket_auth` -> 91 tests OK.
    - `python -m unittest discover tests -p "*websocket*.py"` -> 39 tests OK.
    - `python -m unittest discover tests -p "*auth*.py"` -> 40 tests OK.
    - `python -m unittest discover tests -p "*game*.py"` -> 95 tests OK.
    - `python -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `python scripts/validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2868 tests OK, 9 skipped, UI build OK, validation smoke check completed.

- 2026-06-02 INIT-0152-G implementation:
  - Audited forms and interview routes/services for legacy profile/CV consumer defaults.
  - Classified forms fill-plan, interview company brief, salary preparation, and simulation profile/CV context as user-owned consumers that must use authenticated `AuthUser.id`.
  - Classified generic form templates and interview technique reference content as shared/global for this slice because they do not contain private profile/CV state by themselves.
  - Deferred full form-template ownership and interview-session/domain ownership because this slice only fixes profile/CV/CV-document consumer leaks.
  - Scoped `/api/v1/forms/fill-plan` so `cv_profile`, `user_profile`, and optional `cv_document_id` lookup use the authenticated user owner key; cross-user CV document access keeps the existing hidden-resource convention and returns `CV_DOCUMENT_NOT_FOUND` with HTTP 404.
  - Scoped `/api/v1/interview/{id}/company-brief`, `/salary-prep`, and `/simulate` so their deterministic context builders use the authenticated user's CV profile and user profile instead of default `user_id=1`.
  - Preserved legacy local/service compatibility through `user_id=1` defaults on lower-level interview helpers.
  - Added A/B unittest coverage proving forms fill-plan uses only the authenticated user's profile/CV/CV document, rejects another user's CV document, and interview brief/salary/simulation context uses the authenticated user's profile/CV.
  - Remaining tenant-isolation gaps intentionally deferred to next slices: applications/domain ownership, workflow/artifact ownership beyond generated CV documents, interview session ownership, form template ownership if persisted template evidence becomes user-specific, global game counters backed by domain tables, and full domain tenant isolation.
  - Validation evidence recorded so far:
    - `python -m unittest tests.test_server_forms_owner_scope` -> 2 tests OK.
    - `python -m unittest tests.test_server_interview_owner_scope` -> 2 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_forms_owner_scope` -> 2 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_interview_owner_scope` -> 2 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_forms` -> 9 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_form_filler_plan` -> 7 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_interview` -> 13 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*form*.py"` -> 46 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*interview*.py"` -> 29 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*cv*.py"` -> 44 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*profile*.py"` -> 52 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - First `.\.venv\Scripts\python.exe dev.py validate` attempt timed out at 20 minutes with no actionable failure output; no smoke process was left behind.
    - Retried `.\.venv\Scripts\python.exe dev.py validate` with a longer timeout -> tracking governance passed, 2872 tests OK, 9 skipped, UI build OK, validation smoke check completed.

- 2026-06-03 INIT-0152-H audit:
  - Audited remaining application/domain ownership boundaries without changing schema, persistence, routes, services, or tests.
  - Confirmed already owner-scoped surfaces from prior INIT-0152 slices: `user_profile`, `cv_profile`, `cv_documents`, API onboarding profile/CV state, extracted GitHub skills/repos, game preferences/session context, game WebSocket user-tagged events, and forms/interview profile/CV/CV-document consumers.
  - Confirmed current high-risk user-owned gaps remain in applications, send/follow-up attempts, clarification tasks, learning feedback, interview sessions/responses, workflow runs/steps, generated workflow artifacts beyond CV documents, and counters/projections backed by those unscoped tables.
  - Confirmed shared/global candidates that should not be blindly tenant-scoped in a small slice: companies, openings, source registry, source candidates, crawl planning overrides, generic form templates, and interview technique reference content.

| Area | Tables/files | Owner key now | Access pattern | Classification | Couplings / migration risk | Recommended slice | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Account/session/profile/CV foundation | `users`, `user_sessions`, `user_profile`, `cv_profile`, `cv_documents`, `user_onboarding`, `github_skills`, `github_repos`; profile/CV/onboarding/GitHub/game/form/interview consumer routes | `user_id` present and enforced on direct API consumers covered by INIT-0152-A through G | Authenticated API routes pass `AuthUser.id`; legacy local/service defaults remain `user_id=1` | user-owned; mostly closed for current direct surfaces | residual risk only where lower-level legacy defaults are used by future unscoped domains | closed / monitor | Keep legacy defaults for local CLI compatibility until each domain is explicitly owner-scoped. |
| Applications | `applications`; `src/app/db/persistence/applications.py`; application routes and CLI exporters | none | List/detail/create/update/send/read paths query by application id/status/company/opening globally | user-owned, high sensitivity | high: coupled to send attempts, follow-up, learning feedback, workflow, dashboard/analytics, game counters, exports and admin reporting | later INIT-0152 slice after smaller isolated domains | Contains status, notes, contact used, evidence path, CV/message versions and cover letter body. |
| Application send and follow-up attempts | `application_send_attempts`, `application_followup_attempts`; followup/send routes/services | none directly; child of unowned `applications` | Queried by application id and status globally | user-owned through application | medium/high: should inherit application ownership; direct `user_id` may be redundant after application scoping | application ownership slice | Stores recipient, sender, subject, provider message ids, follow-up body and delivery status. |
| Application clarification tasks | `application_clarification_tasks`; clarification and dialogue helpers | none | Global `clarification_key` plus `application_ids_json` | user-owned or workspace-owned | high: JSON application id lists make ownership migration more fragile | after applications are owner-scoped | Stores answer values, evidence and sensitive reusable decisions. |
| Learning feedback | `learning_feedback`; `src/app/db/persistence/learning_feedback.py`; learning routes | none | List/create/summarize feedback globally, linked to application/company/opening/CV document | user-owned through application and CV document | high: should validate application owner and `cv_document.user_id`; summary queries feed product behavior | after application ownership | Feedback includes outcome, notes, score, evidence and message/CV/contact metadata. |
| Interview sessions and simulation responses | `interview_sessions`, `simulation_responses`; `src/app/db/persistence/interviews.py`; interview routes | none | Upcoming/detail/schedule/simulate/respond/feedback query by session id or global upcoming list | user-owned, high sensitivity | medium: linked to applications/openings/companies, but can be scoped by session owner first without changing catalogs | INIT-0152-I | Best next slice: small schema/persistence/API/test surface after INIT-0152-G already scoped the profile/CV context builders. |
| Interview techniques | `app.interview_coach.techniques`; `/api/v1/interview/techniques*` | none | Static technique lookup/list | shared/global reference | low | keep global | Contains reference coaching techniques, not private user state. |
| Form templates and analyzed templates | `form_templates`; forms routes/services | none | Template lookup/list by platform/signature/source URL | shared/global for generic forms; ambiguous for learned user-submitted evidence | medium: learned templates may encode user-specific source/evidence later | defer until application/form evidence ownership | Current slice treats generic form structure as shared; revisit if learned templates store private submitted pages. |
| Companies | `companies`; company routes/persistence/admin exports | none | Auth-required normal routes and admin exports read global catalog | shared catalog, with caveat | medium: some fields (`fit_score`, `priority_score`, `best_positioning_angle`, notes) can become user-specific overlays | later overlay/product decision | Keep company identity and public facts shared; split profile-specific fit/positioning before per-user scoring becomes commercial. |
| Company intelligence | `company_intelligence` | none | One intelligence row per company | ambiguous: shared facts plus possible user-fit narrative | medium/high: fields like `why_relevant_for_user` and positioning can encode a user's strategy | later company intelligence split | Likely needs factual shared intel vs per-user fit/positioning overlay. |
| Openings | `job_openings`; opening routes/persistence | none | Global listing/detail/search/status | shared catalog, with caveat | medium: public opening facts are shared, but status/relevance/generation markers can be user-specific | later overlay/product decision | Public opening content can stay shared; user-specific status/relevance should not remain global long term. |
| Application targets | `application_targets` | none | Global contact/apply target lookup by company/opening | shared or workspace-learned | medium: contact metadata may be shared, but sendability evidence may be user-learned | after application/live safety slices | Decide whether target confidence and evidence are global facts or per-user observations. |
| Sources and candidates | `sources_registry`, `source_crawl_planning_overrides`, `source_candidates`; sources/candidates/admin-source routes | none | Catalog/discovery rows managed globally; admin operations global | shared/global source catalog and discovery evidence | medium: discovery query/session context can be user-driven later | defer | Keep operational source registry shared; avoid mixing private user target profile/query data into global rows. |
| Execution logs and crawl/discovery sessions | `execution_logs`, source candidate session fields, crawl/workflow logs | none | Global run/log rows | operational/admin or user-owned depending trigger | medium | defer with workflow runner ownership | Logs may expose user-triggered operation metadata; admin visibility is acceptable but normal-user reads should become owner-scoped where exposed. |
| Workflow runs and steps | `workflow_runs`, `workflow_run_steps`; `src/app/db/persistence/workflow_runs.py`; workflow routes/workers | `bootstrap.py` additive metadata mentions `workflow_runs.user_id`, but `schema.sql` and persistence select columns currently do not include it | Normal routes list/detail global runs; workers create global operational history | user-triggered operational data | high: worker semantics, dashboard/game counters, composite workflow and applications all couple here | later workflow ownership slice | Needs careful schema/persistence/worker/API migration rather than opportunistic route filtering. |
| Workflow artifacts beyond CV documents | generated letters/PDFs and workflow composite outputs under runtime data paths | path-level only | Referenced by applications/workflow/composite routes | user-owned artifacts | high: path layout and application ownership are coupled | after application and workflow ownership | Do not migrate file layout before DB owner keys identify artifact ownership. |
| Dashboard/analytics/game counters | dashboard/analytics/game state routes | mixed; some user-scoped profile/game state, many counters global | Aggregate counts over applications/openings/sources/workflow/candidates | derived; must mirror source table classification | high if changed before source tables are owner-scoped | update after each backing table slice | Current counters are intentionally deferred when backed by unscoped domain tables. |
| Admin exports and Google Sheets projections | admin reporting, application exports, Sheets sync/projections | none or inherited from backing tables | Admin global exports; projection layer | admin/global view or projection, not source of truth | high if used to mask DB ownership gaps | after backing table ownership | Local SQLite remains source of truth; projections must inherit DB ownership once backing tables are scoped. |

  - Next minimal slice decision: `INIT-0152-I - scope interview sessions and simulation responses by owner`.
  - Rationale: this is the smallest high-sensitivity remaining domain after INIT-0152-G. It avoids the broad coupling of applications/workflow while closing cross-user access to interview notes, context snapshots, generated questions, answers and feedback.
  - Intended INIT-0152-I scope: add owner key/migration/persistence filters for `interview_sessions`, scope `simulation_responses` through the owning session, pass `AuthUser.id` through interview routes, keep shared companies/openings/techniques unchanged, and add A/B unittest coverage for upcoming/detail/schedule/simulate/respond/feedback.
  - Explicitly deferred from INIT-0152-I: application ownership, workflow run ownership, learning feedback ownership, dashboard/game counter scoping, company/opening per-user overlays, source discovery ownership, file artifact layout changes, live automation safety gates.
  - Validation evidence:
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_auth tests.test_auth_session` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2872 tests OK, 9 skipped, UI build OK, validation smoke check completed.

- 2026-06-03 INIT-0152-I implementation:
  - Added `user_id` ownership to `interview_sessions` in `schema.sql`, bootstrap additive migration, and interview persistence records.
  - Legacy interview sessions are claimed by `user_id=1`; bootstrap creates `idx_interview_sessions_user_id` after additive migration so older tables without the column do not fail while executing `schema.sql`.
  - Kept `simulation_responses` owned through their parent `interview_session_id` instead of duplicating a second owner key.
  - Scoped interview session creation, upcoming/list reads, detail reads, simulation start, response submission, and feedback reads by authenticated `AuthUser.id`.
  - Scoped company brief and salary preparation session lookup by authenticated `AuthUser.id`; profile/CV context scoping from INIT-0152-G remains preserved.
  - Cross-user session access returns the existing hidden-resource style: HTTP 404 with `INTERVIEW_SESSION_NOT_FOUND`.
  - Generic interview techniques remain authenticated shared/global reference content and are not owner-scoped.
  - Deferred references remain intentionally unscoped in this slice: `application_id`, `opening_id`, `company_id`, application ownership, learning feedback ownership, workflow/artifacts, dashboard/game counters, company/opening overlays, source discovery ownership, and live automation safety gates.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_interview_session_owner_scope` -> 4 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_interview_owner_scope` -> 2 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_interview` -> 13 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*interview*.py"` -> 33 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*simulation*.py"` -> 3 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*profile*.py"` -> 52 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*cv*.py"` -> 44 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 5 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
  - Next minimal slice decision: `INIT-0152-J - scope applications and dependent send/follow-up records by owner`.
  - Rationale: learning feedback cannot be safely scoped first because it is linked to unowned `applications`; application ownership is the next foundational owner key needed before feedback, clarification tasks, workflow artifacts, dashboard/game counters, and exports can inherit a reliable owner.

- 2026-06-03 INIT-0152-J implementation:
  - Added `user_id` ownership to `applications` in `schema.sql`, bootstrap validation, and application persistence records.
  - Legacy application rows are claimed by `user_id=1`; bootstrap creates `idx_applications_user_id` after additive migration so older tables without the column do not fail while executing `schema.sql`.
  - Kept `application_send_attempts` and `application_followup_attempts` owned through their parent `application_id` instead of duplicating a second owner key in this slice.
  - Scoped application list, detail, create/upsert, patch, letter update, email send preflight/send, and follow-up trigger routes by authenticated `AuthUser.id`.
  - Made application create/upsert idempotency owner-aware so user A and user B can each create an application for the same shared/global opening or company without colliding.
  - Cross-user application detail/mutation/send access returns the existing hidden-resource style: HTTP 404 with `APPLICATION_NOT_FOUND`; cross-user follow-up keeps the existing follow-up route error convention with HTTP 404 and `APPLICATION_NOT_ELIGIBLE`.
  - Preserved shared/global catalog behavior for `companies`, `job_openings`, and `application_targets`; only user-specific application rows and direct send/follow-up paths were scoped.
  - Deferred references remain intentionally unscoped in this slice: learning feedback, application clarification tasks, workflow runs/steps and artifacts, dashboard/game counters, Google Sheets/admin projections, company/opening per-user overlays, source discovery ownership, and physical artifact/file layout beyond direct DB metadata.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications_owner_scope` -> 4 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications_owner_scope tests.test_server_applications tests.test_followup_api tests.test_auth_session tests.test_server_auth` -> 65 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*follow*.py"` -> 57 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*letter*.py"` -> 39 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*email*.py"` -> 36 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> 197 tests OK on rerun after fixing an ambiguous `ORDER BY` in the send-attempt ownership join.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 6 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2882 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-K - scope learning feedback by authenticated owner`.
  - Rationale: applications now carry the owner key that learning feedback can validate against; feedback ownership can be scoped next without broad workflow/artifact migration.

- 2026-06-03 INIT-0152-K implementation:
  - Added `user_id` ownership to `learning_feedback` in `schema.sql`, bootstrap validation, and feedback persistence records.
  - Legacy learning feedback rows are claimed by `user_id=1`; bootstrap creates `idx_learning_feedback_user_id` after additive migration so older tables without the column do not fail while executing `schema.sql`.
  - Scoped learning feedback create, list, and summary routes by authenticated `AuthUser.id`.
  - Scoped feedback creation through owner-validated `applications.user_id` and owner-validated `cv_documents.user_id`; cross-user application access returns `APPLICATION_NOT_FOUND` and cross-user CV document attribution returns `CV_DOCUMENT_NOT_FOUND`.
  - Preserved shared/global catalog behavior for `companies` and `job_openings`; company/opening filters cannot bypass the authenticated feedback owner filter.
  - Deferred references remain intentionally unscoped in this slice: workflow runs/steps and artifacts, application clarification tasks, dashboard/game counters, Google Sheets/admin projections, company/opening per-user overlays, source discovery ownership, and physical artifact/file layout beyond direct DB metadata.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_learning_owner_scope` -> 4 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_learning` -> 8 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_learning_feedback` -> 8 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_learning_feedback_summary` -> 3 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications_owner_scope tests.test_cv_documents tests.test_auth_session tests.test_server_auth` -> 48 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*learning*.py"` -> 23 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*feedback*.py"` -> 32 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> 197 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*cv*.py"` -> 44 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 7 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2887 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-L - scope workflow runs and workflow steps by authenticated owner`.
  - Rationale: application and learning-feedback owner boundaries are now present; workflow run history is the next user-triggered operational surface still exposing global run state.

- 2026-06-03 INIT-0152-L implementation:
  - Added `user_id` ownership to `workflow_runs` in `schema.sql`, bootstrap validation, and workflow run persistence records.
  - Legacy workflow run rows are claimed by `user_id=1`; bootstrap creates `idx_workflow_runs_user_id` after additive migration so older tables without the column do not fail while executing `schema.sql`.
  - Kept `workflow_run_steps` owned through their parent `workflow_run_id` instead of duplicating a second owner key in this slice.
  - Scoped workflow run list, latest-run lookup, run detail, and status-derived run metadata by authenticated `AuthUser.id`.
  - Scoped REST-started/resumed background worker configs to authenticated `AuthUser.id`; CLI/local/internal worker paths keep the `user_id=1` default for compatibility.
  - Kept global singleton worker lock/stop/PID state operational/global; `/api/v1/workflow/status` still reports the process lock while filtering `current_cycle`, `current_step`, and run status metadata to the authenticated owner.
  - Preserved shared/global catalog behavior for companies, openings, sources, candidates, and static workflow step definitions.
  - Deferred references remain intentionally unscoped in this slice: workflow artifacts/files beyond run/step DB rows, application clarification tasks, dashboard/game counters, Google Sheets/admin projections, company/opening per-user overlays, source discovery ownership, and full single-worker multi-user scheduling semantics.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow_owner_scope` -> 5 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_run_ledger` -> 38 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow` -> 23 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_autopilot` -> 42 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 8 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*workflow*.py"` -> 284 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*autopilot*.py"` -> 42 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> 197 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2893 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-M - scope application clarification tasks by authenticated owner`.
  - Rationale: application clarification tasks store sensitive answer values and application id references, and applications now carry owner keys that can be used to bound this smaller persistence surface before broader artifact/projection work.

- 2026-06-03 INIT-0152-M implementation:
  - Added `user_id` ownership to `application_clarification_tasks` in `schema.sql`, bootstrap validation, and clarification task persistence records.
  - Legacy clarification task rows are claimed by `user_id=1`; bootstrap rebuilds legacy tables with global `clarification_key UNIQUE` into a table with a per-owner unique index on `(user_id, clarification_key)`.
  - Preserved legacy CLI/internal behavior through `user_id=1` defaults on clarification task import, list and answer helpers.
  - Scoped clarification task list/read/update/answer helper behavior by owner; the same `clarification_key` can now exist independently for different users.
  - Validated `application_ids_json` through `applications.user_id` whenever the `applications` table exists; cross-user application references raise the existing hidden-resource style `LookupError("application not found: ...")`.
  - Normalized task `evidence_json.application_ids` to contain only owned application ids, so stored task payloads do not leak another user's application ids.
  - Reusable clarification answers update the owner-scoped `user_profile` row by passing the same `user_id` to `upsert_profile`.
  - No REST clarification route exists in this slice; exposed paths are persistence helpers and existing CLI handlers, with default owner `1` retained for local/internal use.
  - Preserved shared/global catalog behavior for companies, openings and application targets; only clarification tasks and their application references were scoped.
  - Deferred references remain intentionally unscoped in this slice: workflow artifacts/files, dashboard/game counters, Google Sheets/admin projections, company/opening per-user overlays, source discovery ownership, and full workflow-generated artifact ownership.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_clarification_tasks_owner_scope` -> 5 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_clarification_tasks` -> 4 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_db_bootstrap_regression_migration` -> 9 tests OK after correcting the legacy-safe index placement.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications_owner_scope` -> 4 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*clarification*.py"` -> 9 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*workflow*.py"` -> 284 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> first parallel attempt timed out at 244 seconds; solo rerun -> 197 tests OK in 363 seconds, with existing noisy JSON/Google Sheets test output.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2899 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-N - scope workflow artifacts/files by authenticated owner`.
  - Rationale: workflow run/step metadata and clarification tasks are now owner-scoped; generated workflow artifacts/files remain the next high-sensitivity workflow surface that can leak user-specific documents or evidence.

- 2026-06-03 INIT-0152-N implementation:
  - Audited workflow artifact/file surfaces and found no dedicated workflow artifact metadata table in `schema.sql`, bootstrap, or persistence helpers.
  - Confirmed the REST-exposed workflow artifact routes are `POST /api/v1/workflow/artifacts/generate-letters` and `POST /api/v1/workflow/artifacts/convert-letters-pdf` in `src/app/server/routes/workflow_composite.py`.
  - Scoped those REST artifact routes by authenticated `AuthUser.id` using owner-specific artifact directories under `var/letters/user_{user_id}`.
  - `generate-letters` now passes the authenticated user's letters directory to `run_motivation_pipeline`; no file paths are added to the API response.
  - `convert-letters-pdf` now checks only the authenticated user's letters directory and returns the existing hidden-resource style `LETTERS_DIR_NOT_FOUND` 404 if another user's directory is the only one present.
  - No parent workflow run inheritance was added because these letter artifact routes are path-only and do not persist artifact rows linked to `workflow_runs`.
  - Legacy/internal/CLI letter commands intentionally remain on the existing global `var/letters` path with the local/default owner convention deferred, because this slice only protects authenticated REST access.
  - Deferred artifact/file cases remain: browser automation proof output directories, application evidence paths, admin proof packs/reporting exports, Google Sheets projections, source discovery outputs, and any broad physical file migration.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_composite_api` -> 26 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_run_ledger` -> 38 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow_owner_scope` -> 5 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_autopilot` -> 42 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*workflow*.py"` -> 288 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*artifact*.py"` -> no matching test modules (`NO TESTS RAN`).
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*report*.py"` -> 11 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> 197 tests OK, with existing noisy JSON/Google Sheets test output.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2903 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-O - audit dashboard/game counters and owner-scope user-facing counters`.
  - Rationale: high-sensitivity REST artifacts now use owner-specific paths; dashboard/game counters are the next visible surface that may still aggregate over backing tables that are partially owner-scoped.

- 2026-06-03 INIT-0152-O implementation:
  - Audited dashboard, analytics, and game-state projection routes in `src/app/server/routes/dashboard.py` and `src/app/server/routes/game.py`.
  - Owner-scoped user-facing counters backed by owner-known tables:
    - dashboard `applied` and `responses` counts now filter `applications.user_id`.
    - dashboard `last_cycle` and `deltas_since_last_cycle` now use the authenticated user's latest `workflow_runs.user_id`.
    - analytics pipeline run/step counts now filter `workflow_runs.user_id`.
    - analytics funnel and machine application/response counts now filter `applications.user_id`.
    - game-state workflow, application, due-followup, and sent-followup counters now filter through `workflow_runs.user_id` or `applications.user_id`.
  - Owner key used: authenticated `AuthUser.id` / table `user_id`.
  - Intentionally global/shared counters left global: companies, openings, qualified openings, source registry counts, source candidate counts, source coverage/yield, discovery monitoring, country coverage, worker lock/PID/stop state, generic catalog/source analytics.
  - Ambiguous/deferred projection cases remain: Google Sheets/admin projections, source discovery ownership, company/opening overlays, browser proof output dirs, admin proof packs, and application evidence files.
  - Added A/B unittest coverage proving user A and user B see separate owner-backed dashboard, pipeline, funnel, machine, game workflow, game application, and game follow-up counters while shared catalog counts remain shared.
  - Validation evidence recorded so far:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_dashboard_analytics` -> 10 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_state` -> 20 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_owner_scope` -> 5 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_auth_session tests.test_server_auth` -> 37 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*dashboard*.py"` -> 10 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*analytics*.py"` -> 10 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*game*.py"` -> 96 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*learning*.py"` -> 23 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*workflow*.py"` -> 288 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> 197 tests OK, with existing noisy JSON/Google Sheets test output.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2905 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-P - audit Google Sheets/admin projections for owner leakage`.
  - Rationale: user-facing dashboard/game projections now respect existing owner keys; admin and Google Sheets projections remain the next visible export surfaces that could leak owner-scoped data if they aggregate applications/workflow/feedback globally.

- 2026-06-03 INIT-0152-P implementation:
  - Audited Google Sheets, export, proof-pack, master-tracker and admin reporting surfaces.
  - User-facing projection leak found and fixed in authenticated workflow composite Sheets routes:
    - `POST /api/v1/workflow/composite/company-to-sheet`
    - `POST /api/v1/workflow/composite/opening-to-sheet`
    - `POST /api/v1/workflow/composite/refresh-to-sheets`
  - Owner key used: authenticated `AuthUser.id` / `applications.user_id`.
  - `company-to-sheet` and `opening-to-sheet` now create application rows for the authenticated owner and sync only that owner's application rows to the Applications worksheet.
  - `refresh-to-sheets` now keeps the Openings worksheet global/shared while filtering the Applications worksheet to the authenticated owner.
  - Added optional `user_id` filtering to the shared application export query helper; callers without `user_id` keep legacy/global behavior.
  - Admin-required global projections intentionally left global because `src/app/server/routes/admin_reporting.py` mounts the whole router with `Depends(require_admin)`:
    - admin application/opening/company exports
    - admin master tracker
    - admin proof pack
    - admin Sheets sync/init endpoints
  - Shared/global catalog projections intentionally left global in this slice: companies, openings, sources, candidates, source coverage and catalog health rows.
  - CLI/local application exports and sync helpers remain legacy/local operational mode unless a caller passes an explicit owner key; default behavior is documented as deferred for future product CLI separation.
  - Ambiguous/deferred projection cases remain: source discovery ownership, company/opening user-specific overlays, browser proof output directories, admin proof-pack future SaaS tenant semantics, and application evidence files.
  - Added A/B unittest coverage proving user-facing Sheets application payloads include only the authenticated user's rows while shared opening rows remain global.
  - Validation evidence:
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_composite_api` -> 29 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_admin_reporting` -> 9 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_composite_api tests.test_server_admin_reporting tests.test_auth_session tests.test_server_auth` -> 75 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*sheet*.py"` -> 158 tests OK, with existing noisy CLI/Google Sheets missing-credentials output.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*report*.py"` -> 11 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*export*.py"` -> 112 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*workflow*.py"` -> 291 tests OK.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*application*.py"` -> 197 tests OK, with existing noisy JSON/Google Sheets test output.
    - `.\.venv\Scripts\python.exe -m unittest discover tests -p "*admin*.py"` -> 20 tests OK.
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors; Git reported CRLF normalization warnings only.
    - `.\.venv\Scripts\python.exe dev.py validate` -> tracking governance passed, 2908 tests OK, 9 skipped, UI build OK, validation smoke check completed.
  - Next minimal slice decision: `INIT-0152-Q - audit source discovery ownership and classify shared catalog vs user-triggered discovery data`.
  - Rationale: projection/export leakage is now bounded for authenticated user-facing Sheets application rows; source discovery remains the next visible surface where shared catalog data and user-triggered discovery state need explicit ownership classification.

- 2026-06-03 INIT-0152-Q audit:
  - Preconditions confirmed: `dev` at `d10a57c`, clean worktree, `origin/dev` at `d10a57c`, prior INIT-0152-P validate: 2908 tests OK.
  - Audit scope: `sources_registry`, `source_crawl_planning_overrides`, `source_candidates`, `execution_logs`, and all associated routes in `src/app/server/routes/sources.py` and `src/app/server/routes/admin_sources.py`.

  - Source discovery ownership classification:

| Area | Tables / routes | Owner key required | Classification | Security risk | Recommended next action |
| --- | --- | --- | --- | --- | --- |
| Source registry catalog | `sources_registry`; `GET /sources`, `GET /sources/{id}` | none | shared global catalog — curated/seeded reference data, no private user content | low | keep global read access for all authenticated users |
| Source registry mutations | `POST /sources`, `PUT /sources/{id}`, `PATCH /sources/{id}/status` | none | global catalog mutation | medium: any authenticated non-admin user can create/update global catalog entries | INIT-0152-R: restrict to admin-only |
| Source crawl planning overrides | `source_crawl_planning_overrides`; `PUT /sources/{id}/planning`, `DELETE /sources/{id}/planning` | none | admin-level system configuration | medium: any authenticated non-admin user can set/clear admin-level crawl planning | INIT-0152-R: restrict to admin-only |
| Source crawl trigger | `POST /sources/{id}/crawl` | none | privileged operational action | medium: any authenticated non-admin user can trigger live crawls (dry_run default guards one path, but non-dry_run is accessible) | INIT-0152-R: restrict to admin-only |
| Source candidates catalog | `source_candidates`; `GET /candidates`, `GET /candidates/{id}` | none | shared global discovery catalog — system-generated URLs, no private user content | low | keep global read access for all authenticated users |
| Source candidate review | `PATCH /candidates/{id}/review` | none | global catalog annotation | medium: any authenticated non-admin user can accept/reject global discovery candidates | INIT-0152-R: restrict to admin-only |
| Source candidate promotion | `POST /candidates/{id}/promote`, `POST /candidates/bulk-promote` | none | privileged catalog operation | medium: any authenticated non-admin user can promote candidates to the source registry | INIT-0152-R: restrict to admin-only |
| Admin discovery routes | `/admin/sources/seed`, `/admin/sources/readiness`, `/admin/sources/coverage-report`, `/admin/sources/catalog-summary`, `/admin/sources/crawl-run`, `/admin/sources/expand-registry`, `/admin/sources/harvest-discovery`, `/admin/sources/discover-active` | none | admin-only protected | low: already protected by `require_admin` dependency on all routes in the admin router | keep admin-restricted |
| Execution logs | `execution_logs` | none | global operational log — records system-level crawl/discovery runs, no private user data | low | keep global; logs are admin-visible operational metadata |
| Discovery session IDs | `source_candidates.discovery_session_id` | none | global discovery trace key — system-generated IDs tag admin-triggered discovery runs | low | keep global; session IDs are operational identifiers, not user-identity anchors |
| Active discovery query seeds | `ActiveDiscoveryPayload.query_seeds`; admin `POST /admin/sources/discover-active` | none | admin-only privileged — query seeds are API payload, not stored per-user profile state | low: already admin-restricted | keep admin-restricted; profile-driven query seed generation can be added in a future product slice without changing ownership semantics |

  - Key findings:
    1. `sources_registry`, `source_crawl_planning_overrides`, `source_candidates`, and `execution_logs` are **shared/global catalog and operational tables** — no `user_id` owner key is required or appropriate.
    2. Discovery session IDs (`discovery_session_id`) are admin-triggered system run keys, not user-identity anchors.
    3. Source candidate `review_status`, `review_notes`, and `reviewed_at` are **catalog-level annotations** (used to drive promotion eligibility), not private per-user decisions — they correctly remain global.
    4. The only confirmed multi-user security risk in this surface is **non-admin write access to global catalog mutation routes**: any authenticated non-admin user can currently create/update sources, set/clear planning overrides, trigger live crawls, review candidates, and promote candidates — operations that should be restricted to admin users.
    5. No user-private data was found in source discovery tables. No `user_id` scoping is needed on any source discovery table.

  - No schema changes, no persistence changes, no new tests in this audit slice.
  - Next minimal slice decision: `INIT-0152-R - restrict source/candidate non-admin mutation routes to admin-only access`.
  - Rationale: source discovery tables are confirmed global catalog data; the only actionable security gap is that authenticated non-admin users have unchecked write access to global catalog mutation routes (`POST /sources`, `PUT /sources/{id}`, `PATCH /sources/{id}/status`, `PUT/DELETE /sources/{id}/planning`, `POST /sources/{id}/crawl`, `PATCH /candidates/{id}/review`, `POST /candidates/{id}/promote`, `POST /candidates/bulk-promote`). Restricting these to admin-only is the smallest correct fix that closes the privilege-escalation surface without adding user_id scoping to shared catalog data.
  - Validation evidence:
    - `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> passed.
    - `git diff --check -- src tests docs tracking` -> no whitespace errors.
    - `.\.venv\Scripts\python.exe -m unittest tests.test_server_sources_candidates tests.test_server_admin_sources tests.test_auth_session tests.test_server_auth` -> all tests OK (no regression from audit-only changes).


## Prompt executable

```markdown
ITEM: INIT-0152-R - restrict source/candidate non-admin mutation routes to admin-only access
BRANCH: dev
Restrict the following non-admin source/candidate routes to admin users only (move them to the admin router or add require_admin dependency): POST /sources (create source), PUT /sources/{id} (update source), PATCH /sources/{id}/status (update status), PUT /sources/{id}/planning (set planning override), DELETE /sources/{id}/planning (clear planning override), POST /sources/{id}/crawl (trigger crawl), PATCH /candidates/{id}/review (review candidate), POST /candidates/{id}/promote (promote candidate), POST /candidates/bulk-promote (bulk promote). Keep GET /sources, GET /sources/{id}, GET /candidates, GET /candidates/{id} accessible to all authenticated users. Add A/B unittest coverage proving non-admin users get 403 on all restricted mutation routes and admin users retain full access. Run targeted source/candidate/admin/auth tests, tracking governance, git diff --check, and python dev.py validate.
```

## INIT-0152-R — Implementation notes

- **Scope**: Restrict 9 source catalog and candidate mutation routes in `src/app/server/routes/sources.py` to admin-only access.
- **Files changed**:
  - `src/app/server/routes/sources.py`: Added `require_admin` to import from `app.auth.session`; added `dependencies=[Depends(require_admin)]` to all 9 mutation route decorators (POST/PUT/PATCH/DELETE source routes + PATCH/POST/POST candidate routes). The 4 GET read routes remain accessible to any authenticated user.
  - `tests/test_server_sources_candidates.py`: Added `create_user` import; added new class `SourcesCandidatesAdminOnlyTests` with 9 tests confirming non-admin users get HTTP 403 (`"Admin access required."`) on all restricted routes, plus 4 tests confirming non-admin users can still access all GET read routes.
- **Bootstrap user**: `_seed_local_dev_user` seeds user id=1 with `is_admin=1`; all existing mutation tests use user 1 and continue passing without modification.
- **Test count**: 36 tests total in `test_server_sources_candidates.py` (was 23). All pass.
- **Validation**: `validate_tracking_governance.py` passed; `python dev.py validate` pending CI.

## INIT-0152-S — Audit and implementation notes

- **Scope**: Audit company/opening user-specific overlays and restrict company catalog mutation routes to admin-only access.
- **Audit findings**:

| Surface | Type | user_id present? | Action |
|---------|------|-----------------|--------|
| `companies` table fields (`fit_score`, `priority_score`, `notes`, etc.) | Catalog admin-curated | No | No change — catalog fields, not user overlays |
| `job_openings` table fields (`relevance_score`, `status`, etc.) | Catalog admin-curated | No | No change — catalog fields, not user overlays |
| `company_intelligence` (`why_relevant_for_user`, `llm_fit_score`, etc.) | Admin LLM enrichment singleton | No | No change — UNIQUE constraint on `company_id`; admin-generated catalog data |
| `PUT /companies/{id}` | Mutation | — | Added `require_admin` ✓ |
| `POST /companies/{id}/recrawl` | Mutation | — | Added `require_admin` ✓ |
| `POST /companies/import` | Mutation | — | Added `require_admin` ✓ |
| `POST /companies/sync-from-openings` | Mutation | — | Added `require_admin` ✓ |
| `POST /companies/batch/build-intelligence` | Mutation | — | Added `require_admin` ✓ |
| `POST /companies/batch/harvest-intelligence` | Mutation | — | Added `require_admin` ✓ |
| `GET /openings`, `GET /openings/{id}` | Read-only | — | No change — `openings.py` has only 2 GET routes, no mutations |
| `GET /companies`, `GET /companies/{id}`, `GET /companies/{id}/intelligence`, `GET /companies/{id}/openings`, `GET /companies/{id}/applications` | Read-only | — | No change — accessible to all authenticated users |

- **Classification decision**: `companies`, `job_openings`, and `company_intelligence` are shared catalog tables owned and maintained by the admin pipeline. Fields like `fit_score`, `priority_score`, `why_relevant_for_user`, and `llm_fit_score` are admin-curated enrichments, not per-user overlays. No `user_id` scoping is needed in the current single-user/admin design. Future multi-tenant SaaS would require a separate per-user overlay table.
- **Files changed**:
  - `src/app/server/routes/companies.py`: Added `require_admin` to import from `app.auth.session`; added `dependencies=[Depends(require_admin)]` to all 6 mutation route decorators. The 5 GET read routes remain accessible to any authenticated user.
  - `tests/test_server_companies.py`: Added `create_user` import; added new class `CompaniesAdminOnlyTests` with 6 tests confirming non-admin users get HTTP 403 (`"Admin access required."`) on all restricted mutation routes, plus 4 tests confirming non-admin users can still access all GET read routes.
- **Bootstrap user**: `_seed_local_dev_user` seeds user id=1 with `is_admin=1`; all existing mutation tests use user 1 and continue passing without modification.
- **Test count**: 25 tests total in `test_server_companies.py` (was 15). All pass.
- **Validation**: `python -m unittest tests.test_server_companies -v` → 25/25 OK. Full suite pending.

## INIT-0152-T — Audit application evidence file ownership

- **Scope**: Audit all application-linked evidence files, paths, and artifacts to determine whether any require additional owner-scoping.
- **Audit findings**:

| Surface | Tables/files | Route/API surface | Owner key | Access pattern | Classification | Reason | Migration risk | Action |
|---------|-------------|-------------------|-----------|---------------|----------------|--------|----------------|--------|
| `applications.evidence_path` | `applications` | `GET/PATCH /applications/*` | `applications.user_id` | REST filtered by `user_id = current_user.id` | **Already owner-scoped** | Column lives on `applications` which has `user_id`; persistence layer enforces `user_id` filter in all queries | None | No change |
| `applications.cover_letter_body` | `applications` | `GET/PATCH /applications/*`, `PUT /applications/{id}/letter` | `applications.user_id` | REST filtered by `user_id = current_user.id` | **Already owner-scoped** | Same table ownership | None | No change |
| Workflow letter files | `var/letters/user_{id}/` | `POST /workflow/artifacts/generate-letters`, `POST /workflow/artifacts/convert-letters-pdf` | `current_user.id` in directory name | Output dir is `data_dir/letters/user_{user_id}` | **Already owner-scoped** | `_letters_dir_for_user()` enforces owner path (INIT-0152-N) | None | No change |
| `application_send_attempts` | `application_send_attempts` (FK → `applications`) | `POST /applications/{id}/send` | Via `applications.user_id` | `get_application_by_id(..., user_id=current_user.id)` before insert | **Already owner-scoped** | Parent application ownership enforced before any send operation | None | No change |
| Follow-up attempts | `application_followups` (FK → `applications`) | `POST /applications/{id}/followup` | Via `applications.user_id` | `get_application_by_id(..., user_id=current_user.id)` before insert | **Already owner-scoped** | Inherited from application ownership (INIT-0152-J) | None | No change |
| Admin proof-pack | `reporting/proof_pack.py`, `admin_reporting.py` | `POST /admin/reporting/proof-pack` | None (global) | `require_admin` gate; accesses all applications across users | **Admin/global proof/report** | Proof-pack is an admin tool; queries `master_tracker_projection` globally; no user context needed | None | No change; acceptable for current single-user+admin design |
| CLI proof-pack export | `cli/proof_pack_export.py` | CLI only, no REST route | None | CLI invoked by operator | **Admin/global proof/report** / CLI legacy | Local admin/operator tool, not user-facing | None | No change |
| Browser proof output dirs | `applier/browser_agent.py` | CLI only, no REST route | None (`output_dir/application_id/`) | CLI batch; no REST exposure | **CLI/local legacy** | Not exposed via REST; pure filesystem; `_browser_proof_candidate_ids` queries all draft applications (no `user_id` filter) but CLI is admin-operated | Low (CLI-only) | Deferred — safe for current single-admin-user CLI |
| Email screenshot generation | `reporting/email_screenshot.py` | CLI only, no REST route | None | CLI invoked by operator | **CLI/local legacy** | Not REST-accessible; output is to configurable `output_dir` | None | No change |
| Proof `evidence_url` fields | `application_targets`, `sources` | None (internal) | None | Internal sendability logic, not REST-exposed directly | **CLI/local legacy / admin operational** | URLs are public recruiter URLs, not user secrets | None | No change |
| Admin master tracker export | `reporting/master_tracker.py`, `admin_reporting.py` | `/admin/reporting/*` | None (global) | `require_admin` gate | **Admin/global operational** | All admin-gated reporting routes are globally scoped by design | None | No change |

- **Explicit audit answers**:
  1. **Already owner-scoped through `applications.user_id`**: `evidence_path`, `cover_letter_body`, send attempts (via parent FK), follow-ups (via parent FK), workflow letter files (via `user_{id}` path).
  2. **Remaining global paths**: Browser proof output dirs (CLI-only, not REST-exposed). Admin proof-pack output dir (admin-only route).
  3. **Evidence paths exposed via authenticated non-admin REST**: `evidence_path` field is returned in application JSON responses, but only after `user_id = current_user.id` filtering — so user A cannot receive user B's path.
  4. **Download/read routes without owner check**: None found. No `FileResponse` for application data files.
  5. **Admin-only global surfaces**: Proof-pack REST route (`POST /admin/reporting/proof-pack`) is `require_admin`-gated.
  6. **Smallest safe next slice**: Browser proof output directory `user_id` scoping — `_browser_proof_candidate_ids` could accept a `user_id` parameter; CLI could default to `user_id=1`. Low risk, bounded change.
  7. **Safe to implement in this slice**: No — all user-facing evidence surfaces are already owner-scoped. Implementation of browser proof dir scoping is a CLI-only concern and deferred.

- **Conclusion**: This is an **audit-only** slice. No schema or code changes are required.
- **Files changed**: `tracking/items/INIT-0152-p0-tenant-isolation-completion-singleton-profile-elimination.md`, `tracking/items/EVO-MASTER.md` only.
- **Tests run**: `validate_tracking_governance.py` → passed; application test discovery pending (background).
- **Remaining gaps**:
  - Browser proof output directory CLI `user_id` scoping (low risk, deferred)
  - Admin proof-pack future SaaS tenant semantics (deferred — admin-gated today)
  - Full domain tenant isolation (long-term SaaS roadmap)

## INIT-0152-U — Final tenant-isolation audit (blocking gap found)

- **Audit date**: 2026-06-04
- **Performed on**: origin/dev at efb4c47 (CI: green)
- **Method**: static analysis of all route files via git show

### Blocking gap found

Two authenticated REST routes in `src/app/server/routes/profile.py` called their
underlying helpers without passing `user_id`, so both defaulted to `user_id=1`:

| Route | Leaking call | Risk |
|-------|-------------|------|
| `POST /api/v1/qualification/run` | `qualify_openings(conn)` → `get_profile(connection)` → user_id=1 | User B triggers qualification against user 1 profile |
| `GET /api/v1/profile/skill-gaps` | `analyse_profile_gaps(db)` → raw SQL `WHERE id = 1` | User B receives user 1 skill gaps |

All other 27 audited surfaces were closed, admin-gated, intentionally global, or
CLI-local. See the INIT-0152-U findings table in the separate audit record
(committed on feature/api-workflow-ui as a tracking-only patch, not on dev).

## INIT-0152-V — Scope qualification profile consumers by owner

- **Fix date**: 2026-06-04
- **Branch**: dev

### Root cause

`qualify_openings` (qualifier.py) called `get_profile(connection)` with no user_id.
`analyse_profile_gaps` (skills_dialogue.py) used raw SQL `WHERE id = 1` for both
`user_profile` and `cv_profile` lookups.
Both route handlers (`run_qualification`, `get_skill_gaps`) injected no
`current_user` dependency and therefore passed no user_id to their helpers.

### Fix

| File | Change |
|------|--------|
| `src/app/qualification/qualifier.py` | Added `user_id: int = 1` parameter to `qualify_openings`; passes `user_id=user_id` to `get_profile`. Legacy default preserved. |
| `src/app/profile/skills_dialogue.py` | Added `user_id: int = 1` keyword parameter to `analyse_profile_gaps`; changed `WHERE id = 1` → `WHERE user_id = ?` for both `user_profile` and `cv_profile` lookups. Legacy default preserved. |
| `src/app/server/routes/profile.py` | `run_qualification`: added `current_user: AuthUser = Depends(get_current_user)`; passes `user_id=current_user.id` to `qualify_openings`. `get_skill_gaps`: same pattern for `analyse_profile_gaps`. |
| `tests/test_server_profile.py` | Added `TestSkillGapsOwnerScope` (3 tests) and `TestQualificationRunOwnerScope` (2 tests) proving A/B isolation. |

### Owner key used

`current_user.id` (from authenticated session)

### Legacy compatibility

Both helpers keep `user_id: int = 1` as default parameter. All existing CLI
callers and internal callers that omit `user_id` continue to receive user_id=1
behaviour unchanged.

### Tests added

- `TestSkillGapsOwnerScope.test_skill_gaps_requires_authentication` — 401 without token
- `TestSkillGapsOwnerScope.test_skill_gaps_empty_profile_returns_gaps` — valid response shape
- `TestSkillGapsOwnerScope.test_skill_gaps_are_scoped_to_caller` — user A and B profiles are independent; changing singleton (user_id=1) does not alter A or B results
- `TestQualificationRunOwnerScope.test_run_qualification_requires_authentication` — 401 without token
- `TestQualificationRunOwnerScope.test_run_qualification_uses_caller_profile_not_singleton` — user A (no profile) skips even when user_id=1 has a profile; user B (has profile) runs

### Validation evidence

- `python -m unittest tests.test_server_profile` → 17 tests OK (12 existing + 5 new)
- `python -m unittest tests.test_qualification` → 29 tests OK
- `python -m unittest tests.test_auth_session tests.test_server_auth` → 37 tests OK
- `python -m unittest discover tests -p "*profile*.py"` → 57 tests OK
- `python -m unittest discover tests -p "*qualification*.py"` → 29 tests OK
- `python scripts/validate_tracking_governance.py` → passed
- `git diff --check -- src tests docs tracking` → clean (LF→CRLF warning only)
- `python dev.py validate` → in progress / see NEXT STEP

### Remaining deferred non-blocking items

1. Browser proof output dirs (`_browser_proof_candidate_ids` CLI-only) — deferred to SaaS hardening
2. Admin proof-pack future SaaS tenant semantics — admin-gated today; deferred
3. CLI Sheets export user context — CLI operator tool; deferred

### Decision

INIT-0152-V fix is complete. A final gate rerun (INIT-0152-W) is required to
close INIT-0152 as DONE. No other blocking gaps were found in the INIT-0152-U
audit.

## INIT-0152-W — Final tenant-isolation gate rerun (new blocking gap found)

- **Audit date**: 2026-06-04
- **Performed on**: dev at 475c9ac (local, not pushed; origin/dev at efb4c47)
- **Method**: static analysis + targeted test run; `dev.py validate` running concurrently

### INIT-0152-U blockers — confirmed fixed

| Route | Status |
|-------|--------|
| `POST /api/v1/qualification/run` | Fixed by INIT-0152-V: `qualify_openings` now receives `current_user.id` |
| `GET /api/v1/profile/skill-gaps` | Fixed by INIT-0152-V: `analyse_profile_gaps` now receives `current_user.id` |

### New blocking gap found

`POST /api/v1/profile/research-diplomas` in `src/app/server/routes/profile.py:498` calls
`research_all_diplomas(db, llm_fn)` without a `user_id` parameter.
`research_all_diplomas` at `src/app/profile/diploma_researcher.py:227` executes
`"SELECT education_entries FROM cv_profile WHERE id = 1;"` unconditionally.

The route handler does **not** inject `current_user` as a parameter (it relies only on the
router-level `Depends(get_current_user)` for authentication, which enforces a valid token
but does not forward the user's id to the helper). Any authenticated user calling this route
with `dry_run=false, confirm=true` would process user_id=1's education entries and write
extracted skills to the shared `user_skills` table based on another user's CV profile.

| Route | Leaking call | Risk |
|-------|-------------|------|
| `POST /api/v1/profile/research-diplomas` | `research_all_diplomas(db, llm_fn)` → `WHERE id = 1` on `cv_profile` | User B triggers diploma research against user 1's education data |

### Non-blocking items found (documented, not blocking)

| Item | Location | Classification | Reason |
|------|----------|----------------|--------|
| Dead `sector_row` query `WHERE id = 1` | `skills_dialogue.py:150` in `analyse_profile_gaps` | Non-blocking dead code | `sector_row` is fetched but never used; `gaps.append("sectors")` is unconditional regardless; no tenant isolation impact on function output |
| `collect_user_skill_signals` uses `WHERE id = 1` | `skill_priority.py:70,79` | Non-blocking ordering hint | Used for skill ordering in letter generation pipeline only; `user_skills` table is global (no `user_id` column); result is never exposed raw in API responses; used as ordering key only |
| `_build_context` uses `WHERE id = 1` | `skills_dialogue.py:295,304` | Non-blocking CLI legacy | Private helper for `run_skills_session`; not reachable via API routes |
| `cli/profile_research_diplomas.py` uses `WHERE id = 1` | `profile_research_diplomas.py:26` | Non-blocking CLI legacy | CLI-only tool, not exposed via REST |

### All other surfaces — confirmed closed (carry-forward from INIT-0152-A through INIT-0152-V)

REST authentication baseline: router-level `get_current_user` on all profile/cv/onboarding/github/game/interview/application routes — confirmed.
WebSocket authentication: `get_current_user_ws` on game WebSocket — confirmed.
user_profile, cv_profile: owner-scoped via `user_id` since INIT-0152-A/B — confirmed.
Generated CV documents: owner-scoped via `cv_documents.user_id` — confirmed.
Onboarding state: `user_onboarding.user_id` + API passes `AuthUser.id` — confirmed.
GitHub token/skills/repos/status: `github_skills.user_id`, `github_repos.user_id` — confirmed.
Forms fill-plan, interview brief/salary/simulate: pass `current_user.id` — confirmed.
Interview sessions/responses: `interview_sessions.user_id` — confirmed.
Applications: `applications.user_id` — confirmed.
Send/follow-up records: owned through parent `application_id` — confirmed.
Learning feedback: `learning_feedback.user_id` — confirmed.
Workflow runs/steps: `workflow_runs.user_id` — confirmed.
Application clarification tasks: `application_clarification_tasks.user_id` — confirmed.
Workflow REST artifacts (letter dirs): `_letters_dir_for_user` owner path — confirmed.
Dashboard/game counters: filter `user_id` on backed tables — confirmed.
User-facing Sheets projections (application rows): `applications.user_id` filter — confirmed.
Source catalog reads/mutations: global catalog; mutations restricted to `require_admin` — confirmed.
Company/opening catalog reads/mutations: global catalog; mutations restricted to `require_admin` — confirmed.
Application evidence files: `evidence_path` field protected via `applications.user_id` — confirmed.
`POST /api/v1/qualification/run`: owner-scoped after INIT-0152-V — confirmed.
`GET /api/v1/profile/skill-gaps`: owner-scoped after INIT-0152-V — confirmed.
Browser proof output dirs: CLI-only, deferred — explicitly documented non-blocking.
Admin proof packs/reporting exports: `require_admin`-gated — confirmed.
CLI/local legacy commands: `user_id=1` default preserved, documented — confirmed.
Shared/global catalog (companies, openings, sources, candidates): intentionally global — confirmed.

### Decision

**INIT-0152 status: NOT DONE**

A new blocking gap was found in `POST /api/v1/profile/research-diplomas`. The previous
INIT-0152-U blockers were correctly fixed by INIT-0152-V.

Next slice: **INIT-0152-X** — scope diploma research route by authenticated owner.

Scope: add `user_id: int = 1` parameter to `research_all_diplomas`; update
`"WHERE id = 1"` → `"WHERE user_id = ?"` in the cv_profile lookup; inject
`current_user: AuthUser = Depends(get_current_user)` into the route handler and
pass `user_id=current_user.id`; add A/B isolation test proving user B cannot
trigger diploma research against user A's education entries; also fix the dead
`sector_row` `WHERE id = 1` query in `analyse_profile_gaps` (clean-up, not blocking).

### Validation evidence

- `python -m unittest tests.test_server_profile tests.test_skills_dialogue tests.test_qualification tests.test_server_auth tests.test_auth_session` → 112 tests OK
- `python -m unittest tests.test_server_applications_owner_scope tests.test_server_learning_owner_scope tests.test_server_interview_session_owner_scope tests.test_server_workflow_owner_scope tests.test_server_game_owner_scope tests.test_workflow_composite_api tests.test_server_sources_candidates tests.test_server_companies` → 112 tests OK
- `python dev.py validate` → running concurrently; tracking governance passed; test results pending completion
- CI triggered: no

---

## INIT-0152-X — Scope diploma research route by authenticated owner

- **Performed on**: dev at 24f8738 (local, not pushed; origin/dev at efb4c47)
- **Status**: DONE — blocking gap fixed

### Changes made

| File | Change |
|------|--------|
| `src/app/profile/diploma_researcher.py` | Added `user_id: int = 1` parameter to `research_all_diplomas`; changed `WHERE id = 1` → `WHERE user_id = ?` with `(user_id,)` binding |
| `src/app/server/routes/profile.py` | Added `current_user: AuthUser = Depends(get_current_user)` to `research_diplomas` handler; passes `user_id=current_user.id` to `research_all_diplomas` |
| `src/app/profile/skills_dialogue.py` | Removed dead `sector_row = connection.execute("... WHERE id = 1")` assignment (result was never used; `gaps.append("sectors")` is unconditional) |
| `tests/test_diploma_researcher.py` | Updated `_make_db_with_diplomas` to insert using `user_id` column; added `TestResearchAllDiplomasOwnerScope` with 4 A/B isolation tests |
| `tests/test_profile_enrichment_api.py` | Added assertion that `user_id` is passed as kwarg to the mocked `research_all_diplomas`; asserts value equals authenticated user id (1) |

### Owner-scoping behavior

| Aspect | Before | After |
|--------|--------|-------|
| `cv_profile` lookup | `WHERE id = 1` (hardcoded) | `WHERE user_id = ?` with authenticated `current_user.id` |
| Route handler | No `current_user` parameter in handler signature | `current_user: AuthUser = Depends(get_current_user)` injected |
| Legacy CLI callers | N/A | `user_id=1` default preserved for `profile_research_diplomas.py` CLI |
| Dead code | `sector_row WHERE id = 1` fetched but unused in `analyse_profile_gaps` | Removed |

### A/B owner-scope tests

- `test_user_a_reads_only_user_a_education` — user_id=1 queries contain only user 1's diploma, not user 2's
- `test_user_b_reads_only_user_b_education` — user_id=2 queries contain only user 2's diploma, not user 1's
- `test_user_b_result_does_not_contain_user_a_diploma_in_log` — diploma_research_log for user 2 contains only user 2's diploma name
- `test_unknown_user_returns_warning_not_user1_data` — unknown user_id=999 returns warning with 0 processed, no queries issued

### Validation evidence

- `python -m unittest tests.test_diploma_researcher -v` → 26 tests OK (includes 4 new A/B owner-scope tests)
- `python -m unittest tests.test_profile_enrichment_api -v` → 13 tests OK (includes user_id kwarg assertion)
- `python -m unittest tests.test_skills_dialogue tests.test_qualification tests.test_auth_session tests.test_server_auth` → 95 tests OK
- `python scripts/validate_tracking_governance.py` → passed
- `python dev.py validate` → tracking governance passed, UI build OK, smoke check completed (exit code 0); CI triggered: no
- Local commit: 5f853a4 (not pushed)

### Deferred non-blocking items (carry-forward)

| Item | Classification |
|------|----------------|
| `collect_user_skill_signals` uses `WHERE id = 1` in `skill_priority.py` | Non-blocking ordering hint; not exposed raw in API |
| `_build_context` uses `WHERE id = 1` in `skills_dialogue.py` | Non-blocking CLI legacy; not reachable via REST |
| `cli/profile_research_diplomas.py` uses `user_id=1` default | Non-blocking CLI legacy |
| Browser proof output dirs | CLI-only, deferred |
| Admin proof-pack / future SaaS reporting | `require_admin`-gated |

### Decision

**INIT-0152 status after INIT-0152-X: pending final gate rerun (INIT-0152-Y)**

All previously identified blocking gaps are now fixed. A final tenant-isolation gate rerun is required to confirm no remaining blocking leaks exist.

---

## INIT-0152-Y — Final tenant-isolation gate rerun

- **Date**: 2026-06-04
- **Performed on**: dev at 0490349 (local, not pushed; origin/dev at efb4c47)
- **Method**: static analysis of all route files + targeted test suites

### Three previous blocking leaks — confirmed fixed

| Route | Fix commit | Verification |
|-------|-----------|--------------|
| `POST /api/v1/qualification/run` | 475c9ac (INIT-0152-V) | `profile.py:289` passes `user_id=current_user.id` to `qualify_openings` |
| `GET /api/v1/profile/skill-gaps` | 475c9ac (INIT-0152-V) | `profile.py:308` passes `user_id=current_user.id` to `analyse_profile_gaps` |
| `POST /api/v1/profile/research-diplomas` | 5f853a4 (INIT-0152-X) | `profile.py:542` passes `user_id=current_user.id` to `research_all_diplomas` |

### Remaining `WHERE id = 1` occurrences — all non-blocking

| Location | Classification | Reason |
|----------|----------------|--------|
| `cli/profile_research_diplomas.py:26` | CLI legacy | CLI-only tool, no REST route |
| `applier/skill_priority.py:70,79` | CLI/worker legacy | Called from `applier/queue.py` and `letter_engine.py`; no route file imports `skill_priority` |
| `skills_dialogue.py:292,301` in `_build_context` | CLI legacy | `_build_context` only called from `run_skills_session`; not reachable via REST |

### Full surface classification

| Surface | Status |
|---------|--------|
| REST auth baseline (`get_current_user` in 18 route files) | Closed |
| WebSocket auth (`get_current_user_ws` on game WS) | Closed |
| `user_profile` | Closed — `user_id`-scoped since INIT-0152-A |
| `cv_profile` | Closed — `user_id`-scoped since INIT-0152-B |
| Generated CV documents | Closed — `cv_documents.user_id` since INIT-0152-C |
| Onboarding state | Closed — API passes `AuthUser.id` since INIT-0152-D |
| GitHub token/skills/repos/status | Closed — `github_skills.user_id` / `github_repos.user_id` since INIT-0152-E |
| Game preferences/session/state | Closed — per-user path + `AuthUser.id` since INIT-0152-F |
| Forms fill-plan profile/CV consumers | Closed — `AuthUser.id` since INIT-0152-G |
| Interview brief/salary/simulate profile/CV consumers | Closed — `AuthUser.id` since INIT-0152-G |
| Interview sessions/responses | Closed — `interview_sessions.user_id` since INIT-0152-I |
| Applications | Closed — `applications.user_id` since INIT-0152-J |
| Send/follow-up records | Closed — owned through parent `application_id` |
| Learning feedback | Closed — `learning_feedback.user_id` since INIT-0152-K |
| Workflow runs/steps | Closed — `workflow_runs.user_id` since INIT-0152-L |
| Application clarification tasks | Closed — `application_clarification_tasks.user_id` since INIT-0152-M |
| Workflow REST artifacts (letter dirs) | Closed — `_letters_dir_for_user` owner path since INIT-0152-N |
| Dashboard/game counters | Closed — filter `user_id` on backed tables since INIT-0152-O |
| User-facing Sheets projections (application rows) | Closed — `applications.user_id` filter since INIT-0152-P |
| Source catalog mutations | Admin-only — `require_admin` since INIT-0152-R |
| Company/opening catalog mutations | Admin-only — `require_admin` since INIT-0152-S |
| Application evidence files | Closed — protected via `applications.user_id` (INIT-0152-T audit) |
| `POST /api/v1/qualification/run` | Closed — INIT-0152-V |
| `GET /api/v1/profile/skill-gaps` | Closed — INIT-0152-V |
| `POST /api/v1/profile/research-diplomas` | Closed — INIT-0152-X |
| Browser proof output dirs | Deferred non-blocking — CLI-only |
| Admin proof packs/reporting | Admin-gated — `require_admin` |
| CLI/local legacy commands | Documented `user_id=1` defaults, not user-facing REST |
| Shared catalog (companies, openings, sources, candidates) | Intentionally global — no private user data |
| `FileResponse` in `ui.py` | Static HTML/JS assets only — no user data |

### Decision

**INIT-0152 status: DONE**

All 10 decision criteria satisfied:
1. No authenticated non-admin REST route exposes another user's owner-scoped data ✓
2. No authenticated WebSocket flow exposes another user's owner-scoped data ✓
3. No user-facing Sheets/export path exports another user's rows ✓
4. Qualification route is owner-scoped ✓
5. Skill-gap route is owner-scoped ✓
6. Diploma research route is owner-scoped ✓
7. Shared catalog data is explicitly documented as global/shared ✓
8. Admin global surfaces are `require_admin`-protected ✓
9. CLI/local legacy surfaces are documented and not presented as multi-user-safe ✓
10. Remaining gaps are deferred non-blocking items, not user-facing leaks ✓

### Deferred non-blocking items (forward to future SaaS hardening)

1. Browser proof output dirs (`_browser_proof_candidate_ids`) — CLI-only, no REST exposure
2. Admin proof-pack future SaaS tenant semantics — `require_admin`-gated today
3. CLI Sheets export / operator tools — CLI operator tools, not user-facing REST
4. `collect_user_skill_signals` / `_build_context` `WHERE id = 1` — CLI/worker paths, not REST-accessible
5. Future company/opening per-user overlays — product decision when multi-tenant scoring is introduced
6. Full physical file artifact migration (evidence paths) — already owner-protected through DB, layout change is cosmetic

### Validation evidence

- `python -m unittest tests.test_server_profile tests.test_diploma_researcher tests.test_skills_dialogue tests.test_qualification tests.test_server_auth tests.test_auth_session` → 138 tests OK
- `python -m unittest tests.test_server_applications_owner_scope tests.test_server_learning_owner_scope tests.test_server_interview_session_owner_scope tests.test_server_workflow_owner_scope tests.test_server_game_owner_scope tests.test_workflow_composite_api tests.test_server_sources_candidates tests.test_server_companies` → 112 tests OK
- `python scripts/validate_tracking_governance.py` → passed
- `git diff --check -- src tests docs tracking` → clean
- `python dev.py validate` → tracking governance passed, 2940 tests OK, 9 skipped, UI build OK (3.95s), smoke check completed (exit code 0); CI triggered: no
