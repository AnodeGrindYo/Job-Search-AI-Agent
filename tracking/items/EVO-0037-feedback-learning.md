# EVO-0037 - Feedback learning loop

## Metadata
- Status: DONE
- Phase: 9
- Branch: feature/evo-0037-feedback-learning
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0019, EVO-0031, EVO-0036

## Current inspected baseline
- The roadmap expects application-result learning around collected outcomes: reply, silence, refusal, interview, and offer.
- Target architecture names `learning_feedback` as the persistence table for feedback loop data.
- The WebSocket event catalog already contains `learning.feedback.recorded`.
- `ui/src/app/realtime.ts` already accepts a `learning` channel, but no UI currently consumes application learning events.
- The SQLite schema has a `learning_feedback` table as of `EVO-0037-B`.
- `applications` stores useful correlation fields: `company_id`, `job_opening_id`, `application_target_id`, `application_type`, `cv_version`, `message_version`, `contact_used`, `status`, `result`, `applied_at`, and `next_followup_at`.
- `cv_documents` stores generated CV metadata, ATS score, keyword evidence, generation notes, and snapshots, but applications do not yet hold a direct `cv_document_id`.
- Existing analytics use application status/result counts, not feedback-learning recommendations.
- Existing source-discovery yield feedback is source-quality feedback; it must not be conflated with application-outcome learning.

## Scope
- Add a local-first feedback learning foundation based on explicit application outcome feedback.
- Persist structured feedback in `learning_feedback` with stable IDs and timestamps.
- Correlate feedback to local application data, opening/company evidence, CV/version metadata, message version, contact/channel, and template identifiers when available.
- Support bounded outcome categories such as reply, silence, refusal, interview, offer, withdrawn, and unknown.
- Keep deterministic summaries and recommendations inspectable from stored local evidence.
- Emit `learning.feedback.recorded` only after feedback is persisted.
- Keep API routes thin and keep aggregation/recommendation logic outside route handlers.
- Preserve SQLite/local database as the source of truth; Google Sheets remains only a projection layer.

## Scope arbitration
- Do not implement email inbox parsing, platform scraping, or automatic external response detection in the first slices.
- Do not infer outcomes from silence unless an explicit cutoff policy and stored timestamp evidence are implemented.
- Do not add auto-apply, form filling, follow-up sending, or Google Sheets override behavior in this item.
- Do not claim learning quality, winning templates, or conversion lift without stored feedback volume.
- Do not use source-discovery yield feedback as a substitute for application outcome feedback.
- Do not introduce LLM interpretation for core learning decisions; deterministic business rules must remain code-owned.
- Do not require a direct `cv_document_id` on existing applications unless a later slice explicitly migrates that contract.

## Acceptance criteria
- [x] `EVO-0037-A` creates the item tracker, records the inspected baseline, locks exclusions, and updates master/session tracking.
- [x] `learning_feedback` persistence exists with additive schema migration, bootstrap validation, dataclass helpers, and `unittest` coverage.
- [x] Feedback persistence can record an explicit outcome for an existing application without treating Google Sheets as source of truth.
- [x] Thin API routes can create and list feedback records with clear expected errors.
- [x] Deterministic summary/recommendation logic reports only evidence-backed aggregate signals.
- [x] Existing application, CV, analytics, WebSocket, and UI validations remain green.
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [x] Work is committed and pushed before any implementation slice is reported complete.
- [x] GitHub Actions CI is green for the final branch HEAD before the item is marked `DONE`.

## Prompt slices
- A: inspect feedback-learning scope, create dedicated tracking, lock bounded data model/API scope, update master/session tracking, validate, commit, push, and confirm CI.
- B: implement additive `learning_feedback` schema and persistence helpers with focused `unittest` coverage.
- C: add thin API routes for recording and listing application feedback, plus WebSocket event emission after persistence.
- D: add deterministic feedback summaries/recommendations and wire bounded analytics/reporting surfaces as needed.
- E: run full validation, update tracking, push, confirm CI, and leave `EVO-0038-A` as the next executable prompt.

## Work log
### Session 2026-04-21 19:17
- Started `EVO-0037-A` on `feature/evo-0037-feedback-learning`.
- Inspected durable repository instructions, architecture/development/testing/git docs, evolution roadmap, target architecture, API layer, prompt catalog, master tracker, session memory, database schema, application persistence, CV document persistence, WebSocket events, and realtime UI channel types.
- Confirmed no `learning_feedback` schema, persistence layer, API route, or UI reporting surface exists yet.
- Confirmed existing application and CV document tables provide enough initial correlation fields for a bounded feedback learning foundation.
- Locked initial implementation to explicit locally recorded application outcomes and deterministic summaries.
- Explicitly excluded email/platform response detection, auto-apply/form filling/follow-up sending, Google Sheets override behavior, source-discovery feedback reuse as application learning, and unverified learning-quality claims.

### Session 2026-04-21 20:00
- Executed `EVO-0037-B` on `feature/evo-0037-feedback-learning`.
- Added additive schema version 15 with a local-first `learning_feedback` table.
- Included nullable `cv_document_id` attribution directly in feedback records, plus fallback application fields: `cv_version`, `message_version`, and `contact_used`.
- Added persistence helpers for creating, fetching, and listing explicit application outcome feedback.
- Added validation for bounded outcomes, bounded feedback sources, score range, missing applications, missing CV documents, mismatched application overrides, and mismatched CV document/application opening attribution.
- Kept API routes, WebSocket emission, summaries/recommendations, email/platform response detection, and silence inference out of this slice.

### Session 2026-04-21 21:39
- Executed `EVO-0037-C` on `feature/evo-0037-feedback-learning`.
- Added thin `GET /api/v1/learning/feedback` and `POST /api/v1/learning/feedback` routes.
- Kept create payloads application-centered so company/opening attribution is resolved from the local application and optional CV document.
- Mapped expected persistence errors to stable API codes for missing applications, missing CV documents, invalid feedback values, invalid filters, and attribution conflicts.
- Emitted `learning.feedback.recorded` only after the feedback row is created and committed.
- Added server tests covering create/list/error behavior and WebSocket delivery on the `learning` channel.
- Kept summaries/recommendations, silence inference, email/platform response detection, UI, and Google Sheets projections out of this slice.

### Session 2026-04-22 00:17
- Executed `EVO-0037-D` on `feature/evo-0037-feedback-learning`.
- Added deterministic `app.reporting.learning_feedback.build_learning_feedback_summary`.
- Added a thin `GET /api/v1/learning/feedback/summary` route for bounded learning analytics.
- Summary output includes outcome counts, rates, sampled dimensions, cautious recommendations, and explicit limits.
- Recommendations use only stored local feedback, require minimum volume/sample floors, and avoid claiming causal winners or conversion lift.
- Kept UI, Google Sheets projection changes, email/platform detection, and automatic silence inference out of this slice.

### Session 2026-04-22 02:59
- Executed `EVO-0037-E` final closure on `feature/evo-0037-feedback-learning`.
- Confirmed `EVO-0037-D` implementation commit `e186d0f` was pushed and GitHub Actions CI run `24754147548` succeeded.
- Marked all `EVO-0037` acceptance criteria complete based on current local validation and green CI evidence.
- Left `EVO-0038-A` as the next executable prompt.
- Kept follow-up issues for UI, Google Sheets learning projection, email/platform detection, silence inference, and direct application-to-CV attribution explicitly out of `EVO-0037`.

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0037-A` tracking state.
- `git diff --check`: OK on `EVO-0037-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0037-A` tracking state.
- GitHub Actions CI run `24736848156`: success on `EVO-0037-A` tracking commit `da199e4`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_learning_feedback tests.test_db_schema tests.test_workflow_run_ledger -v`: OK, 48 tests on `EVO-0037-B` implementation state.
- `git diff --check`: OK on `EVO-0037-B` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1937 tests plus UI bundle build and validation smoke check on `EVO-0037-B` implementation state.
- GitHub Actions CI run `24741982692`: success on `EVO-0037-B` implementation commit `d4b8cb7`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_learning tests.test_learning_feedback tests.test_server_websocket tests.test_event_bus -v`: OK, 26 tests on `EVO-0037-C` implementation state.
- `git diff --check`: OK on `EVO-0037-C` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1941 tests plus UI bundle build and validation smoke check on `EVO-0037-C` implementation state.
- GitHub Actions CI run `24743950958`: success on `EVO-0037-C` implementation commit `1a00723`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_learning_feedback_summary tests.test_server_learning tests.test_learning_feedback -v`: OK, 17 tests on `EVO-0037-D` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_learning_feedback_summary tests.test_server_learning tests.test_learning_feedback tests.test_master_tracker -v`: OK, 73 tests on `EVO-0037-D` implementation/tracking state.
- `git diff --check`: OK on `EVO-0037-D` implementation/tracking state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1946 tests plus UI bundle build and validation smoke check on `EVO-0037-D` implementation/tracking state.
- GitHub Actions CI run `24754147548`: success on `EVO-0037-D` implementation commit `e186d0f`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker tests.test_learning_feedback_summary tests.test_server_learning -v`: OK, 65 tests on `EVO-0037-E` closure tracking state.
- `git diff --check`: OK on `EVO-0037-E` closure tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1946 tests plus UI bundle build and validation smoke check on `EVO-0037-E` closure tracking state.
- Pending current `EVO-0037-E` closure commit, push, and GitHub Actions confirmation.

## Follow-up notes
- `EVO-0038-A` should start the adaptive form filler item with bounded tracking and explicit exclusions.
- Learning UI, Google Sheets projection, email/platform response detection, silence inference, and direct `applications.cv_document_id` attribution remain future work.
- Direct CV document attribution now exists on `learning_feedback.cv_document_id`; applications still do not directly own a `cv_document_id`.
- Outcome inference from silence needs an explicit age/cutoff policy before it can be automated.
