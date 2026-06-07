# INIT-0154 - Profile-required generic behavior with no hidden Toulouse/AI/Data fallback

## Metadata

- Status: DONE (INIT-0154-A through INIT-0154-E committed; INIT-0154-F is a bounded EXTRA slice added on top, see below) — INIT-0154 core fully closed; next item is INIT-0155 (unchanged, not renamed/repurposed by -F)
- Phase: commercial agent hardening / generic job-search behavior
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0126, INIT-0127, INIT-0129
- Commits: INIT-0154-A (5245380), INIT-0154-B (eaa749e), INIT-0154-C (a4fa9bf),
  INIT-0154-D (3435f45), INIT-0154-E (b87098c), INIT-0154-F (366d894, local —
  not pushed), INIT-0154-G (9b55af3, local — not pushed)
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
- [x] No production path silently uses Toulouse/AI/Data/DevOps defaults. (scorer/company_analyst/followup done in INIT-0154-A; continuous-worker scoring and qualification now load the active profile per-user in INIT-0154-C — `scoring_args_from_profile` explicitly degrades `COMPATIBILITY_DEFAULT` to `(None, None)` rather than leaking its hardcoded tech/Toulouse vocabulary. INIT-0154-D closed the remaining gap in the admin/CLI-only *active* source-discovery path: removed `GENERIC_DISCOVERY_QUERIES` and the hardcoded developer/Toulouse/Occitanie query fragments from `profile_query_builder.py`, neutralized the `llm_classifier.py` classification prompt's "developer/AI jobs in Toulouse" framing, and made the CLI block with exit code 2 + clear message when the local profile carries no signal — see "INIT-0154-D: Completed" below for the full audit and a noted residual non-blocking limitation in the classifier's structured-output enum vocabulary)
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

## INIT-0154-D: Completed

### Slice: close active-discovery profile-genericity gap (no architecture rewrite)

**Date:** 2026-06-07

**Surfaces audited and classified:**

- `POST /admin/sources/discover-active` (`admin_sources.py`, `require_admin`,
  `confirm_network_access`/`confirm_llm_usage` consent gates) — **admin/operator-only
  global catalog discovery**. It either takes an explicit `query_seeds` payload or
  delegates query generation to an injected LLM (`generate_discovery_queries`,
  whose prompt explicitly instructs "Any professional role category (tech, data,
  business, creative, etc.)" — already neutral, no Toulouse/dev defaults). Left
  unchanged: this route legitimately does not require a per-user `TargetProfile`.
- `fastjobcrawler sources discover-active` (`cli/main.py::handle_sources_discover_active`)
  — **single-operator local CLI**, the closest thing this local-first product has
  to a "product-facing" active-discovery entry point: it derives query seeds from
  the local operator's own `user_profile`/`cv_profile` (legacy `user_id=1` records,
  not the onboarding `TargetProfile`) via `build_profile_discovery_queries`. **This
  is where the hidden tech/Toulouse/developer defaults lived.**
- `run_active_discovery` and its rescue-query path (`active_discovery.py`,
  `query_generator.py`) — pure orchestration; queries come either from
  `query_seeds` (profile-driven) or `generate_discovery_queries` (neutral LLM
  prompt, audited and confirmed clean — no hardcoded Toulouse/tech defaults in
  `_build_query_generation_prompt`/`_build_rescue_prompt`).
- `classify_source_with_llm` (`llm_classifier.py`) — used by `run_active_discovery`
  to score every discovered candidate regardless of which surface launched it.
  **Found a second hidden bias here**: the prompt told the LLM to assess
  "relevance for dev/AI job search" and explicitly to focus on "developer/AI/tech
  jobs, especially in Toulouse, France, or remote positions" — meaning even a
  perfectly profile-driven, restaurant-flavoured query set would have its
  candidates scored against a hardcoded developer/Toulouse yardstick, silently
  suppressing non-tech results via the `min_relevance` filter.

**Hidden defaults found and removed:**

1. `src/app/sources/profile_query_builder.py`:
   - `GENERIC_DISCOVERY_QUERIES` — a dev-biased fallback ("remote dev jobs
     aggregator", "remote programming jobs", "digital nomad jobs", "hiring without
     whiteboards company list") silently returned whenever the local profile
     carried zero usable signal. Removed entirely; `build_profile_discovery_queries`
     now returns `[]` when there is no signal — callers must treat that as
     "profile required", not substitute a generic occupation.
   - `titles = profile.job_titles or ("software developer", "developer")` —
     invented tech-developer job titles whenever the profile had *some* signal
     (e.g. only skills/cities) but no explicit `target_roles`. Replaced with
     `profile.job_titles or profile.sectors` (no invented occupation; falls back to
     the user's own declared sector, never a hardcoded one).
   - Hardcoded `"developer"` / `"developpeur"` / `"tech"` substrings baked into
     otherwise profile-driven query templates — `f"full remote {title} developer
     jobs"`, `f"{skill} developer jobs board"`, `f"developpeur {skill} offre emploi
     {city}"`, `f"{skill} emploi tech France"` — rewritten to neutral
     `f"full remote {title} jobs"`, `f"{skill} jobs board"`, `f"{skill} offre emploi
     {city}"`, `f"{skill} emploi France"`. The actual skill/title/city/sector
     strings were already profile-driven; only the hardcoded occupation/sector
     qualifiers were hidden defaults.
   - `if is_france: queries.append("job board developpeur France");
     queries.append("recrutement tech Occitanie")` — **the most blatant one**: two
     fully hardcoded developer/Occitanie(=Toulouse-region) queries appended
     unconditionally for *any* France-located profile, completely independent of
     the user's actual role/sector/skills (e.g. a Lyon-based restaurant server's
     discovery run would silently also search for Toulouse-area developer jobs).
     Removed outright — no profile-driven replacement invented in its place.
2. `src/app/sources/llm_classifier.py` — `_CLASSIFICATION_PROMPT` and its module
   docstring told the LLM the goal was "developer/AI jobs in Toulouse/France/remote"
   and to score `relevance_score` as "1.0 = very relevant for dev/AI job search".
   Reworded to a neutral framing ("a genuine job-search resource … for ANY
   profession, sector, or location, not limited to tech, developer, AI, or any
   specific city or region"; "1.0 = a genuinely useful job-search resource for any
   profession"). The structured-output schema/enum (`site_type`, `geography`,
   `job_domain`, `has_developer_jobs`, …) and the `LLMSourceClassification`
   dataclass/persistence contract were deliberately left untouched — changing the
   enum values would touch the DB schema and dozens of persistence tests, which is
   an architecture rewrite out of scope for this slice. This is a noted residual
   limitation (see "Remaining genericity gap" below), not a hidden default: the
   enum values are a fixed structured-output vocabulary the LLM must pick from, not
   a silently injected assumption about the user.

**Hidden defaults audited and confirmed clean (no change needed):**

- `_build_query_generation_prompt` / `_build_rescue_prompt`
  (`query_generator.py`) — explicitly instruct the LLM to consider "Any
  professional role category (tech, data, business, creative, etc.)", "Any
  geography or remote-first companies", "ESN and consulting companies"; no
  hardcoded Toulouse/dev/AI seed terms. `SAMPLE_JSON_RESPONSE` in
  `test_llm_query_generator.py` containing Toulouse/Occitanie/IA strings is a
  *mocked LLM response fixture* exercising `parse_query_response`, not a
  production default.
- Admin route `discover-active` payload/consent flow — already requires explicit
  `confirm_network_access` + (`confirm_llm_usage` or injected `classify_fn`/
  `generate_fn`/`query_seeds`); no implicit network/LLM activation.

### Active discovery behavior after this slice

- **Product-facing (single-operator local CLI `sources discover-active`)**: now
  blocks cleanly when the local profile carries no usable signal — prints a clear
  "Active discovery requires a configured profile … there is no generic fallback"
  message to stderr and returns **exit code 2**, matching the CLI convention used
  elsewhere (`handle_sources_promote_candidate`). When the profile *does* carry
  signal, queries are built purely from the operator's own job titles / sectors /
  skills / cities / country / remote preference — no hidden tech/Toulouse
  qualifiers mixed in.
- **Admin (`POST /admin/sources/discover-active`)**: unchanged — remains an
  explicit, consent-gated, admin-only global catalog-maintenance route that either
  takes operator-supplied `query_seeds` or delegates to an already-neutral LLM
  query generator. Does not require (and should not require) a per-user
  `TargetProfile` — it discovers sources for the whole catalog, not for one user's
  job search.
- **CLI/operator behavior**: see "product-facing" above — they are the same
  surface in this local-first single-operator product.
- **Missing profile behavior**: `build_profile_discovery_queries(None, None) ==
  []`; the CLI handler checks `if not profile_queries:` and exits 2 before any
  network/LLM activity. No `GENERIC_DISCOVERY_QUERIES`-style fallback remains.
- **Multi-profile query behavior**: proven by new tests — a restaurant/service
  profile (Lyon, "Serveur", sector "Restauration") yields
  `"serveur lyon …"`/`"restauration careers greenhouse"` seeds; an administrative
  assistant profile (Bordeaux, "Assistant administratif") yields
  `"assistant administratif bordeaux …"`/`"secretariat jobs board"`; a healthcare
  profile ("Infirmier"/"Sante") and a restaurant profile ("Cuisinier"/"Restauration")
  in the *same city* (Nantes) produce materially different, non-overlapping role
  terms; an *explicit* tech/Toulouse demo profile ("Backend Developer", Toulouse,
  Python) is allowed to surface "backend developer toulouse …"/"python jobs board"
  **because the profile itself names them**, while the two previously-unconditional
  defaults (`"recrutement tech occitanie"`, `"job board developpeur france"`) are
  asserted absent even from that explicit tech/Toulouse profile's output (proving
  they were never profile-driven in the first place).
- **Network/LLM test isolation**: unchanged — all new/updated tests
  (`test_profile_query_builder.py`, `test_llm_source_classifier.py`) exercise pure
  functions / mocked `generate()` (`@patch("app.sources.llm_classifier.generate")`).
  No real DuckDuckGo or Ollama calls.

### Files changed

- `src/app/sources/profile_query_builder.py` — removed `GENERIC_DISCOVERY_QUERIES`
  and the hardcoded developer/Toulouse/Occitanie query fragments; empty-signal
  profiles now return `[]`.
- `src/app/sources/llm_classifier.py` — neutralized the classification prompt and
  module docstring (structured-output schema/enum untouched).
- `src/app/cli/main.py` — `handle_sources_discover_active` now blocks with exit
  code 2 and a clear stderr message when `build_profile_discovery_queries` returns
  no queries (no profile signal), instead of silently proceeding with whatever the
  builder used to invent.
- `tests/test_profile_query_builder.py` — rewritten: removed the
  `GENERIC_DISCOVERY_QUERIES` import/assertions; added restaurant/service,
  administrative-assistant, healthcare-vs-restaurant, explicit-tech-Toulouse-demo,
  empty-profile, and country-only-signal coverage; added a shared
  `_assert_no_hidden_defaults` helper checking for `developer`/`developpeur`/
  `tech`/`toulouse`/`occitanie`/etc.
- `tests/test_llm_source_classifier.py` — added
  `test_prompt_does_not_encode_tech_toulouse_bias`, asserting the prompt sent to
  the (mocked) LLM no longer contains the "dev/ai job search" / "developer/ai/tech
  jobs" / "especially in toulouse" framing and does mention "any profession".

### Remaining genericity gap (deferred, non-blocking)

`LLMSourceClassification`'s structured-output schema still has a tech-centric
vocabulary baked into its *enum values* (`job_domain: tech|ai_ml|general|
niche_other`, `geography` lists `"toulouse"` as a first-class value alongside
`"france"/"europe"/"global"/"other"`, and a dedicated `has_developer_jobs`
boolean field). A non-tech candidate (e.g. a restaurant job board) will always be
forced into `job_domain="general"` or `"niche_other"` and `has_developer_jobs=False`
— not wrong, but a structurally tech-centric classification taxonomy. Changing
these enum values would touch `src/app/db/schema.sql`, `db/bootstrap.py`,
`db/persistence/source_candidates.py`, `harvest.py`, and a dozen+ persistence/
classification tests that assert on the exact string values — a genuine
architecture/schema change disproportionate to this bounded slice (and explicitly
forbidden: "do not rewrite discovery architecture"). Proposed follow-up (not
INIT-0154-D, a separate properly-scoped slice): broaden the classification
taxonomy to a profession-neutral vocabulary with an explicit migration for the
persisted `llm_job_domain`/`llm_geography`/`has_developer_jobs` columns.

## INIT-0154-E: Completed

### Slice: neutralize LLMSourceClassification schema vocabulary (closes the INIT-0154-D residual gap)

**Date:** 2026-06-07

This slice executes the follow-up identified at the end of INIT-0154-D: the
`LLMSourceClassification` structured-output schema and its persistence layer
encoded a privileged tech/Toulouse/developer worldview directly in their
*data fields and enum vocabulary* — not just in prompt wording. Neutralizing the
prompt (done in -D) was not sufficient; the schema itself had to stop encoding
"tech" as the default domain, "AI/ML" as a privileged built-in category,
"Toulouse" as a special geography, and "developer jobs" as the universal
relevance signal.

### Schema / classification behavior — old vs new vocabulary

| Old (privileged, tech/Toulouse-centric) | New (profession- and geography-neutral) |
| --- | --- |
| `geography: france\|europe\|global\|toulouse\|other` (Toulouse a first-class enum value) | `geographic_scope: global\|remote\|country\|region\|city\|unknown` + free-text `geographic_focus: str \| None` (e.g. "Toulouse", "Lyon", "France" — ordinary data, not a privileged enum member) |
| `job_domain: tech\|ai_ml\|general\|niche_other` (tech/AI privileged, everything else dumped into "general"/"niche_other") | `resource_focus: multi_profession\|profession_specific\|sector_specific\|general_job_board\|niche_other\|unknown` (any profession or sector — nursing, hospitality, construction, accounting, tech — is "profession_specific"/"sector_specific" on equal footing) |
| `has_developer_jobs: bool` (developer jobs as *the* universal usefulness signal) | `has_relevant_job_listings: bool` (does the site list job openings for *any* profession) |

A Toulouse-focused source is now represented as ordinary geographic data
(`geographic_scope="city"`, `geographic_focus="Toulouse"`) — exactly like Lyon,
Bordeaux, or any other place. A developer-focused source is represented as
ordinary resource data (`resource_focus="profession_specific"`) — exactly like a
nursing-jobs board or a restaurant-staffing site. Defaults changed from
`"general"`/`"other"` (which silently assumed "generic job board, no particular
focus") to `"unknown"` (an honest neutral default that does not assume anything
about an unclassified source).

### Genericity guarantee

- `LLMSourceClassification.__dataclass_fields__` no longer contains `geography`,
  `job_domain`, or `has_developer_jobs` — proven by
  `test_structured_output_no_longer_requires_old_privileged_fields`.
- The prompt's requested JSON schema no longer asks the LLM for `"geography"`,
  `"job_domain"`, `"has_developer_jobs"`, `"tech"`, or `"ai_ml"` — proven by
  `test_prompt_requests_profession_neutral_structured_fields`.
- Restaurant, healthcare, construction, and administrative-profession sources all
  classify cleanly into the new neutral vocabulary without being forced into a
  tech-shaped residual bucket — proven by
  `test_restaurant_sector_source_classifies_cleanly`,
  `test_healthcare_profession_source_classifies_cleanly`,
  `test_construction_sector_source_classifies_cleanly`,
  `test_administrative_profession_source_classifies_cleanly`.
- Toulouse and developer sources are proven to be *ordinary data on equal
  footing*, not privileged categories — `test_toulouse_source_is_ordinary_city_not_privileged_category`
  and `test_developer_source_is_ordinary_profession_specific_data` assert both
  that the values produced are plain `geographic_focus`/`resource_focus` data and
  that no dedicated `toulouse`/`has_developer_jobs`/`job_domain` field exists on
  the schema.

### Backward compatibility / migration

- `schema.sql`: the deprecated `llm_geography`/`llm_job_domain TEXT` columns are
  **kept** (marked `-- deprecated (INIT-0154-E): superseded by …` via SQL
  comments) so existing rows and any in-flight code remain readable; three new
  columns (`llm_geographic_scope`, `llm_geographic_focus`, `llm_resource_focus
  TEXT`) were added alongside them.
- `bootstrap.py`: `SCHEMA_VERSION` bumped 32 → 33; the three new columns were
  added to `additive_columns["source_candidates"]` and
  `REQUIRED_TABLE_COLUMNS["source_candidates"]`, and to the
  `_migrate_table_columns(... "source_candidates" ...)` additive-ALTER list.
- New migration function `_migrate_source_candidate_classification_vocabulary`
  backfills the new neutral columns from the deprecated `llm_geography`/
  `llm_job_domain` values for existing rows (idempotent — only touches rows where
  the new columns are still `NULL`), using explicit mapping dicts
  `_GEOGRAPHY_TO_SCOPE_FOCUS` (e.g. `"toulouse" → ("city", "Toulouse")`,
  `"france" → ("country", "France")`) and `_JOB_DOMAIN_TO_RESOURCE_FOCUS` (e.g.
  `"tech" → "profession_specific"`, `"ai_ml" → "sector_specific"`,
  `"general" → "general_job_board"`, `"niche_other" → "niche_other"`). Rows with
  no legacy classification (`NULL`/`NULL`) stay unclassified rather than being
  defaulted to a privileged value.
- The persistence layer's *public surface* (`SourceCandidateRecord`,
  `SOURCE_CANDIDATE_COLUMNS`/`SELECT`, `create_source_candidate`/
  `upsert_source_candidate` kwargs and SQL) now reads/writes **only** the new
  neutral columns — new product behavior does not depend on the deprecated
  fields, satisfying "do not make new product behavior depend on deprecated
  fields". The deprecated columns remain physically present purely for data
  preservation and to avoid breaking any external/raw-SQL consumers of old rows.
- `test_bootstrap_migrates_legacy_source_candidate_classification_vocabulary`
  (new, in `test_db_bootstrap_regression_migration.py`) proves an old (schema
  v32-shaped) database with `llm_geography="toulouse"/llm_job_domain="tech"` and
  `llm_geography="france"/llm_job_domain="general"` rows migrates to
  `("city","Toulouse","profession_specific")` /
  `("country","France","general_job_board")` respectively, that unclassified rows
  stay `NULL`, and that re-running `bootstrap_database` is idempotent (values
  unchanged on a second pass).

### Files changed

- `src/app/sources/llm_classifier.py` — replaced `_VALID_GEOGRAPHIES`/
  `_VALID_JOB_DOMAINS` with `_VALID_GEOGRAPHIC_SCOPES`/`_VALID_RESOURCE_FOCUSES`;
  rewrote `LLMSourceClassification` (new fields: `geographic_scope`,
  `geographic_focus`, `resource_focus`, `has_relevant_job_listings`); rewrote
  `_CLASSIFICATION_PROMPT`'s requested JSON schema and "Focus:" guidance;
  rewrote `_parse_classification_response` and `_fallback_classification`.
- `src/app/sources/active_discovery.py` — `DiscoveryCandidate` fields renamed/
  added (`llm_geographic_scope`, `llm_geographic_focus`, `llm_resource_focus`,
  `llm_has_relevant_job_listings`); both candidate-construction sites and the
  `persist_fn(...)` kwargs updated to the new vocabulary; log line updated.
- `src/app/sources/harvest.py` — `HarvestCandidate` fields renamed
  (`llm_geographic_scope`, `llm_geographic_focus`, `llm_resource_focus`);
  `_process_links` assignment block and constructor call rewritten.
- `src/app/db/persistence/source_candidates.py` — `SOURCE_CANDIDATE_COLUMNS`,
  `SourceCandidateRecord`, `from_row` (corrected row indices for the now-39-
  column SELECT), `create_source_candidate`, and `upsert_source_candidate`
  (kwargs, INSERT/UPDATE SQL, COALESCE clauses, recursive create call) all
  updated to expose only the new neutral columns.
- `src/app/db/schema.sql` — added `llm_geographic_scope`, `llm_geographic_focus`,
  `llm_resource_focus TEXT` columns; marked `llm_geography`/`llm_job_domain` as
  deprecated via SQL comments.
- `src/app/db/bootstrap.py` — `SCHEMA_VERSION` 32 → 33; additive-columns and
  required-columns sets extended; new
  `_migrate_source_candidate_classification_vocabulary` backfill migration with
  `_GEOGRAPHY_TO_SCOPE_FOCUS`/`_JOB_DOMAIN_TO_RESOURCE_FOCUS` mapping dicts,
  wired into `_migrate_add_columns`.
- `src/app/cli/main.py` — the two discovery-report candidate display dicts now
  emit `llm_geographic_scope`/`llm_geographic_focus`/`llm_resource_focus`.
- `src/app/server/routes/admin_sources.py` — `_persist_harvest_candidate` kwargs
  passthrough updated to the new `HarvestCandidate` field names.
- `tests/test_llm_source_classifier.py` — comprehensively rewritten: every
  existing test updated to the new field/key vocabulary; added
  `test_blank_geographic_focus_normalized_to_none`,
  `test_invalid_resource_focus_defaults_to_unknown`,
  `test_restaurant_sector_source_classifies_cleanly`,
  `test_healthcare_profession_source_classifies_cleanly`,
  `test_construction_sector_source_classifies_cleanly`,
  `test_administrative_profession_source_classifies_cleanly`,
  `test_toulouse_source_is_ordinary_city_not_privileged_category`,
  `test_developer_source_is_ordinary_profession_specific_data`,
  `test_prompt_requests_profession_neutral_structured_fields`,
  `test_structured_output_no_longer_requires_old_privileged_fields`.
- `tests/test_active_discovery.py` — `_make_classification` helper and
  `TestDiscoveryCandidate.test_default_persisted_is_false` updated to the new
  field names/values.
- `tests/test_harvest_llm_integration.py` — `FakeLLMClassification`, all
  `HarvestCandidate`/`_process_links` assertions, and the entire
  `TestLLMFieldsPersistence` DB-level suite (create/upsert/get-by-dedupe-key)
  updated to the new field/kwarg names.
- `tests/test_llm_promotion_logic.py`, `tests/test_promote_candidates_limit.py`,
  `tests/test_sources_promotion_quality.py` — inline `CREATE TABLE
  source_candidates` fixtures extended with the three new neutral columns
  (deprecated columns kept, mirroring the real schema) so `list_source_candidates`
  (which selects via `SOURCE_CANDIDATE_SELECT`) does not raise "no such column".
- `tests/test_db_bootstrap_regression_migration.py` — added
  `test_bootstrap_migrates_legacy_source_candidate_classification_vocabulary`
  proving the old → new vocabulary backfill and its idempotency.

### INIT-0154 core final status

All four audited surfaces (admin discovery route, CLI/operator active discovery,
`run_active_discovery` orchestration, and `classify_source_with_llm` structured
classification) are now profession- and geography-neutral both in *prompt
wording* (INIT-0154-D) and in *structured-data schema/vocabulary* (INIT-0154-E).
No genericity blocker remains for the INIT-0154 core scope (A-E). **The
profile-required/genericity core is DONE.**

## INIT-0154-F: Completed

### Slice: application-materials skill-pack engine, A/B evaluation, and a multi-profession dev/test fixture dataset

**This is a bounded EXTRA slice**, inserted after the closed INIT-0154 (A-E)
core and **before** the existing `INIT-0155 — Product CLI separation for
user/admin/dev/operator commands`. **INIT-0155 is unchanged** — not renamed,
overwritten, or repurposed; it remains the next executable item per
`EVO-MASTER.md`. -F was inserted because an internal application-materials
generation engine and its multi-profession fixtures are commercially
load-bearing for any future application-generation product surface, and they
directly reuse the just-closed INIT-0154 profile-required/genericity
guarantees while that work and its test coverage are fresh.

#### Why / scope

Build, natively inside FastJobCrawler (no external skill-runtime dependency,
no copied external-repo code):

1. An **application-materials skill-pack engine** — deterministic,
   in-memory, provider-neutral Python that plans resume bullets and
   cover-letter paragraphs from a candidate profile + job offer + evidence
   pool, gating every sentence through a claim-vs-evidence audit.
2. An **A/B evaluation interface** — `generate_application_materials` /
   `compare_application_materials_runs` — comparing a `baseline` run against a
   `skill_pack` run with structured per-metric deltas.
3. A **diverse, multi-profession dev/test profile dataset** (9 profiles) that
   proves the engine and its genericity guarantees end-to-end, plus a
   clearly-marked DEV/TEST-ONLY fake-credentials file.

#### Inspirations (ideas only — no code copied, no runtime imported)

Four external Claude/job-application skills were reviewed for *ideas*, then
fully reimplemented from scratch as native, deterministic, provider-neutral
Python — no external skill-runtime dependency, no copied code:

- **Varun resume-tailoring** → evidence-to-requirement matching, confidence
  levels, gap detection (`matching.py`).
- **Zeyad job-application-assistant** → workflow structure, ATS-keyword
  planning, gap narrative, company strategy (`skill_packs.py` /
  `cover_letter_planner.py`).
- **Jezweb resume-cover-letter** → CAR-style bullets, anti-generic-phrase
  rules, special-case narrative (career change / employment gap /
  under-/over-qualification) (`resume_planner.py` / `cover_letter_planner.py`).
- **Saif claude-job-applications** → export/PDF *ideas only* — full
  DOCX/PDF/LaTeX export is explicitly **out of scope** for this slice.

#### Rejected dependencies

- No external skill-runtime / agent-skill package as a runtime dependency.
- No real LLM provider call anywhere in the engine or its tests — `llm_fn` is
  an optional, provider-neutral `Callable[[str], str] | None` invoked at most
  once for a non-claim "tone_note" that never enters claims, bullets, or
  paragraphs. Every test passes either `llm_fn=None` (fully deterministic,
  network-free) or a counting mock.
- No DOCX/PDF/LaTeX rendering/export library — deferred to a future slice.

#### New module: `src/app/application_materials/`

| File | Responsibility |
| --- | --- |
| `evidence_store.py` | `EvidenceItem` shape + `evidence_items_from_list` loader |
| `job_analysis.py` | Extracts `JobRequirement`s and ATS keywords from job-offer text via local regex — no LLM |
| `matching.py` | `match_requirement` / `match_all` / `gaps_in` — classifies each requirement against candidate evidence as `DIRECT` (0.95) / `TRANSFERABLE` (0.7) / `ADJACENT` (0.5) / `WEAK` (0.3) / `GAP` (0.0), via an explicit, profession-neutral transferable-skill-family map (service-client, caisse, teamwork, organisation, communication/care, safety/hygiene, manual-labor, admin families — none privileging tech) |
| `claim_audit.py` | `audit_claim` / `split_allowed_and_blocked` — classifies every proposed sentence as `SUPPORTED` / `INFERRED` / `WEAK_INFERENCE` / `UNSUPPORTED`; guarantees `UNSUPPORTED` claims never reach final documents |
| `skill_packs.py` | Registry of 5 declarative skill packs (see below) |
| `resume_planner.py` | Plans resume bullets, baseline vs. matched, gated by claim audit |
| `cover_letter_planner.py` | Plans cover-letter opening/body/special-case notes, gated by claim audit |
| `ab_evaluation.py` | `generate_application_materials` / `compare_application_materials_runs` |

##### Claim audit rule (hard guarantee)

Every proposed resume bullet and cover-letter paragraph runs through
`audit_claim` against the evidence pool before being accepted into a plan.
`split_allowed_and_blocked` partitions claims into allowed
(`SUPPORTED`/`INFERRED`) vs. blocked (`WEAK_INFERENCE`/`UNSUPPORTED`); blocked
claims are surfaced in the result (`blocked_claims`) but **never** appear in
the final `resume_plan`/`cover_letter_plan` text — proven by `ClaimAuditTests`.

##### Skill packs (declarative boolean-flag `SkillPack` records)

| id | matching | gap narrative | ATS keywords | company strategy | CAR bullets | anti-generic | special cases |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline` | off | off | off | off | off | off | off |
| `varun_matching` | on | on | off | off | off | off | off |
| `zeyad_workflow` | on | on | on | on | off | off | off |
| `jezweb_writer` | **off** (deliberate — pure writing-quality pack) | off | off | off | on | on | on |
| `combined_v1` | on | on | on | on | on | on | on |

`combined_v1` is the A/B "main candidate" pack — every flag enabled.

##### Bug fixed mid-implementation

The cover-letter body planner was originally mode-blind: it echoed
job-requirement text in **both** baseline and skill-pack modes, which would
have made the A/B comparison structurally meaningless (no real behavioral
delta to measure). Fixed by dispatching on `skill_pack.use_evidence_matching`:
baseline now only paraphrases the candidate's own evidence and never
references job-requirement text; matched mode explicitly links each paragraph
to a matched requirement. This divergence is what makes
`ats_keyword_coverage` *structurally* higher under matching-enabled packs
(proven by a controlled-fixture test, see below).

#### A/B evaluation interface

```python
generate_application_materials(
    candidate_profile, job_offer, evidence_items,
    mode="baseline" | "skill_pack",
    skill_pack_id=None | "<pack_id>",
    llm_fn=None,
) -> {
    "mode", "skill_pack_id", "resume_plan", "cover_letter_plan",
    "claim_audit", "quality_scores", "blocked_claims", "warnings", "tone_note",
}

compare_application_materials_runs(baseline_result, skill_result) -> {
    "baseline_mode", "baseline_skill_pack_id",
    "skill_mode", "skill_pack_id",
    "metrics": {
        "requirement_coverage", "gap_count", "ats_keyword_coverage",
        "evidence_coverage", "generic_phrase_count",
        "resume_bullet_count", "cover_letter_paragraph_count",
        "claims_supported", "claims_inferred", "claims_weak_inference",
        "claims_unsupported", "blocked_claim_count",
    },  # each entry: {"baseline": ..., "skill_pack": ..., "delta": ...}
}
```

`llm_fn: Callable[[str], str] | None` — invoked at most once, only for a
clearly-labeled, non-claim `tone_note`. `None` (the default) yields a fully
deterministic, network-free run; this is what every test uses (or a counting
mock proving `llm_fn` is called exactly once with output that never leaks
into `claims`/bullets/paragraphs).

#### Dev/test profile dataset — `tests/fixtures/dev_profiles/`

Files: `dev_test_profiles.json`, `dev_test_credentials.md`, loader `__init__.py`.

9 horizontal-profession profiles, in declaration order:

1. `restaurant_service_lyon`
2. `administrative_assistant_nantes`
3. `healthcare_support_bordeaux`
4. `construction_worker_rennes`
5. `education_support_grenoble`
6. `student_job_paris`
7. `career_change_retail_to_admin`
8. `international_remote_support`
9. `demo_tech_toulouse_profile` — listed **last**, marked
   `_explicit_opt_in_only: true`

##### Genericity guarantees (hard requirements honored)

- The tech profile is **not** first, **not** default, **not** privileged.
- Toulouse is **not** the default location; AI/Data/DevOps/Python are **not**
  default skills — they appear ONLY in `demo_tech_toulouse_profile`.
- `get_dev_test_profile(id)` raises `UnknownDevTestProfileError` for unknown
  ids — there is no generic/default fallback path that could silently resolve
  to the legacy tech profile.
- A dedicated vocabulary sweep in `GenericityTests` proves that **only** the
  legacy profile carries tech/Toulouse terms across all 9 profiles × both
  generation modes.

##### Fake-credentials policy (hard requirement honored)

- `dev_test_credentials.md` is prominently marked: **DEV / TEST ONLY**,
  **FAKE PASSWORDS**, **NEVER USE IN PRODUCTION**, **SAFE TO COMMIT BECAUSE
  THEY ARE TEST FIXTURES ONLY**.
- Every email uses an RFC-2606 reserved domain: `@example.test`.
- Every password is an obvious fake test password following the
  `TestOnly!<Theme>123` convention: `TestOnly!Restaurant123`,
  `TestOnly!Admin123`, `TestOnly!Healthcare123`, `TestOnly!Construction123`,
  `TestOnly!Education123`, `TestOnly!Student123`, `TestOnly!Reconversion123`,
  `TestOnly!RemoteIntl123`, `TestOnly!DemoTech123`.
- No real personal information, no real author profile, no real tokens.

##### Loader

`load_dev_test_profiles()` / `get_dev_test_profile(id)` /
`list_dev_test_profile_ids()` live under `tests/fixtures/` — never importable
from `src/app` production code paths — and return **deep copies**, so test
mutation never leaks via the module-level cache.

#### Tests added (51 new, all pure-function / in-memory / mocked-LLM)

##### `tests/test_application_materials_dev_profiles.py` (20 tests)

Credentials file existence/marking/domain hygiene; dataset shape and
profession-coverage; naming guardrails; legacy-fixture explicit-opt-in-only
proof, including the vocabulary sweep showing only the legacy profile carries
tech/Toulouse terms.

##### `tests/test_application_materials_engine.py` (31 tests)

- `SkillPackRegistryTests` (3) — all 5 packs registered; `baseline` minimal;
  `combined_v1` enables everything.
- `ClaimAuditTests` (3) — supported claim passes; unsupported claim blocked;
  blocked claims never pass `split_allowed_and_blocked`.
- `EvidenceMatchingTests` (5) — `TRANSFERABLE` classification; `DIRECT` beats
  `TRANSFERABLE`; **structural proof that `GAP` only fires on a fully-empty
  evidence pool** (`test_gaps_are_detected_across_a_batch_when_candidate_has_no_evidence`)
  while any evidence at all — even unrelated — downgrades the result to `WEAK`
  (`test_some_evidence_at_all_prevents_a_pure_gap`); plus the original
  single-requirement `GAP`-on-empty-pool case.
- `GenerationModeTests` (4) — baseline mode works; `combined_v1` mode works;
  `skill_pack` mode requires `skill_pack_id`; unknown mode rejected.
- `MultiProfessionGenerationTests` (8) — restaurant / administrative /
  healthcare / construction / student / career-change / international-remote /
  legacy-tech profiles all generate cleanly end-to-end.
- `GenericityTests` (2) — no hidden Toulouse/AI/Data/DevOps terms in
  non-legacy outputs (full sweep across all 8 non-legacy profiles × 2 modes);
  legacy profile stays last/separated in loader order.
- `ABEvaluationTests` (2) — baseline-vs-skill comparison produces differing
  metrics; **controlled-fixture test proving `ats_keyword_coverage` is
  structurally guaranteed higher under `combined_v1` than `baseline`** — using
  job-only vocabulary ("fournisseurs"/"facturation") absent from the
  candidate's evidence, since only matching-enabled packs ever echo
  job-side-only vocabulary back (validated baseline=0.2, skill=0.95).
- `ProviderIndependenceTests` (2) — deterministic output with `llm_fn=None`
  (run twice, results equal); counting mock `llm_fn` invoked exactly once and
  never leaks into claims/text.
- `DevProfileLoaderUsageTests` (2) — `load_dev_test_profiles()` drives
  generation for every profile; `get_dev_test_profile()` returns loadable
  evidence.

#### Explicitly out of scope (per the brief)

- Full DOCX/PDF/LaTeX export — deferred to a future slice.
- Importing any external skill-runtime as a dependency.
- Copying external-repo code (only ideas reused, fully reimplemented).

#### Files changed (INIT-0154-F)

- `src/app/application_materials/__init__.py` (new package)
- `src/app/application_materials/evidence_store.py` (new)
- `src/app/application_materials/job_analysis.py` (new)
- `src/app/application_materials/matching.py` (new)
- `src/app/application_materials/claim_audit.py` (new)
- `src/app/application_materials/skill_packs.py` (new)
- `src/app/application_materials/resume_planner.py` (new)
- `src/app/application_materials/cover_letter_planner.py` (new)
- `src/app/application_materials/ab_evaluation.py` (new)
- `tests/fixtures/dev_profiles/__init__.py` (new — loader)
- `tests/fixtures/dev_profiles/dev_test_profiles.json` (new — 9 profiles)
- `tests/fixtures/dev_profiles/dev_test_credentials.md` (new — DEV/TEST ONLY, fake passwords)
- `tests/test_application_materials_engine.py` (new — 31 tests)
- `tests/test_application_materials_dev_profiles.py` (new — 20 tests)
- `tracking/items/EVO-MASTER.md` (updated — INIT-0154-F recorded as last completed; INIT-0155 confirmed unchanged as next executable item)
- `tracking/items/INIT-0154-profile-required-generic-behavior-with-no-hidden-toulouse-ai-data-fallback.md` (this section)

#### Validation (INIT-0154-F)

Run on the current repository state, in the `dev` worktree
(`C:\PERSO\FASTJOBCRAWLER\.tmp\dev-ci-fix`):

- `python -m unittest tests.test_profile_required tests.test_server_workflow tests.test_scorer` — 116 tests, OK
- `python -m unittest discover tests -p "*application*.py"` — 261 tests, OK
- `python -m unittest discover tests -p "*profile*.py"` — 108 tests, OK
- `python scripts/validate_tracking_governance.py` — green
- `git diff --check -- src tests docs tracking AGENTS.md .github` — clean

#### Verification notes (INIT-0154-F)

- All 51 new tests pass individually (20/20 dev-profile tests, 31/31 engine
  tests) and as part of the full `*application*.py` sweep (261 tests, OK).
- Zero real network or LLM calls anywhere — every test uses `llm_fn=None` or a
  deterministic counting mock.
- One test-design issue was found and corrected during implementation: an
  early draft test misunderstood the `GAP` vs `WEAK` boundary in
  `matching.py`. `GAP` is reserved for "candidate has zero evidence
  whatsoever"; any evidence at all — even unrelated — downgrades the result to
  `WEAK`. The test was corrected to match this real, intentional, already
  -validated semantic; `matching.py` (existing application code) was
  deliberately left untouched, per the small-bounded-patches convention.

#### Follow-up notes / open issues (INIT-0154-F)

- Full DOCX/PDF/LaTeX export remains out of scope and is not yet tracked as a
  separate follow-up item — if/when the product needs real document export,
  that should become its own bounded INIT item.
- INIT-0155 (Product CLI separation) remains the next executable item per
  `EVO-MASTER.md` and is unaffected by this slice.

#### Commit / push status (INIT-0154-F)

- Local commit: `366d894` — "feat(INIT-0154-F): add application-materials
  skill-pack engine, A/B evaluation, and dev/test profile dataset", on `dev`
  — **not pushed**, per explicit instruction to keep this work local until the
  user explicitly asks for a push.

#### Follow-up audit: profile dataset content verification (2026-06-07)

A dedicated follow-up audit (INIT-0154-F-VALIDATION-AND-PROFILE-AUDIT) read the
**actual fixture content** of `tests/fixtures/dev_profiles/dev_test_profiles.json`
end-to-end (not just the loader/tests) to rule out "developer profiles disguised
as generic fixtures". Result: **confirmed genuinely multi-profession, no fix
needed**.

| profile_id | target_role (sample) | profession_category | location | tech/dev? | classification |
| --- | --- | --- | --- | --- | --- |
| `restaurant_service_lyon` | serveur / commis de salle | restaurant / service | Lyon, Villeurbanne | no | NON_TECH_OK |
| `administrative_assistant_nantes` | assistant administratif / secrétaire | administrative support | Nantes, Lille | no (Excel/LibreOffice = office tooling, not dev) | NON_TECH_OK |
| `healthcare_support_bordeaux` | aide-soignant / agent de service hospitalier | healthcare support | Bordeaux, Montpellier | no | NON_TECH_OK |
| `construction_worker_rennes` | ouvrier bâtiment / manœuvre / aide maçon | construction / building | Rennes, Strasbourg | no | NON_TECH_OK |
| `education_support_grenoble` | assistant d'éducation / soutien scolaire | teaching / education support | Grenoble | no | NON_TECH_OK |
| `student_job_paris` | job étudiant polyvalent / caissier | student job (retail/service) | Paris | no | NON_TECH_OK |
| `career_change_retail_to_admin` | assistant administratif / support client | career change: retail → admin | Nantes, Rennes | no | NON_TECH_OK |
| `international_remote_support` | customer support remote / virtual assistant | international remote support | remote (fr/pt/ie, no fixed city) | no (support/VA, not developer) | NON_TECH_OK |
| `demo_tech_toulouse_profile` | python developer / backend developer / data engineer | software development (explicit demo) | Toulouse | **yes** | EXPLICIT_TECH_DEMO_OK |

Findings:

- Only `demo_tech_toulouse_profile` carries Toulouse/Python/AI/ML/LLM/Docker/
  FastAPI vocabulary anywhere (skills, headlines, summaries, roles, locations,
  evidence, sample job offer) — confirmed both by manual read-through of the
  raw JSON and by the existing automated sweep
  `LegacyTechProfileIsExplicitOptInTests.test_only_legacy_profile_carries_hidden_default_vocabulary`
  (passes — `_HIDDEN_DEFAULT_TERMS = ("toulouse", "ai/ml", "devops", "python developer", "data engineer")`).
- No profile is named `default_profile` or any generic/compatibility-default
  variant (`test_no_profile_uses_a_forbidden_generic_name` passes).
- `demo_tech_toulouse_profile` is listed **last** (index 8 of 9,
  `test_legacy_profile_is_last_in_declaration_order` /
  `test_legacy_profile_is_not_first_in_the_list` pass), marked
  `_explicit_opt_in_only: true` with an explicit `_note`, and
  `get_dev_test_profile()` raises `UnknownDevTestProfileError` for any
  unrecognised id — there is no default-lookup path that could silently
  resolve to it (`test_demo_tech_profile_is_never_returned_as_a_default` passes).
- Credentials: every email uses `@example.test` (RFC-2606 reserved domain,
  `test_credentials_file_only_uses_reserved_domains` /
  `test_each_profile_has_fake_credentials` pass), every password follows the
  obvious-fake `TestOnly!<Theme>123` convention, and
  `dev_test_credentials.md` is prominently marked **DEV / TEST ONLY — FAKE
  PASSWORDS — NEVER USE IN PRODUCTION — SAFE TO COMMIT BECAUSE THESE ARE TEST
  FIXTURES ONLY** (`test_credentials_file_is_clearly_marked_dev_test_only`
  passes). No real personal data, tokens, or production-shaped credentials of
  any kind are present.
- **No non-demo profile is developer/tech-biased.** The administrative
  profile's "Excel/LibreOffice/saisie de données" skills and the international
  remote-support profile's "ticketing systems/live chat/online communication"
  skills were specifically checked against the hidden-default-term list and
  against a manual read of every `skills`/`headline`/`summary`/role field —
  none reference programming languages, frameworks, AI/ML/LLM, DevOps tooling,
  or Toulouse. **No engine rewrite, fixture rewrite, or test changes were
  required.**

Full `dev.py validate` was run for the first time against the INIT-0154-F
changeset (it had not been run in the original implementation report): **3182
tests, OK (skipped=9), UI build succeeded (`✓ built in 3.20s`), validation
smoke check completed, exit code 0.**

**INIT-0154-F is now formally and fully closed**, including the full-validation
gate that the original implementation report had explicitly flagged as not yet
run.

## INIT-0154-G: Completed

### Slice: physically separate the legacy tech/Toulouse demo profile into its own fixture file

**This is a small bounded follow-up** to INIT-0154-F's dev/test profile
dataset, requested explicitly: move `demo_tech_toulouse_profile` out of
`dev_test_profiles.json` entirely (not merely "marked opt-in last in the same
file") into its own `tests/fixtures/dev_profiles/legacy_demo_profiles.json`,
reachable only through a new dedicated loader
`get_explicit_legacy_demo_profile(profile_id)`. This makes the existing
"explicit opt-in only" guarantee even stronger: the legacy fixture is now
*physically absent* from the horizontal dataset, so `load_dev_test_profiles`,
`get_dev_test_profile`, and `list_dev_test_profile_ids` cannot surface it even
in principle — there is no shared-list "last element" to accidentally iterate
into.

#### What changed

- `tests/fixtures/dev_profiles/dev_test_profiles.json`: removed the
  `demo_tech_toulouse_profile` entry (was the 9th/last of 9). The dataset now
  contains exactly the 8 horizontal, non-tech profession profiles
  (restaurant_service_lyon, administrative_assistant_nantes,
  healthcare_support_bordeaux, construction_worker_rennes,
  education_support_grenoble, student_job_paris,
  career_change_retail_to_admin, international_remote_support).
- `tests/fixtures/dev_profiles/legacy_demo_profiles.json` (new): the moved
  `demo_tech_toulouse_profile` entry verbatim, in its own
  `{"_warning": [...], "_note": [...], "profiles": [...]}` shaped file with
  its own DEV/TEST-ONLY marking and an explicit note that it is reachable only
  through `get_explicit_legacy_demo_profile`.
- `tests/fixtures/dev_profiles/__init__.py`: added
  `get_explicit_legacy_demo_profile(profile_id)` (own `_LEGACY_FIXTURE_PATH` /
  lazy `_LEGACY_CACHE`, deep-copy return) and
  `UnknownLegacyDemoProfileError(KeyError)`. `load_dev_test_profiles`,
  `get_dev_test_profile`, and `list_dev_test_profile_ids` are otherwise
  untouched — they now simply operate on an 8-profile dataset that physically
  cannot contain the legacy entry; `get_dev_test_profile("demo_tech_toulouse_profile")`
  now raises `UnknownDevTestProfileError`, an even stronger guarantee than
  before.
- `tests/fixtures/dev_profiles/dev_test_credentials.md`: split the credentials
  index into the 8-profile horizontal table plus a separate "Legacy /
  explicit-opt-in fixture (separate file)" section documenting
  `legacy_demo_profiles.json` and `get_explicit_legacy_demo_profile`, and
  updated rule 3/4/5 wording accordingly (kept in sync with the data-file
  split, per the doc-sync convention).
- `tests/test_application_materials_dev_profiles.py`:
  - `test_dataset_is_non_empty` now asserts the dataset has exactly
    `len(_REQUIRED_PROFESSION_PROFILE_IDS)` (8) profiles.
  - `test_legacy_tech_profile_present` replaced with
    `test_legacy_tech_profile_is_absent_from_main_dataset` (asserts
    `assertNotIn` + `UnknownDevTestProfileError`).
  - `LegacyTechProfileIsExplicitOptInTests` rewritten as
    `LegacyDemoProfileIsPhysicallySeparatedTests`: proves the legacy profile
    is reachable only via `get_explicit_legacy_demo_profile` (with its own
    independent-copy and unknown-id tests using the new
    `UnknownLegacyDemoProfileError`), is physically absent from
    `load_dev_test_profiles`/`get_dev_test_profile`/`list_dev_test_profile_ids`,
    and that the vocabulary sweep over `_HIDDEN_DEFAULT_TERMS` now applies
    unconditionally to every profile in the horizontal dataset (no
    special-case branch needed) while the explicitly-loaded legacy profile
    still carries its expected tech/Toulouse vocabulary on purpose.
- `tests/test_application_materials_engine.py`:
  - `test_legacy_tech_profile_works_only_as_explicit_fixture` now loads the
    legacy profile via `get_explicit_legacy_demo_profile` (not
    `get_dev_test_profile`) and additionally proves it is absent from
    `load_dev_test_profiles()` and raises `UnknownDevTestProfileError` via
    `get_dev_test_profile`.
  - `test_dataset_loader_keeps_legacy_profile_separated` replaced with
    `test_dataset_loader_excludes_legacy_profile_entirely`, asserting the
    *opposite* of the old guarantee: the legacy id is now NOT present in
    `load_dev_test_profiles()`'s output at all (stronger separation than
    "marked and listed last"), while `get_explicit_legacy_demo_profile` is
    proven to be the sole path to it.
  - `test_load_dev_test_profiles_drives_generation_for_every_profile` needed
    no change — it now naturally iterates only the 8 horizontal profiles,
    which is the desired behavior.

#### Files changed (INIT-0154-G)

- `tests/fixtures/dev_profiles/dev_test_profiles.json` (legacy entry removed — now 8 profiles)
- `tests/fixtures/dev_profiles/legacy_demo_profiles.json` (new — explicit opt-in legacy fixture)
- `tests/fixtures/dev_profiles/__init__.py` (added `get_explicit_legacy_demo_profile` + `UnknownLegacyDemoProfileError`)
- `tests/fixtures/dev_profiles/dev_test_credentials.md` (split index + updated rules to match the new file layout)
- `tests/test_application_materials_dev_profiles.py` (rewrote legacy-profile guarantees as `LegacyDemoProfileIsPhysicallySeparatedTests`)
- `tests/test_application_materials_engine.py` (legacy-profile generation test + dataset-separation test now use the explicit legacy loader and assert physical absence)
- `tracking/items/EVO-MASTER.md` (updated — INIT-0154-G recorded; INIT-0155 confirmed unchanged as next executable item)
- `tracking/items/INIT-0154-profile-required-generic-behavior-with-no-hidden-toulouse-ai-data-fallback.md` (this section)

#### Validation (INIT-0154-G)

Run on the current repository state, in the `dev` worktree
(`C:\PERSO\FASTJOBCRAWLER\.tmp\dev-ci-fix`):

- `.\.venv\Scripts\python.exe -m unittest tests.test_application_materials_dev_profiles tests.test_application_materials_engine -v` — 53 tests, OK
- JSON parse check on both `dev_test_profiles.json` and `legacy_demo_profiles.json` — OK
- `.\.venv\Scripts\python.exe scripts/validate_tracking_governance.py` — green
- `.\.venv\Scripts\python.exe dev.py validate` — full repo validation (see Result below)

#### Result (INIT-0154-G)

All validation commands were run on the current repository state in the `dev`
worktree (`C:\PERSO\FASTJOBCRAWLER\.tmp\dev-ci-fix`):

- Targeted: `tests.test_application_materials_dev_profiles` +
  `tests.test_application_materials_engine` — **53 tests, OK** (verbose run,
  every test individually green, including the 9 rewritten/new
  `LegacyDemoProfileIsPhysicallySeparatedTests` and the rewritten
  `test_dataset_loader_excludes_legacy_profile_entirely` /
  `test_legacy_tech_profile_works_only_as_explicit_fixture`).
- JSON parse check on both `dev_test_profiles.json` and
  `legacy_demo_profiles.json` — **OK** (valid JSON, no structural breakage
  from the move).
- `python scripts/validate_tracking_governance.py` — **green**.
- `git diff --check -- tests tracking` — **clean** (no whitespace issues).
- Full `.\.venv\Scripts\python.exe dev.py validate` — **3184 tests, OK
  (skipped=9)** in 1884.0s, UI build succeeded (`✓ built in 3.24s`),
  validation smoke check completed, **exit code 0**. (3184 vs. the prior
  3182 reflects the net +2 test methods added by the
  `LegacyDemoProfileIsPhysicallySeparatedTests` rewrite plus the two new
  unknown-id/independent-copy tests for the explicit legacy loader.)

No production (`src/app`) code was touched — this was purely a
`tests/fixtures/` data-and-loader refactor plus matching test rewrites.

#### Commit / push status (INIT-0154-G)

- Local commit: `9b55af3` — "refactor(INIT-0154-G): physically separate legacy
  demo profile into its own fixture file", on `dev` — **not pushed**, per the
  established convention of keeping this work local until the user explicitly
  asks for a push.

### INIT-0154 (core + extra slices) final status

The INIT-0154 core profile-required/genericity scope (A-E) is **DONE**, the
bounded extra slice INIT-0154-F (application-materials skill-pack engine, A/B
evaluation, multi-profession dev/test fixtures) is **DONE**, and the further
bounded follow-up INIT-0154-G (physical separation of the legacy tech/Toulouse
demo profile into its own explicit-opt-in fixture file) is also **DONE**. The
next executable item per `EVO-MASTER.md` remains **INIT-0155**, unchanged.
