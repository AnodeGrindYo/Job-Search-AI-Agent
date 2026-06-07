# INIT-0154 - Profile-required generic behavior with no hidden Toulouse/AI/Data fallback

## Metadata

- Status: IN-PROGRESS (INIT-0154-A, INIT-0154-B committed)
- Phase: commercial agent hardening / generic job-search behavior
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0126, INIT-0127, INIT-0129
- Commits: INIT-0154-A (5245380), INIT-0154-B (pending local commit)
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that genericization exists but is not yet strict enough for arbitrary users. Some code paths still carry compatibility defaults and fallbacks oriented around Toulouse, France, software development, AI, data, backend or DevOps.

Compatibility shims are acceptable only for explicit local demo/dev modes. In beta/commercial mode, launching a search, scoring run, source selection, report or application workflow without a complete target profile must fail clearly with a profile-required error instead of silently using Adrien/Toulouse/tech assumptions.

## Scope

- Add a strict product-mode rule: no search/scoring/source/workflow execution without a complete active `TargetProfile`.
- Confine `COMPATIBILITY_DEFAULT` and legacy Toulouse/AI/Data assumptions to explicit dev/demo fixtures.
- Pass active `TargetProfile` through scoring, crawling, source discovery, company intelligence, reports and workflow planning.
- Ensure non-tech roles work: restauration, administrative assistant, healthcare, construction/building, teaching, student jobs, career change, international profiles.
- Add source-pack and query generation tests for multiple countries/languages/roles.

## Out of scope

- No pretending every job board has a perfect parser.
- No deleting useful Toulouse/tech demo packs; they must become explicit optional packs.
- No LLM-only magic fallback replacing structured profile requirements.

## Acceptance criteria

- [x] In product/beta mode, missing or incomplete profile returns a clear `PROFILE_REQUIRED` style error. (INIT-0154-B: 422 `TARGET_PROFILE_REQUIRED` on `/workflow/start`, `/workflow/step`, `/workflow/resume`)
- [x] No production path silently uses Toulouse/AI/Data/DevOps defaults. (scorer/company_analyst/followup done in INIT-0154-A; continuous-worker scoring and qualification now load the active profile per-user in INIT-0154-C — `scoring_args_from_profile` explicitly degrades `COMPATIBILITY_DEFAULT` to `(None, None)` rather than leaking its hardcoded tech/Toulouse vocabulary. Live *active* source discovery via `run_active_discovery` remains admin/CLI-only by design — see INIT-0154-C "explicitly out of scope" / proposed INIT-0154-D)
- [x] Scoring and source discovery differ materially according to the active target profile. (scorer accepts `target_locations`/`target_roles` since INIT-0154-A; INIT-0154-C wires the active TargetProfile through `_run_step_crawl_openings` → `run_crawl_sources` → `score_job_opening`, proven by `TestProfileDrivenWorkerContext.test_two_complete_profiles_drive_materially_different_scoring_args`)
- [x] Tests cover at least six non-tech/non-Toulouse profiles. (restaurant, administrative assistant, construction, healthcare, teaching, student/career-change, international — `test_profile_required.py` + `test_scorer.py` matrices, plus INIT-0154-B `WorkflowTargetProfileGateTests`)
- [x] Reports/exports include enough metadata to show which profile drove the result. (INIT-0154-C: `target_profile_summary` added to `GET /workflow/runs/{id}` and `/workflow/runs/latest` detail payloads via `summarize_target_profile` — safe fields only, proven by extended `test_server_workflow.py` assertions)


## INIT-0154-A: Completed

### Slice: enforce profile-required generic job-search behavior

**Date:** 2026-06-06

**PRODUCT BUGS fixed:**

1. `src/app/scoring/scorer.py` — Removed hardcoded Toulouse as positive location signal. Removed unconditional rejection of onsite/hybrid jobs outside Toulouse for ALL users. Added `target_locations` and `target_roles` parameters for profile-driven scoring. Scorer is now generic: no location rejection without profile, dynamic location/role matching when profile is provided.

2. `src/app/llm/company_analyst.py` — Replaced hardcoded `_USER_PROFILE` ("senior full-stack developer with AI/ML specialization, based in Toulouse, France") with `_build_user_profile_text(profile)` that generates a neutral description from the active TargetProfile. Added `target_profile` parameter to `analyze_company()`.

3. `src/app/followup/generator.py` — Removed hardcoded "Je suis développeur et je cherche un emploi dans la région de Toulouse (ou remote)". Added `sender_role` and `sender_location` parameters. Prompt is now profile-driven or generic when no profile available.

4. `src/app/cli/companies/import_csv.py` — Changed `default_city="Toulouse"` to `default_city=None`. Changed `has_toulouse_presence=True` to `has_toulouse_presence=False` for CSV-imported companies.

5. `src/app/config/settings.py` — `DEFAULT_PRIMARY_GEOGRAPHIES` is now empty tuple. Toulouse suburbs moved to `DEMO_TOULOUSE_GEOGRAPHIES` (clearly named as demo reference, not product default).

6. `src/app/cli/main.py` — `--default-city` default changed from "Toulouse" to None.

**Profile-required gate added:**

- `src/app/profile/target_profile.py` — Added `ProfileRequiredError` exception (error_code=TARGET_PROFILE_REQUIRED). Added `require_complete_profile(profile)` gate that raises if `is_compat_default`. `COMPATIBILITY_DEFAULT` documented as dev/demo placeholder only.

**Tests added/updated:**

- `tests/test_profile_required.py` — 20 tests: gate, diverse profiles (restaurant/admin/healthcare/construction/teaching/student/career-change/international/legacy-toulouse), no-Toulouse-default assertions.
- `tests/test_scorer.py` — Rewritten: static mode tests (no Toulouse assumption), Toulouse profile tests (explicit `target_locations`), profile-driven role tests, multi-profile regression matrix (9 non-tech/non-Toulouse profiles).
- `tests/test_config.py` — Updated: `primary_geographies` now asserted empty.
- `tests/test_company_analyst.py` — Updated: generic prompt asserts no Toulouse/AI/ML; added profile-driven prompt tests.

**Validation:** 77 targeted tests + 139 broader tests — all green.

## INIT-0154-B: Completed

### Slice: wire TARGET_PROFILE_REQUIRED gate into product API flows

**Date:** 2026-06-07

INIT-0154-A built the gate primitives (`ProfileRequiredError`, `require_complete_profile`,
`COMPATIBILITY_DEFAULT`) but did not call them from any route. This slice wires the gate
into the personalized workflow-execution surface so that a user with no completed
TargetProfile cannot launch a personalized run.

**Gate wired into:**

- `src/app/server/services/target_profile_guard.py` (new) — route-facing helper
  `require_active_target_profile_for_user(connection, user_id=...)` loads the user's
  active TargetProfile via `get_onboarding_state` and raises
  `HTTPException(status_code=422, detail="TARGET_PROFILE_REQUIRED")` when it is the
  COMPATIBILITY_DEFAULT placeholder. `load_active_target_profile_for_user` exposes the
  read-only lookup for callers that need the profile but must not gate.
- `src/app/server/routes/workflow.py` — `require_active_target_profile_for_user` called
  as the first statement of `start_workflow` (`POST /api/v1/workflow/start`),
  `run_workflow_step` (`POST /api/v1/workflow/step`), and `resume_workflow`
  (`POST /api/v1/workflow/resume`). These are the three routes that launch or advance a
  personalized automation run (search, scoring, source discovery, application generation
  all execute downstream of these entry points via the continuous-worker step functions).

**Deliberately NOT gated (with rationale):**

- Onboarding routes (`GET /api/v1/onboarding/progress`, `POST /api/v1/onboarding/step/{n}`)
  — a user without a profile must be able to reach the wizard that creates one.
- Profile CRUD (`GET`/`PUT /api/v1/profile`) — same reason; gating these would create a
  deadlock (can't complete the profile because the profile isn't complete).
- Catalog browsing (`GET /api/v1/companies`, `GET /api/v1/workflow/runs`,
  `GET /api/v1/workflow/status`) — read-only listing/status views do not score or
  recommend against the user's profile; they only report on existing/global state.
- Admin/global catalog maintenance routes — out of scope per task constraints; confirmed
  unaffected (no edits to admin routes, owner-scope and admin tests stay green).

**Multi-profile coverage (regression matrix, no hidden defaults):**

`WorkflowTargetProfileGateTests` in `tests/test_server_workflow.py` proves the gate is
profile-content-agnostic — it allows *any* completed profile through, including the
legacy Toulouse/tech one (proving the gate checks completeness, not content):
restaurant, administrative assistant, construction, healthcare, and an explicit
legacy-Toulouse-tech profile all pass `start`/`step`; missing-profile cases on
`start`/`step`/`resume` return 422 `TARGET_PROFILE_REQUIRED`.

**Tests added:**

- `tests/test_server_workflow.py::TargetProfileGateScopeTests` (7 new tests) — proves the
  gate stays scoped: onboarding progress/step, profile read/update, companies catalog
  browsing, workflow runs listing, and workflow status all remain reachable for a user
  with no completed TargetProfile (COMPATIBILITY_DEFAULT).
- `tests/test_server_workflow_owner_scope.py` — `_seed_target_profile` helper added to
  `setUp` so the existing owner-scope/cross-user tests keep exercising `start`/`step`/
  `resume` now that those routes require a complete profile (each scoped owner gets one).
- Fixed 4 pre-existing `WorkflowTargetProfileGateTests` "is_allowed" tests that triggered
  Windows `PermissionError`/`OSError` on teardown (real worker thread outliving the test
  and locking the SQLite file) by adding `_use_fake_worker_runner()` — same
  `controller._worker_runner` patch pattern already used by
  `WorkflowStartConsentGateTests`.

**Validation:** 68 targeted tests (`test_server_workflow` + `test_server_workflow_owner_scope`)
OK in 51.5s; full `python dev.py validate` green: 3104 tests OK (skipped=9) in 1884.6s,
UI bundle build OK (850 modules, `vite build` succeeded), smoke check OK, exit 0.

## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0154-A - enforce profile-required generic job-search behavior
BRANCH: dev
Make the product behavior truly profile-driven. In beta/commercial mode, block search/scoring/source discovery/company intelligence/reporting/workflow execution when the active TargetProfile is missing or incomplete. Return a clear PROFILE_REQUIRED style error. Confine COMPATIBILITY_DEFAULT and Toulouse/AI/Data/DevOps assumptions to explicit dev/demo/test fixtures only. Pass the active TargetProfile through scoring, crawlers, source packs, company intelligence, reporting and workflow planning. Add unittest coverage for non-tech and non-Toulouse profiles: restauration, administrative assistant, healthcare, construction/building, teaching, job Ã©tudiant/reconversion, plus international/remote cases. Run targeted tests and python dev.py validate. Do not add fake fallback offers or business data.
```

```markdown
ITEM: INIT-0154-B - wire TARGET_PROFILE_REQUIRED gate into product API flows
BRANCH: dev
INIT-0154-A built the gate primitives (ProfileRequiredError, require_complete_profile, COMPATIBILITY_DEFAULT) but did not wire them into any route. Wire require_complete_profile into the personalized-automation entry points: POST /api/v1/workflow/start, POST /api/v1/workflow/step, POST /api/v1/workflow/resume must return 422 TARGET_PROFILE_REQUIRED when the authenticated user's active TargetProfile is the COMPATIBILITY_DEFAULT placeholder. Do NOT gate onboarding (progress/step), profile read/update, or read-only catalog browsing (companies, workflow runs/status) — those routes must stay reachable for a user who has not completed their profile yet, and catalog browsing does not score or recommend. Do not gate admin/global catalog maintenance routes. Add regression tests proving both sides: a multi-profile matrix (restaurant/admin/construction/healthcare/legacy-Toulouse-tech) showing the gate accepts ANY complete profile (content-agnostic, completeness-only check), and a scope suite proving onboarding/profile/catalog stay reachable without a profile. Run targeted tests and python dev.py validate. Do not introduce a generic fake default profile.
```

## INIT-0154-C: Completed

### Slice: thread the active TargetProfile through scoring, source discovery, workflow reports, and exports

Threaded the authenticated user's active `TargetProfile` from the continuous-worker
context down into `score_job_opening` and into workflow run report payloads, closing
the genericity gap noted in the acceptance criteria (the route gate from -B only
covered entry points, not the actual scoring/report behavior driven by the profile).

**New translation/summary helpers** (`src/app/profile/target_profile.py`):
- `scoring_args_from_profile(profile) -> (target_roles, target_locations)` —
  translates a `TargetProfile` into `score_job_opening`'s profile-driven args.
  Explicitly branches on `is_compat_default` (NOT truthiness) because
  `COMPATIBILITY_DEFAULT` carries real hardcoded
  python-developer/data-engineer/Toulouse/`fr`/`remote_ok` vocabulary — letting it
  leak through would silently reintroduce the hidden tech/Toulouse default this
  whole initiative exists to remove. Compat-default degrades to `(None, None)`,
  which keeps `score_job_opening` in its generic, profile-agnostic mode.
- `summarize_target_profile(profile) -> dict` — builds safe, non-sensitive report
  metadata: only `target_roles`/`target_locations`/`target_countries`/
  `remote_policy`/`is_compat_default`. Never `display_name`, CV text, contact
  details, or any other private profile data.

**Scoring call sites wired** (`src/app/crawlers/run_sources.py`,
`src/app/workers/continuous.py`):
- `run_crawl_sources` gained optional `target_roles`/`target_locations` params,
  forwarded straight into its `score_job_opening` call (generic mode preserved
  when `None`).
- `continuous.py` gained `_resolve_cycle_user_id()` /
  `_resolve_active_target_profile(connection)` helpers (the "profile-context
  adapter", reusing the existing non-HTTP
  `target_profile_guard.load_active_target_profile_for_user` loader — no new
  HTTP-unsafe loader, no circular import between `app.server.services` and
  `app.workers`). `_run_step_crawl_openings` now loads the active profile, derives
  `(target_roles, target_locations)` via `scoring_args_from_profile`, and forwards
  them into `run_crawl_sources`.

**Adjacent bug found and fixed**: `_run_step_qualification` was hardcoded to
qualify every user's openings against `user_id=1`'s legacy profile. Now threads
the authenticated user's real `user_id` via `_resolve_cycle_user_id()`. This is a
genuine cross-user correctness fix in the same spirit as "thread the active
profile through" — without it, qualification would silently use the wrong user's
preferences for every user except user 1.

**Report/export metadata** (`src/app/server/routes/workflow.py`):
- `_serialize_run_detail` now takes the `connection` and adds a
  `target_profile_summary` key (via `summarize_target_profile`) to the per-run
  detail payload returned by `GET /workflow/runs/{id}` and
  `GET /workflow/runs/latest`. Deliberately NOT added to `_serialize_run` (used by
  the paginated list view) to avoid an N+1 profile-load cost — the detail view is
  also where a user actually inspects "what drove this run".

**Multi-profile test coverage** (`tests/test_workflow_autopilot.py`,
`tests/test_server_workflow.py`, `tests/test_profile_required.py`):
- `TestProfileDrivenWorkerContext` (4 new tests): profile-derived
  `target_roles`/`target_locations` reach `run_crawl_sources`'s
  `score_job_opening` call; two materially different complete profiles
  (restaurant-cook/Marseille/FR vs. python-developer/Berlin/DE) yield materially
  different scoring args; a user with NO seeded profile (compat-default) degrades
  to `(None, None)` — never the hidden tech/Toulouse vocabulary; the qualification
  step uses the authenticated user's real `user_id`.
- `test_get_workflow_run_returns_detail_with_steps` and
  `test_get_latest_workflow_run_returns_latest_detail` extended to assert the
  exact `target_profile_summary` shape/values (matching the seeded
  restaurant-server/Lyon/FR/no_remote profile) and the absence of unsafe keys
  (`display_name`, `cv_text`, `notes`).
- `TestScoringArgsFromProfile` / `TestSummarizeTargetProfile` (6 new tests in
  `test_profile_required.py`): direct unit coverage of the two new pure helpers —
  compat-default → `(None, None)` / `is_compat_default: true`, real profile → its
  own tuples / safe summary dict, empty-roles real profile → `None` for that field
  only, and explicit exclusion of unsafe summary keys.

### Explicitly out of scope for this slice (proposed INIT-0154-D)

`run_active_discovery` (the only profile-aware *source-discovery* mechanism via
`query_seeds`) makes REAL DuckDuckGo network calls and potential LLM
classification, and is currently reachable only via the admin route
(`admin_sources.py`) and the operator-local CLI
(`cli/main.py::handle_sources_discover_active`) — it is NOT part of the
continuous-worker pipeline. Wiring a brand-new live-discovery step into the
worker would mean rewriting worker control flow (forbidden: "do not rewrite the
entire workflow runner") and would require either making real network/LLM calls in
tests (forbidden: "do not make real network/LLM/S3/Sheets/SMTP calls in tests") or
extensive new fakes disproportionate to this bounded slice. Source discovery
remains driven by the registry/rotation logic already in `run_crawl_sources`
(now profile-aware via `target_roles`/`target_locations`). Proposed follow-up:
**INIT-0154-D** — design a properly-scoped, testable per-user entry point for
profile-driven *active* source discovery (e.g. an explicit user-triggered route or
a rate-limited worker step with injectable fetch/LLM seams), independent from this
slice.
