# EVO-0037 - Feedback learning loop

## Metadata
- Status: IN PROGRESS
- Phase: 9
- Branch: feature/evo-0037-feedback-learning
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0019, EVO-0031, EVO-0036

## Current inspected baseline
- The roadmap expects application-result learning around collected outcomes: reply, silence, refusal, interview, and offer.
- Target architecture names `learning_feedback` as the future persistence table for feedback loop data.
- The WebSocket event catalog already contains `learning.feedback.recorded`.
- `ui/src/app/realtime.ts` already accepts a `learning` channel, but no UI currently consumes application learning events.
- The current SQLite schema has no `learning_feedback` table.
- `applications` stores useful correlation fields: `company_id`, `job_opening_id`, `application_target_id`, `application_type`, `cv_version`, `message_version`, `contact_used`, `status`, `result`, `applied_at`, and `next_followup_at`.
- `cv_documents` stores generated CV metadata, ATS score, keyword evidence, generation notes, and snapshots, but applications do not yet hold a direct `cv_document_id`.
- Existing analytics use application status/result counts, not feedback-learning recommendations.
- Existing source-discovery yield feedback is source-quality feedback; it must not be conflated with application-outcome learning.

## Scope
- Add a local-first feedback learning foundation based on explicit application outcome feedback.
- Persist structured feedback in a future `learning_feedback` table with stable IDs and timestamps.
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
- [ ] `learning_feedback` persistence exists with additive schema migration, bootstrap validation, dataclass helpers, and `unittest` coverage.
- [ ] Feedback persistence can record an explicit outcome for an existing application without treating Google Sheets as source of truth.
- [ ] Thin API routes can create and list feedback records with clear expected errors.
- [ ] Deterministic summary/recommendation logic reports only evidence-backed aggregate signals.
- [ ] Existing application, CV, analytics, WebSocket, and UI validations remain green.
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [ ] Work is committed and pushed before any implementation slice is reported complete.
- [ ] GitHub Actions CI is green for the final branch HEAD before the item is marked `DONE`.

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

## Verification notes
- Pending current `EVO-0037-A` validation, commit, push, and GitHub Actions confirmation.

## Follow-up notes
- `EVO-0037-B` should start with additive schema versioning and persistence only.
- If later slices need direct CV document attribution, add it as an explicit migration or correlation rule instead of silently overloading `cv_version`.
- Outcome inference from silence needs an explicit age/cutoff policy before it can be automated.
