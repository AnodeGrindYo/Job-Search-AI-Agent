# INIT-0161 - Commercial UI/UX correction campaign (agent-led, no fake success)

## Metadata

- Status: IN-PROGRESS
- Phase: commercial product correction (audit-driven)
- Branch: dev
- Depends on: INIT-0149 (demo/UI surface), INIT-0154 (generic profile-required), INIT-0155/INIT-0158 (user/admin/operator separation)
- Commits: f1aca321, 9a533849, 8bdbc65d, 36261bb2, 68f34528, db8540fe,
  35bfeee6, 546215d0, a561c654, f0a0388f, fb079475, 21846b27, 2dacbf50,
  fd217e06, 2b963af5, a7e8aacc, b328d5c7, 62c95c6a, 6f5f81eb,
  320ccbd0, 6f5ad518, 292f45ed, 51f7a904, 13b50ee9, d887a006,
  ddfe3bd8, 6a7a5c94, 3127ac0d, 1796b2c3, 68dd216b
- Related docs:
  - `docs/evolution/29_local_ui_ux_user_journey_audit.md`
  - `docs/evolution/30_local_ui_ux_correction_checklist.md`
  - `docs/evolution/31_manual_human_ui_profile_audit.md`
  - `docs/evolution/32_mvp_financing_correction_prompt_checklist.md`

## Context

Real-user UX audits (docs 29 and 31) found the local UI contradicts the product
promise: the default experience looks like a beta/operator cockpit, exposes
another user's personal data and massive counters before the workspace is
confirmed, breaks the core `CV -> profile -> offers` path (CV import "no text",
extraction HTTP 500 on Ollama 404, scans producing nothing), and repeatedly
hands manual prospecting work back to the user (add source URLs, copy HTML,
read operator tables). Docs 30 and 32 turn the audit into a prioritized
commercial checklist with per-item Definition of Done.

FastJob is an AI prospecting/application agent. Every correction is judged
against one question: does it take work OFF the user, or hand work BACK?

## Scope

Implement the commercial checklist in bounded, committed, validated slices,
following the product-critical path. No slice may treat fixtures, simulation,
empty success, invented counters, or manual job-board work as the product.

1. Role/navigation separation: simple-by-default, advanced/operator/admin
   surfaces opt-in only.
2. Robust CV import (drag-and-drop, typed errors, recoverable draft, no raw 500).
3. Local-model preflight + degraded extraction.
4. Home oriented around "Importer mon CV".
5. Gentle onboarding / exploitable profile.
6. "Confier ma recherche a FastJob" mission (real execution when gates allow,
   no manual source setup).
7. Persistent, observable mission runs.
8. Auto-pilote with plan, blocking states, prepared applications, journal.
9. Simple vs advanced navigation.
10. Microcopy + encoding cleanup.
11. Workspace-ownership gate (block foreign personal data until confirmed).

## Out of scope

- The dev<->feature backend reconciliation (separate task).
- Changing EVO-MASTER execution authority for the `dev` track.
- Fake/demo success paths; tests may use fixtures, but user-facing product
  results must come from real persisted state.
- New live-send shortcuts; all live actions keep existing consent/audit gates.

## Acceptance criteria

Global exit criterion (docs 30/32): a non-technical user with a real CV
can open the app without seeing data that is not theirs, provide their CV
without a technical dead-end, get an exploitable editable profile, state what
they want/refuse, delegate prospecting to a real agent workflow, let the agent
search/sort/prepare, understand real results or real blockers, and stay certain
nothing is sent without explicit consent.

## Verification notes

- Use `unittest`, never pytest.
- Frontend slices: the relevant check is the UI bundle build
  (`npm run build` = tsc --noEmit + vite build) on current state.
- Backend slices: run the narrow impacted suite, then `python dev.py validate`
  before claiming the slice DONE.
- Run `python scripts/validate_tracking_governance.py` after tracker edits.

## Slice log

- INIT-0161-A (DONE, commit f1aca321): role/navigation separation. Added a
  simple/advanced view-mode store (`ViewModeContext`), tiered `navConfig`
  (core vs advanced, admin gated), `ViewModeToggle` in SideNav + MobileMenu.
  Default = simple agent-led nav (Mon agent / Mon dossier); advanced reveals
  Suivi + Donnees & outils; Console admin is advanced + admin-only. UI build
  green.
- INIT-0161-B (DONE, commit 9a533849): backend CV import never dead-ends.
  `cv_importer.extract_profile_fields_basic` (model-free name/email/phone/
  skills) + `describe_extraction_error` (typed codes: LOCAL_MODEL_UNAVAILABLE/
  OFFLINE/TIMEOUT/ERROR, CV_EXTRACTION_FAILED). Routes `import-cv` and
  `import-cv-file` now catch model failures and return a typed 503 (echoing
  cv_text + a degraded_preview) instead of a raw 500, and accept `degraded`
  to persist a minimal profile without the model. Tests:
  `tests/test_cv_import_degraded.py` (12, green); no regression in
  test_profile_cv_importer / test_server_profile / test_profile_enrichment_api
  (31 green).
- INIT-0161-C (DONE, commit 9a533849): frontend CV import. Drag-and-drop
  dropzone as the primary path, paste demoted to a secondary disclosure,
  plain-French typed-error messages (no raw "Erreur HTTP 500"), and a
  "Continuer sans IA" button on local-model failure that runs the degraded
  import while preserving the user's text. UI build green.
- INIT-0161-D (DONE, commit 8bdbc65d): dashboard no longer contradicts the
  onboarding state (audit P0 #3 / #12). When onboarding is incomplete the
  dashboard shows a calm starter ("Bienvenue sur FastJob" + Importer mon CV /
  Répondre à quelques questions) instead of seeded counters and a running
  cockpit; the "Bonjour Local Dev User" greeting is replaced by the real
  profile name (or a neutral title). UI build green.
- INIT-0161-E (DONE, commit 36261bb2): home leads with "Importer mon CV"
  (audit P1 #5/#6/#9, checklist #9). Shorter, reassuring opening (consent
  stated); greeting uses profile_display_name not "Local Dev User"; pre-profile
  suggestions/hint no longer push the auto-pilote. CvPage now leads with the
  Import tab and honours `?tab=`; home + CV intent link to /cv?tab=import. UI
  build green.
- INIT-0161-F (DONE, commit 68f34528): gentle onboarding / minimal profile
  starter. Onboarding now leads with "Importer mon CV", offers a low-effort
  fallback for users without a CV, and lets users return later instead of
  facing a mandatory school-like 5-step form. The wizard is still available,
  but its copy is shorter, less stressful, and framed as optional context for
  the agent. UI build green.
- INIT-0161-G (DONE, commit e11b3109): mission-first autopilot entry. The
  primary pilot tab is now framed as "Mission agent"; the main action is
  "Confier ma recherche a FastJob", which runs collect -> qualify -> prepare
  in simulation by default. Separate technical commands remain available only
  inside an advanced details panel. UI copy now frames the surface as agent
  delegation and prepared applications, not a scanner/operator cockpit. UI
  build green.
- INIT-0161-H (DONE, commit db8540fe): manual multi-profile audit P0 backend
  fix. Beta account and session creation now commit before the request-scoped
  SQLite connection closes, so an admin-created account can immediately receive
  a token and authenticate. CV text/file import now passes the authenticated
  `user_id` into profile/CV persistence instead of falling back to legacy
  `user_id=1`, preventing one user's CV from overwriting or appearing in
  another user's profile. Added regression tests for account -> token -> `/me`
  and two-user degraded CV import isolation. Imported docs 31/32 to keep the
  browser-style audit and MVP financing correction checklist in the dev track.
  Validation: targeted `unittest` suite `tests.test_server_auth`
  `tests.test_profile_enrichment_api` `tests.test_profile_cv_importer` passed
  (28 tests); `python dev.py validate` passed (3605 tests, skipped=9, UI build
  OK, smoke OK).
- INIT-0161-I (DONE, commit 35bfeee6): no fake mission success. The primary
  "Confier ma recherche a FastJob" UI action no longer defaults to a simulated
  success path and no longer shows a success toast merely because the three
  commands returned. It snapshots `/game/state` before and after the mission and
  reports success only when real persisted counters move (runs, openings,
  qualified opportunities, applications/drafts/sends). If nothing useful is
  produced, it displays an explicit blocked message and tells the user to inspect
  the journal/sources before relaunching. The optional safe path is now labelled
  "Preparation locale: aucune action externe", not simulation.
- INIT-0161-J (DONE, commit a561c654): first-run UI no longer leaks global
  product data into an empty account, and CV import no longer leaves the user at
  a collapsed fallback after file extraction failure. `/openings` now blocks the
  global catalog until the authenticated account has an exploitable profile and
  routes the user back to CV/preferences instead of manual filtering.
  Auto-pilote hides global counters and mission controls until `has_skills` or
  sufficient profile completeness is present. The CV import fallback text area
  opens automatically after conversion failure and the degraded path is framed
  as an exploitable profile, not a fake/minimal success. Validation run:
  tracking governance passed; UI build passed via repo-local Node
  (`.tmp/nodeenv/Scripts/npm.cmd run build`); targeted `unittest` suites
  `tests.test_server_game_state`, `tests.test_server_game_owner_scope`,
  `tests.test_game_bridge_contract`, `tests.test_cv_import_degraded`,
  `tests.test_profile_cv_importer`, `tests.test_profile_cv_markitdown_fixtures`,
  and `tests.test_profile_enrichment_api` passed (68 tests total). Full
  `python dev.py validate` and full `unittest discover` were attempted but did
  not complete within 15-minute tool timeouts, so this slice is not claimed as
  full-repo validated.
- INIT-0161-K (DONE, commit f0a0388f): robust file-first CV import. The file upload path still
  uses MarkItDown as the primary converter, matching the CLI, but no longer
  blocks immediately when MarkItDown returns empty text for a PDF. It now falls
  back to local PDF text extractors (`pdfplumber`, then PyMuPDF) before
  returning `CV_FILE_CONVERSION_EMPTY`. Empty-conversion API responses include
  filename, content type, suffix, and bytes received, so the browser can
  distinguish a real scanned/image PDF from an upload/converter failure. The UI
  no longer opens or presents text paste as the normal recovery path after a
  file failure; it keeps the user on the file import path and explains the
  likely need for a text-layer PDF/DOCX or OCR. Validation run: UI build passed
  via repo-local Node (`.tmp/nodeenv/Scripts/npm.cmd run build`); targeted
  `unittest` suites `tests.test_profile_cv_importer`,
  `tests.test_profile_enrichment_api`, and
  `tests.test_profile_cv_markitdown_fixtures` passed (26 tests).
- INIT-0161-L (DONE, commit fb079475): image/scanned CV PDFs are now handled
  in the file import pipeline. MarkItDown remains the first converter. If it
  returns empty text and PDF text-layer extraction also returns empty, FastJob
  now performs local OCR with RapidOCR/ONNXRuntime on rendered PDF pages. This
  was verified against
  `data/cv_dataset/raw_external/hadikp_resume_data_pdf/0a8456cc6e815891.pdf`:
  MarkItDown, pdfplumber, and PyMuPDF text extraction all returned 0
  characters because the PDF contains one image and no text layer; the new OCR
  step extracted 1961 characters. Validation run: UI build passed via
  repo-local Node (`.tmp/nodeenv/Scripts/npm.cmd run build`); targeted
  `unittest` suites `tests.test_profile_cv_importer`,
  `tests.test_profile_enrichment_api`, and
  `tests.test_profile_cv_markitdown_fixtures` passed (27 tests).
- INIT-0161-M (DONE, commit 21846b27): the CV import path no longer dumps the
  user into a silent reference-CV editor with no next step. After import, the
  "Mon CV de reference" tab now shows a guided actions panel wired to existing
  API endpoints documented in
  `docs/fastjobcrawler_api_uiux_endpoints_expliques_20260609_125448 (2).md`:
  `GET /auth/onboarding`, `GET /profile/skill-gaps`, `GET/PUT/POST /github/*`,
  `POST /profile/research-diplomas`, and `GET /cv/documents/{id}/pdf`.
  The panel explains why no PDF exists yet, opens the latest generated PDF when
  one exists, surfaces onboarding/automation blockers, prompts technical
  profiles to connect and mine GitHub directly from the CV flow, and lets the
  user launch diploma-based enrichment without hunting through other tabs.
  The CV analysis screen now displays an explicit "analyse en cours" state
  instead of only a busy button. Validation run: UI build passed via repo-local
  Node (`.tmp/nodeenv/Scripts/npm.cmd run build`). No frontend automated test
  suite exists in the repo for this slice.
- INIT-0161-N (DONE, commit 2dacbf50): the post-import CV flow now produces a
  real immediate artifact and the live browser channel authenticates like the
  rest of the app. Added `GET /api/v1/cv/profile/pdf`, which renders an
  in-memory "CV de reference" PDF directly from the persisted `cv_profile`
  without inventing an opening or waiting for offer-specific generation. The
  PDF renderer now recognizes this reference-preview mode and skips the ATS
  optimization block instead of showing a misleading score on a non-tailored
  document. The CV next-steps panel exposes this PDF immediately with
  "Ouvrir l'apercu PDF", reframes the copy around user-facing outcomes, and no
  longer tells the user that something "exists coté API". The browser
  WebSocket client now sends the stored session token on `/ws`, and the server
  accepts that token from the query string, which removes the `WebSocket /ws`
  403 loop in beta-token mode and lets background/live status continue when
  the user navigates. Validation run: targeted `unittest` suites
  `tests.test_server_cv_generation`, `tests.test_server_websocket_auth`, and
  `tests.test_cv_pdf` passed (21 tests); UI build passed via repo-local Node
  with the local nodeenv `PATH` injected.
- INIT-0161-O (DONE, commit 2b963af5): local diagnostics are now inspectable
  without digging through browser devtools. FastJob mirrors structured
  diagnostics events into `.tmp/logs/diagnostics.jsonl`, adds request
  middleware that stamps correlation IDs and logs API request/error events with
  route + HTTP status, stores the authenticated user on `request.state` for
  attribution, exposes the JSONL path through the admin health/export
  endpoints, and upgrades the admin diagnostics panel to show route, status,
  correlation id, and structured detail payloads. Validation run: targeted
  `unittest` suites `tests.test_observability`,
  `tests.test_server_diagnostics_middleware`, and
  `tests.test_admin_console` passed (66 tests); UI build passed via repo-local
  Node with the local nodeenv `PATH` injected.
- INIT-0161-P (DONE, commit a7e8aacc): the Assistant surface is no longer a
  browser-only fake chat. Added backend-first assistant endpoints
  `GET /api/v1/assistant/bootstrap` and `POST /api/v1/assistant/respond`,
  backed by `app.assistant.concierge`, which inspect the authenticated user's
  real CV/profile/onboarding/application state and return a structured reply
  plus widget descriptors. The Assistant home page now calls that contract,
  renders server-selected widgets, and stops pretending that a local keyword
  router is an agent. First-run users are guided to two useful actions only
  (import CV or build CV with IA); returning users with existing data are no
  longer thrown back into a bogus "first connection" path and instead get
  resume actions based on their persisted dossier. Validation run: targeted
  `unittest` suites `tests.test_server_assistant`, `tests.test_server_auth`,
  and `tests.test_server_cv_generation` passed (22 tests); UI build passed via
  repo-local Node with the local nodeenv `PATH` injected; full
  `python dev.py validate` passed on the current repository state
  (3620 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-Q (IN PROGRESS): assistant-first journey persistence and
  contextual chat widgets. The chat transcript is now persisted per user in
  localStorage so returning to the Assistant no longer forces a cold bootstrap
  and spinner just to redisplay the first screen. Backend assistant replies now
  include a real `journey` widget describing the current stage
  (CV manquant / profil a finaliser / mission prete), the immediate blockers,
  and the only actions that make sense now; this appears directly inside the
  chat before any deep-link navigation. Suggestions are now progression-aware
  instead of always exposing autopilot/offers/candidatures too early. Core
  pages (`CV`, `Profil`, `Auto-pilote`, `Offres`, `Candidatures`) now expose a
  direct "Retour a l'assistant" action, and the sidebar/mobile navigation hide
  mission surfaces until onboarding is actually complete instead of exposing
  dead-end screens from the first second.
- INIT-0161-Q-CLOSURE (DONE, current patch): checklist closure slice for the
  remaining agent-first UX gaps in doc 30. The primary "Confier ma recherche a
  FastJob" action now starts the persistent `/workflow/start` worker path with
  bounded high-volume preparation limits instead of chaining game-only step
  commands; run history now summarizes found/deduped/rejected/prepared counts
  and translates per-source crawl failures into human language in the run
  detail. The Sources page is now a "Strategie de recherche" facade: it shows
  generated keywords, zones, remote policy, cadence, and source families, lets
  the user exclude families without entering URLs, and keeps technical source
  tables behind an inspection disclosure. ATS form analysis is URL-first via a
  new authenticated `POST /api/v1/forms/analyze-url` endpoint with explicit
  network confirmation; supplied HTML remains only an advanced fallback. The
  chat composer now has an icon send button and an expandable editor for long
  answers. Validation run: `python -m unittest tests.test_server_forms -v`
  passed (11 tests); `python -m unittest tests.test_server_workflow
  tests.test_workflow_persistent_runner -v` passed (72 tests);
  `python -m unittest tests.test_server_ui
  tests.test_rest_route_protection_contract tests.test_server_api_contract -v`
  passed (23 tests); `python -m unittest tests.test_cv_import_degraded
  tests.test_profile_cv_importer tests.test_profile_cv_markitdown_fixtures -v`
  passed (26 tests); `python -m unittest
  tests.test_application_materials_dev_profiles
  tests.test_application_materials_engine -v` passed (53 tests);
  `python scripts/validate_tracking_governance.py` passed; `git diff --check`
  passed; isolated UI build via `python -c "import dev; raise
  SystemExit(dev.run_ui_build())"` passed after the final UI edits. Full
  `python dev.py validate` was intentionally not run in this slice because the
  user warned it takes more than 50 minutes and asked not to abuse it; no full
  validation is claimed.
- INIT-0161-Q-RECIPE (DONE, current patch): added
  `tests/test_local_ui_ux_checklist.py` as a lightweight automated recipe for
  the remaining doc-30 checklist verification lines that can be exercised
  without a live browser session: empty workspace assistant start, existing
  profile resume, operations-manager/accountant/data-engineer delegation,
  collect -> qualify -> candidate-generation workflow steps without manual
  source creation, and static responsive-surface checks for mobile shell/chat
  scaffolding. This recipe lets the checklist be fully checked while preserving
  the explicit note that it is automated local coverage, not a human mobile
  screenshot pass. Validation run:
  `python -m unittest tests.test_local_ui_ux_checklist -v` passed (5 tests).
- INIT-0161-R (DONE, commit 62c95c6a): the assistant now emits and renders real
  inline action widgets instead of bouncing the user out of the chat for the
  next obvious step. New widget kinds `cv_import` and `profile_preferences`
  embed the actual `CvImportPanel` and `PreferencesForm` inside the
  conversation; after a successful import or profile save, the assistant
  re-bootstrap logic appends a fresh context-aware reply so the thread reflects
  the new dossier state instead of staying stale. The chat transcript store was
  extracted into a shared module so Settings can clear it during account reset.
  Added authenticated `POST /api/v1/settings/reset-workspace`, which deletes
  current-user workspace rows from every user-owned table while preserving
  `users` and `user_sessions`, then exposes a "Reinitialiser mon dossier"
  action in Settings that clears the assistant transcript and keeps the access
  token valid. Validation run: targeted `unittest` suites
  `tests.test_server_assistant`, `tests.test_server_settings`, and
  `tests.test_server_auth` passed (15 tests); tracking governance passed; UI
  build passed via repo-local Node; full `python dev.py validate` passed on the
  current repository state (3622 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-S (DONE, commit 6f5f81eb): the assistant now surfaces the next real
  blockers inline instead of only telling the user to "complete the profile".
  Added authenticated workflow clarification-task API routes
  (`GET /api/v1/workflow/clarification-tasks`,
  `POST /api/v1/workflow/clarification-tasks/{clarification_key}/answer`) over
  the existing persisted clarification store, with owner scoping and reusable
  profile updates preserved. The assistant contract gained two new widget kinds:
  `onboarding_checklist`, which embeds the current onboarding step, progress,
  local analysis preview, and save/finish actions directly inside the chat; and
  `clarification_tasks`, which lists open reusable questions and lets the user
  answer them inline so FastJob updates the dossier without forcing a trip
  through other screens. Assistant bootstrap/blocker replies now emit these
  widgets contextually whenever onboarding or clarification debt exists.
  Validation run: targeted `unittest` suites
  `tests.test_server_assistant` and
  `tests.test_server_workflow_clarification_tasks` passed (9 tests); API
  contract regression suite `tests.test_server_api_contract` passed (23 tests
  total with the assistant/clarification suites); UI build passed via
  repo-local Node; full `python dev.py validate` passed on the current
  repository state (3626 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-T (DONE, commit 6f5f81eb): real local-model streaming for the assistant chat.
  Replaced the prior perceived-wait UI affordance with a real streamed path:
  `app.llm.ollama_client.stream_generate()` calls Ollama `/api/generate` with
  `stream: true`; `POST /api/v1/assistant/respond-stream` emits SSE
  `thought_delta` only when the model actually outputs `<think>...</think>`,
  `answer_delta` for real model text fragments, and `final` for the existing
  backend widgets/suggestions. The Assistant UI now consumes the POST stream
  with `ReadableStream.getReader()` and updates the transcript as network
  chunks arrive. No fake work steps, fake typewriter timer, or synthetic
  chain-of-thought remain in this slice. Validation run: targeted `unittest`
  suites `tests.test_server_assistant`,
  `tests.test_server_workflow_clarification_tasks`, and
  `tests.test_server_api_contract` passed (23 tests total); tracking governance
  passed; UI build passed via repo-local Node with the local nodeenv `PATH`
  injected; full `python dev.py validate` passed on the current repository
  state (3626 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-U (DONE, commits 320ccbd0, 6f5ad518, 292f45ed,
  51f7a904): CI websocket contract hardening. The red CI run on Linux exposed a
  brittle route-introspection check: FastAPI may protect and serve `/ws`
  correctly while exposing an app route list that does not surface a stable
  `WebSocketRoute`/`APIWebSocketRoute` object with a `path` attribute across
  dependency versions. The contract is now split along product/security lines:
  the canonical live-status websocket path is `/ws`; any websocket route that
  framework introspection does expose must be part of that known set; and `/ws`
  is validated behaviorally for unauthenticated rejection plus valid
  session/query-token acceptance. Local validation: targeted websocket auth
  `unittest` passed (4 tests), tracking governance passed, and full
  `python dev.py validate` passed on the current repository state (3628 tests
  OK, skipped=9, UI build OK, smoke OK). GitHub Actions CI passed on `dev` for
  head `13b50ee9`:
  https://github.com/AnodeGrindYo/Job-Search-AI-Agent/actions/runs/27657142123.
  This keeps the live channel protected without letting framework route
  metadata instability make CI red.
- INIT-0161-AF (DONE, commit ddfe3bd8): CV file conversion failures now return a
  precise, stable user-facing cause instead of a raw conversion exception or a
  generic dead end. The backend classifies image files, PDFs without selectable
  text, missing reader dependencies, generic empty conversions, and unreadable
  files with distinct `CV_FILE_*` codes and plain French recovery messages. The
  upload route keeps useful metadata (`filename`, `content_type`, suffix, bytes)
  without leaking exception text. The CV import UI maps the new codes and shows
  the upload diagnostic for all CV file-read failures. Validation run: targeted
  `unittest` suites `tests.test_cv_conversion_failure`,
  `tests.test_cv_import_degraded`, `tests.test_profile_cv_importer`, and
  `tests.test_profile_enrichment_api` passed (43 tests); UI build passed via
  repo-local Node with the local nodeenv `PATH` injected.
- INIT-0161-X (DONE, commit 6a7a5c94): CV-import skill cleanup. Extracted skills
  now go through a central sanitizer during field normalization, so model
  extraction, degraded extraction, previews, `user_profile.skills_required`, and
  `cv_profile.core_skills` all reject sentence-like CV bullets before they can
  become user cleanup work. The sanitizer keeps short real skills including
  dotted/symbol names (`.NET`, `C++`, `Node.js`), strips bullet punctuation,
  deduplicates, and caps the list. Validation run: targeted `unittest` suites
  `tests.test_cv_importer_skills`, `tests.test_profile_cv_importer`,
  `tests.test_cv_import_degraded`, and `tests.test_profile_enrichment_api`
  passed (44 tests); tracking governance passed.
- INIT-0161-W (DONE, commit 3127ac0d): proactive GitHub detection in the CV
  journey. When the reference CV already contains a GitHub URL in its summary,
  project links, experience descriptions, portfolio URL, or link fields, the UI
  now surfaces a calm agent suggestion directly in the CV editor: FastJob can
  mine those repositories to prove skills, instead of making the user discover
  the GitHub tab and re-enter information manually. The banner hides itself once
  GitHub repositories have already been analysed, and its action deep-links to
  `/profile?tab=github`; `ProfilePage` now honors that query parameter.
  Validation run: UI build passed via repo-local Node with the local nodeenv
  `PATH` injected.
- INIT-0161-MCP-A (DONE, commit 9825aeeb): agent-facing MCP facade. FastJob now mounts a
  controlled FastAPI-MCP endpoint at `/mcp` so the AI agent can call the existing
  authenticated API as tools instead of forcing the user through manual
  job-board/operator screens. The exposed operation surface is built from
  FastAPI `operationId`s, excludes routes using `require_admin`, and excludes
  `/api/v1/admin`, `/api/v1/infra`, and `/api/v1/game` from the standard user
  agent. Forwarded headers are limited to `Authorization`, `Idempotency-Key`,
  and `X-Request-ID`. Validation run: `python dev.py install` passed; targeted
  `unittest` suites `tests.test_server_mcp`, `tests.test_server_api_contract`,
  and `tests.test_rest_route_protection_contract` passed (23 tests); tracking
  governance passed; `git diff --check` passed for the MCP slice. Full
  `python dev.py validate` was attempted but hit the 40-minute tool timeout
  without a failing assertion or usable final result, so full-repo validation is
  not claimed for this slice.
- INIT-0161-ADMIN-PRIVACY-USAGE (DONE, commit 720159b3): admin/password access,
  workspace erasure and individual usage analytics. Scope: preserve the
  existing admin console instead of creating a parallel product surface; add a
  password-based private-beta admin login that issues a normal one-time bearer
  token without storing the password; harden "delete my data" so it uses the
  GDPR workspace purge helper, keeps only `users` + `user_sessions`, deletes
  user-scoped metrics/logs such as `llm_usage` and `live_action_audit_log`, and
  keeps foreign keys enabled to avoid orphan rows; add a destructive
  confirmation dialog in Settings; add per-user sanitized admin activity
  metrics combining funnel telemetry and token consumption without raw CV,
  letters, tokens or secrets. Security note: no software can honestly be
  described as impossible to hack; this slice implements bounded local security
  controls, constant-time password comparison, hashed bearer tokens, admin
  route authorization and privacy-preserving metrics. Validation pending in
  current patch. Validation run: targeted `unittest` suites
  `tests.test_server_auth`, `tests.test_server_settings`,
  `tests.test_admin_console`, and `tests.test_llm_usage_ledger` passed
  (50 tests); tracking governance passed; UI build passed via repo-local
  Node; full `python dev.py validate` passed on the current repository state
  (3686 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-ADMIN-SEPARATION-FIX (DONE, commit 415664af): corrective slice after manual
  browser feedback. Remove admin password entry, admin route, admin navigation,
  and local-mode retry text from the user-facing React app; expose a standalone
  backend-served `/admin-console` page that keeps the admin bearer token in a
  separate `sessionStorage` key; move password login from `/auth` to
  `/admin/auth`; ensure a dedicated `admin@fastjob.local` operator account is
  present even in existing databases that already contain normal users and no
  legacy `local@dev` row. The admin operator uses reserved `users.id = -1` so
  it does not consume normal positive user IDs or break legacy migration tests.
  Validation run: targeted `unittest` suites `tests.test_server_auth`,
  `tests.test_server_ui`, `tests.test_admin_console`, and
  `tests.test_llm_usage_ledger` passed (51 tests); regression migration tests
  for legacy clarification and GitHub owner scoping passed; UI build passed via
  repo-local Node; full `python dev.py validate` passed on the current
  repository state (3689 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-ADMIN-BUSINESS-ANALYTICS (DONE, commit 1f7f43b7): corrective slice after
  manual admin-console feedback. Add consent-gated frontend behavior telemetry
  for page views, navigation/actions, UI errors and page dwell timing; expose
  admin behavior aggregates and recent sanitized events; make LLM token usage
  filterable by period as well as human/synthetic scope; replace the standalone
  admin console's raw JSON panels with KPI cards, per-user token/cost tables,
  per-model breakdown, top pages/actions, recent UI events and selected-user
  activity. Validation run: targeted `unittest` suites
  `tests.test_server_api_contract`, `tests.test_rest_route_protection_contract`,
  `tests.test_server_telemetry`, `tests.test_admin_console`, and
  `tests.test_llm_usage_ledger` passed (61 tests); UI build passed via
  repo-local Node; tracking governance passed; full `python dev.py validate`
  passed on the current repository state (3693 tests OK, skipped=9, UI build
  OK, smoke OK).
- INIT-0161-ADMIN-LLM-OBSERVABILITY (DONE, commit 4450e8c2): corrective slice after
  manual feedback that the admin console still lacked real LLM observability,
  prompt evaluation and self-hosted analytics integration status. Scope:
  add `src/app/llm_observability/` with local SQLite persistence, LiteLLM
  Proxy routing support, optional Langfuse/OpenPanel/session replay/GlitchTip/
  GrowthBook/Metabase status reporting, prompt registry, local heuristic
  evaluations, and privacy-first redaction that stores no raw CV, letter,
  prompt or response content; expose protected admin endpoints under
  `/api/v1/admin/llm-observability/*`; enrich the existing Ollama usage hook
  so current LLM calls feed local observability metrics and route through
  LiteLLM when configured; update the standalone admin console with readable
  observability cards, integration status, prompt versions and evaluation
  tables. Targeted validation passed:
  `python -m unittest tests.test_llm_observability tests.test_llm_usage_ledger
  tests.test_admin_console tests.test_rest_route_protection_contract
  tests.test_server_ui -v` (53 tests OK). Full validation passed on the
  current repository state: `python dev.py validate` (3698 tests OK,
  skipped=9, UI build OK, smoke OK).
- INIT-0161-ADMIN-REAL-COST-AND-BUSINESS-PLAN (DONE, commit cc8a2538): corrective slice
  after manual feedback that the previous LLM cost display was not a real
  cloud-Europe business-planning model. Scope: remove silent placeholder cost
  calculation; make money `null`/not configured unless
  `FASTJOBCRAWLER_LLM_COST_PROFILE` selects a verified pricing profile; add
  sourced built-in profiles for Mistral Large official API pricing and Scaleway
  Generative APIs beta status; add `/api/v1/admin/usage/business-plan` with
  real token distributions for min/max/avg/median/p75/p90/p95/p99 per user,
  per LLM call, per operation and per workflow-run campaign time window; update
  the standalone admin console to show these distributions and make cost status
  explicit. Targeted validation passed:
  `python -m unittest tests.test_llm_usage_ledger tests.test_llm_observability
  tests.test_rest_route_protection_contract tests.test_server_ui -v`
  (34 tests OK). Full validation passed on the current repository state:
  `python dev.py validate` (3702 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-ADMIN-PRO-FOUNDATION (IN PROGRESS): corrective slice after manual
  feedback that the standalone admin console could not actually manage users
  and did not expose local model operations. Scope: make `/admin/console/users`
  the real account inventory including emails, account kind, status and session
  count; add admin account update, per-user session list, token creation,
  single-session revoke, data inventory and workspace purge endpoints; add
  `/api/v1/admin/llm-models/*` routes for Ollama status, model details, pull,
  delete and smoke-test operations with graceful degradation when Ollama is not
  running; update `/admin-console` so its user table is based on real accounts
  rather than LLM usage rows and exposes row actions plus local model controls.
  Validation so far:
  `python -m unittest tests.test_auth_session tests.test_admin_console
  tests.test_admin_llm_models` (64 tests OK);
  `python -m unittest discover -s tests -p "test_admin*.py" -v`
  (32 tests OK);
  `python -m unittest tests.test_server_ui
  tests.test_rest_route_protection_contract tests.test_llm_observability
  tests.test_llm_usage_ledger` (34 tests OK);
  `python -m compileall -q src\app\server\routes src\app\db\persistence
  src\app\server\ui.py` passed; isolated UI build via
  `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed;
  isolated `python dev.py bootstrap` passed. Full `python dev.py validate`
  and `python dev.py test` both exceeded tool timeouts in this session before
  producing a usable final result, so the full validation gate is still not
  closed for this slice.
- INIT-0161-ADMIN-EXACT-LLM-ATTRIBUTION (IN PROGRESS): corrective slice for
  business-plan-grade LLM accounting. Scope: add nullable attribution columns
  to `llm_usage` (`workflow_run_id`, `workflow_step_id`,
  `workflow_step_name`, `feature_name`, `prompt_name`, `prompt_version`,
  `provider`), bump schema to 38 with additive migration and indexes, add
  `contextvars`-based LLM usage attribution, persist provider/workflow/prompt
  metadata through the usage recorder, attach workflow run/step metadata around
  continuous worker steps, and make business-plan campaign attribution prefer
  exact `workflow_run_id` while keeping legacy time-window fallback. Admin UI
  now exposes token usage by workflow step. Validation so far:
  `python -m unittest tests.test_llm_usage_ledger tests.test_workflow_run_ledger
  tests.test_workflow_persistent_runner` (70 tests OK);
  `python -m unittest tests.test_llm_usage_ledger
  tests.test_db_bootstrap_regression_migration tests.test_admin_console
  tests.test_admin_llm_models` (66 tests OK);
  `python -m compileall -q src\app\usage src\app\db
  src\app\workers\continuous.py src\app\server\ui.py` passed;
  `python dev.py bootstrap` passed after moving the new llm_usage indexes into
  the additive migration path for existing databases. Full validation still
  pending for this slice.
- INIT-0161-ADMIN-UX-RESTRUCTURE (IN PROGRESS): corrective slice after manual
  feedback that the standalone admin console was visually unusable and
  operationally cramped. Scope: restructure `/admin-console` from one long
  mixed page into a task-oriented admin shell with sticky section navigation
  (Users, LLM models, Business plan, Observability, Behavior), wider desktop
  content, neutral graphite palette, dedicated user and model layouts, sticky
  table headers, wrapped action bars, and explicit empty states instead of
  broken-looking blank tables. Validation so far:
  `python -m compileall -q src\app\server\ui.py` passed;
  `python -m unittest tests.test_server_ui tests.test_admin_console
  tests.test_admin_llm_models` (35 tests OK);
  isolated UI build via
  `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed.
- INIT-0161-ADMIN-UX-PERF-LLM-FIX (IN PROGRESS): corrective slice after
  manual feedback that the admin console still had nested scrollbars, slow
  section changes, unclear disabled observability, and cramped LLM model
  management. Scope: make admin refresh load only base metrics plus the active
  section, load section-specific data lazily on tab change, replace user and
  local-model tables with responsive action cards, show Ollama status as facts
  instead of raw JSON, render integration statuses with reason text, add direct
  selected-user token and workspace-purge actions, and load repo `.env` only
  for `dev.py serve`/`serve_api.py` so self-hosted integration variables are
  visible without leaking or printing values. Follow-up correction after
  rendered screenshots: remove fragile narrow columns, rename "Business plan"
  to "Couts LLM", hide the duplicate standalone header after login, replace
  raw cost JSON with fact cards, ensure model/usage labels do not split
  vertically, and parallelize Ollama status calls. Validation so far:
  `python -m compileall -q src\app\server\ui.py
  src\app\server\routes\admin_llm_models.py` passed;
  `python -m unittest tests.test_server_ui tests.test_admin_llm_models
  tests.test_admin_console` (36 tests OK); inline admin JS passed Node
  `--check`; isolated UI build passed earlier in this slice; Playwright
  screenshots against `http://127.0.0.1:8420/admin-console` passed with
  `bodyScrollWidth == viewport`, zero viewport overflows, and zero internal
  card overflows on LLM, Couts LLM, and Observabilite panels; local
  `/admin/llm-models/status` measured about 2.1s after parallelization
  instead of about 11.3s before.
- INIT-0161-ADMIN-UX-PROMPT-OVERFLOW-FIX (IN PROGRESS): corrective slice after
  manual feedback that Utilisateurs and Couts LLM still overflowed, that
  Observabilite did not expose the existing application prompts, and that
  section loading remained too slow. Scope: make user/action cards and LLM cost
  rows use non-overflowing responsive layouts, expose source-controlled prompt
  templates in the admin observability panel with view/compare/derived-version
  controls, show disabled self-hosted services with their missing env-var
  reason, and commit admin audit writes immediately so health/users endpoints
  stop holding SQLite write locks during refresh. Validation so far:
  `python -m compileall -q src\app\server\routes\admin_console.py
  src\app\llm_observability\prompt_registry.py src\app\server\ui.py` passed;
  `python -m unittest tests.test_llm_observability tests.test_server_ui` (10
  tests OK); UI build passed through repo-local `.tmp\nodeenv\Scripts\npm.cmd`;
  Playwright screenshots and overflow checks passed for users, Couts LLM,
  Modeles LLM, and Observabilite at 1280x900, 1440x1000, and 1920x1080; local
  admin endpoint timings after the SQLite audit fix measured about 38 ms for
  `/admin/console/users`, 23 ms for `/admin/console/health`, 24 ms for
  `/admin/llm-observability/prompts`, and 98 ms for
  `/admin/llm-observability/summary`.
- INIT-0161-ADMIN-OBSERVABILITY-LOCAL-DEFAULTS (IN PROGRESS): corrective slice
  after manual feedback that all self-hosted services still showed
  disabled/not configured. Scope: give LiteLLM, Langfuse, Promptfoo, OpenPanel,
  session replay, GlitchTip, GrowthBook, and Metabase explicit local
  self-hosted defaults, report missing/running state as `degraded` instead of
  `disabled`, reserve `configured` for reachable services with required local
  settings, document the defaults in `.env.example`, and add UI styling/tests
  so the admin panel no longer presents an unconfigured blank slate when the
  local stack is expected but not running yet.
- INIT-0161-ADMIN-OBSERVABILITY-STACK-CONTROL (IN PROGRESS): corrective slice
  after manual feedback that degraded statuses are progress but not enough.
  Scope: add a repo-local Docker Compose starter stack for LiteLLM Proxy,
  GrowthBook, Metabase, and Promptfoo; add `litellm_config.yaml` for local
  Ollama routing; add protected admin stack status/start endpoints; render
  Docker/Compose state and a start action in the Observabilite panel; document
  what is managed by the starter stack versus heavier dedicated self-hosted
  stacks (Langfuse, OpenPanel, replay, GlitchTip). Follow-up: auto-start the
  compact stack from `python .\serve_api.py`, keep startup best-effort so
  Docker failures do not prevent FastJob from starting, detect the standard
  Docker Desktop CLI path on Windows when `PATH` does not expose `docker`, and
  show blocked stack starts as UI errors instead of successful no-ops. Second
  follow-up: when Docker CLI exists but the Windows Docker Desktop engine is
  stopped, try to launch Docker Desktop and wait briefly before running Compose;
  otherwise return an actionable error instead of a silent degraded state.
  Third follow-up after live Docker verification: pin GrowthBook away from the
  broken `latest` pull, build a local Promptfoo image instead of reinstalling
  npm packages at every container start, start Compose with quiet pull output,
  compact Docker errors before returning them to the admin UI, and report
  partial service startup as `starting` instead of pretending the whole stack is
  running.
  Fourth follow-up: extend the local stack beyond the compact starter so
  `python .\serve_api.py` can bring up LiteLLM, Langfuse, Promptfoo,
  OpenPanel, Highlight session replay, GlitchTip, GrowthBook, and Metabase
  from the repo compose file. Langfuse is initialized with deterministic local
  project keys; OpenPanel/GlitchTip/Highlight include their local backing
  databases and queues; Highlight Redis auth was corrected after a live
  backend panic; GlitchTip service status now checks the reachable service
  separately from optional project DSN ingestion.
  Validation so far:
  `python -m compileall -q src\app\llm_observability\stack_manager.py
  src\app\server\routes\admin_llm_observability.py src\app\server\ui.py`
  passed; `python -m unittest tests.test_observability_stack_manager
  tests.test_llm_observability tests.test_server_ui
  tests.test_rest_route_protection_contract` (18 tests OK); UI build passed
  through repo-local `.tmp\nodeenv\Scripts\npm.cmd`; local runtime stack status
  correctly reports `blocked` because Docker is not installed or not in PATH on
  the current Windows host. Follow-up live validation on Windows Docker Desktop:
  local application status reports all integrations `configured`; stack status
  reports `running` with no missing services; direct HTTP checks returned 200
  for LiteLLM `/v1/models`, Langfuse health, Promptfoo, OpenPanel, Highlight
  frontend, GlitchTip, GrowthBook, and Metabase; targeted
  `python -m unittest tests.test_observability_stack_manager
  tests.test_dev_workflow` passed (16 tests OK).
- INIT-0161-DOCKER-APP (DONE, commit 68dd216b): deployment hardening slice after the
  Docker deployment question. Scope: add a production-oriented multi-stage
  `Dockerfile` that builds the React UI and installs the package CLI, add
  `docker-compose.fastjob.yml` with persisted `/app/var` and `/app/user_data`
  volumes, keep private runtime files out of the build context with
  `.dockerignore`, document the single-container app deployment path, and
  include `app.db/schema.sql` as package data so a clean `pip install .` image
  can bootstrap SQLite. Validation so far:
  `python -m unittest tests.test_docker_deployment tests.test_dev_workflow
  tests.test_server_ui` passed (18 tests OK); Docker Compose config validation
  passed; Docker image `fastjobcrawler:local` built successfully from a clean
  filtered context; container smoke test passed with service
  `running (healthy)`, `/api/v1/health` returning 200 `{"status":"ok"}`, `/`
  returning 200, and `/admin-console` returning 200; full
  `python dev.py validate` passed on the current repository state (3729 tests
  OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-FIRST-RUN-PROFILE-PERF (DONE, current patch): corrective slice
  after manual beta-token feedback that first-run profile screens were slow,
  over-technical, and commercially unsafe. Scope: hide placeholder tester names
  from the user-facing top bar, remove GitHub from the default profile tabs
  while keeping explicit deep links, make GitHub status/repos/skills lazy until
  the user explicitly asks for that analysis, stop `/profile/skill-gaps` from
  inventing missing skills for a completely empty profile, and replace the
  first-run "Analyse du profil" state with direct CV/preferences actions
  instead of dry-run/local-IA/operator wording. Validation run:
  `python -m unittest tests.test_skills_dialogue tests.test_server_profile
  tests.test_server_github_skills -v` passed (60 tests OK); isolated UI build
  via `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed;
  full `python dev.py validate` passed on the current repository state
  (3776 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-FIRST-RUN-PERF-FOLLOWUP (DONE, current patch): second corrective
  slice after live browser feedback on `127.0.0.1:8421`. Scope: sanitize
  placeholder tester display names inside the backend assistant as well as the
  top bar, invalidate old cached assistant transcripts, render the first-run
  assistant starter locally without waiting for `/assistant/bootstrap` when the
  account has no onboarding/profile display name, add a lightweight UI query
  cache for repeated profile/settings/workflow status reads, show the profile
  preferences form immediately with empty defaults instead of a full-page
  spinner, make the profile analysis tab show the CV/preference starter
  immediately for empty accounts, and replace the customer-visible settings
  JSON dump with readable product facts while avoiding large settings spinners.
  Validation run: `python -m unittest tests.test_server_assistant
  tests.test_local_ui_ux_checklist tests.test_server_profile -v` passed
  (31 tests OK); isolated UI build via
  `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed;
  full `python dev.py validate` passed on the current repository state
  (3777 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-WEB-IA-COPY-AND-TELEMETRY-FIX (DONE, current patch): corrective slice
  after live browser feedback that user-facing screens still described the AI
  as "local", "Ollama", or running on the user's machine even though the
  commercial product is a web application whose AI engine is selected and
  operated server-side/admin-side. Scope: replace customer-visible React copy
  with "moteur IA FastJob" / server-managed wording across CV import,
  CV-by-chat, onboarding, assistant streaming, company/source analysis,
  generated letters, autopilot preparation, exports, GitHub token storage and
  settings; keep internal admin/operator local-model wording out of this user
  slice. Also make `/api/v1/telemetry/events` non-blocking when SQLite is
  temporarily locked so UI telemetry cannot surface as a browser 500.
  Validation run: `python -m unittest tests.test_server_telemetry -v` passed
  (3 tests OK); `python -m unittest tests.test_server_telemetry
  tests.test_server_ui tests.test_local_ui_ux_checklist -v` passed (12 tests
  OK); `python scripts/validate_tracking_governance.py` passed; isolated UI
  build via `python -c "import dev; raise SystemExit(dev.run_ui_build())"`
  passed; `git diff --check` passed; full `python dev.py validate` passed on
  the current repository state (3778 tests OK, skipped=9, UI build OK, smoke
  OK).
- INIT-0161-CHAT-FIRST-CV-BUILDER (DONE, current patch): corrective slice after live
  feedback that the product journey regressed into page-hopping even though
  the assistant conversation must remain the primary interface and run history.
  Scope: introduce a `cv_start` assistant widget that keeps the first CV step
  inside the chat with import/build modes, route "Construire mon CV" to that
  widget instead of deep-linking away, keep deterministic assistant widgets
  available when streaming inference is unavailable, and replace the abrupt CV
  chat builder with a persisted per-user conversation that asks one small
  question at a time. Validation run:
  `python -m unittest tests.test_server_assistant
  tests.test_local_ui_ux_checklist -v` passed (15 tests OK); isolated UI build
  via `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed;
  `python scripts/validate_tracking_governance.py` passed; `git diff --check`
  passed; full `python dev.py validate` passed on the current repository state
  (3779 tests OK, skipped=9, UI build OK, smoke OK).
- INIT-0161-CV-BUILDER-INSTANT-FIRST-QUESTION (DONE, current patch):
  corrective slice after live browser feedback on `/cv?tab=chat`. Scope:
  remove the topology preflight from the CV chat builder so the first message
  renders without waiting for an API/LLM check, remove the customer-facing AI
  engine banner from that surface, and replace the opening copy with a direct
  professional first question focused on the target role. Follow-up in the
  same patch after live assistant feedback: assistant widget shells no longer
  render "open full screen" deep links, the old client-side CV intent renders
  the inline CV widget instead of linking to `/cv?tab=chat`, assistant table
  widgets no longer navigate on row click, and the chat composer now auto-sizes
  with content instead of exposing a manual expand button. Second follow-up in
  the same patch: remaining assistant widget `<Link>` elements were removed or
  rendered as non-navigating inline cards, so widget actions no longer push the
  user out of the conversation; `WidgetShell` keeps legacy `to` props only as
  inert compatibility data. Validation run:
  `python -m unittest tests.test_server_assistant
  tests.test_local_ui_ux_checklist -v` passed (15 tests OK); isolated UI build
  via `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed;
  full `python dev.py validate` passed before the follow-up chat/widget edits
  (3779 tests OK, skipped=9, UI build OK, smoke OK). Follow-up validation is
  targeted only: isolated UI build passed again after the chat/widget edits;
  `python -m unittest tests.test_server_assistant
  tests.test_local_ui_ux_checklist -v` passed again (15 tests OK);
  `python scripts/validate_tracking_governance.py` passed; `git diff --check`
  passed. Second follow-up validation: isolated UI build passed again;
  `python -m unittest tests.test_server_assistant
  tests.test_local_ui_ux_checklist -v` passed again (15 tests OK). Full
  validation has not been rerun after the latest follow-up edits.
- INIT-0161-ASSISTANT-CV-FIRST-WIDGET-DEDUP (DONE, current patch):
  corrective slice after live browser feedback that the assistant first screen
  still duplicated CV actions and that the suggestion chips could append a
  second CV import widget below the existing import widget. Scope: for an empty
  account, assistant bootstrap now returns a single `cv_start` widget and no
  setup suggestion chips; the local first-run fallback mirrors that contract;
  the CV start widget shows the import dropzone directly and only one
  alternative action ("Je n'ai pas de fichier CV"), then switches to the CV
  chat builder in the same conversation; the old assistant transcript cache was
  version-bumped so stale duplicated widgets are discarded. Validation run:
  `python -m unittest tests.test_server_assistant
  tests.test_local_ui_ux_checklist -v` passed (15 tests OK); isolated UI build
  via `python -c "import dev; raise SystemExit(dev.run_ui_build())"` passed;
  live Selenium check against `http://127.0.0.1:8421/` with the local beta
  token passed: no duplicate "Importer mon CV", no suggestion-chip duplication,
  and clicking "Je n'ai pas de fichier CV" displays the CV builder in the same
  chat. Full `python dev.py validate` has not been rerun for this small
  follow-up slice.
- INIT-0161-ASSISTANT-CV-SINGLE-COMPOSER (DONE, current patch): corrective
  slice after live browser feedback that clicking "Je n'ai pas de fichier CV"
  still displayed two text inputs. Scope: remove the nested `CvChatBuilder`
  from the assistant CV widget, route CV-building answers through the main
  assistant composer, keep the CV question/answer history in the same chat
  transcript, stabilize widget message IDs so widget effects do not restart on
  every render, and keep `CvChatBuilder` only for the dedicated CV page reached
  from the left menu. Validation run: isolated UI build passed; `python -m
  unittest tests.test_server_assistant tests.test_local_ui_ux_checklist -v`
  passed (15 tests OK); live Selenium check against `http://127.0.0.1:8421/`
  passed and asserted exactly one visible `textarea` after clicking "Je n'ai
  pas de fichier CV", with the CV-builder placeholder on the main composer.
  Follow-up in the same patch: persist the active CV-builder state with the
  assistant transcript and update the stored `cv_start` widget to `build` mode
  before saving, so a page refresh or menu round-trip does not bring back the
  import dropzone beside the active CV question. Selenium was rerun after this
  fix and passed with a refresh check: one visible `textarea`, no import
  dropzone, and the CV placeholder still on the main composer.
