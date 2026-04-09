# INIT-0068 - Candidate bulk-promote filter gap

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/evo-0021-analytics-page
- Related docs: docs/evolution/04_api_layer.md, docs/evolution/08_prompt_catalog.md

## Scope
- Formalize the remaining backend contract gap surfaced by `EVO-0020`
- Persist the fact that `POST /api/v1/candidates/bulk-promote` does not yet honor the UI filters `domain` and `promoted`
- Make that limitation durable in tracking so later automation or UI work cannot silently overclaim backend behavior

## Acceptance criteria
- [x] The missing backend support for `domain` and `promoted` bulk-promote filters is tracked explicitly
- [x] `EVO-MASTER.md` mentions the gap in a durable central place
- [x] `EVO-0020` and the related source/candidate API item point back to this support tracker
- [x] Session memory and prompt-catalog continuity documents reflect the gap
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work committed and pushed

## Prompt slices
- A: confirm the current backend bulk-promote contract and the UI-side-only filters
- B: update tracking and continuity docs so the gap is durable across chats
- C: rerun validation, commit, push, and record the resulting repository state

## Work log

### Session 2026-04-10
- Confirmed `EVO-0020` exposes `domain` and `promoted` filters in the Sources UI
- Confirmed `POST /api/v1/candidates/bulk-promote` only guarantees backend filtering for promotable state, source type, min confidence, and min LLM score
- Started a durable support tracker so future work cannot claim the backend already enforces `domain` and `promoted` during bulk promotion
- Marked this gap as a prerequisite before any scope that claims server-side bulk promotion aligned with all visible Sources-page filters

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit `f33f020` pushed on `feature/evo-0021-analytics-page`
- GitHub Actions CI run `24217935695`: success on implementation commit `f33f020`

## Follow-up notes
- This item only formalizes the contract gap; it does not implement new backend filters
- A future backend item must extend `POST /api/v1/candidates/bulk-promote` and its persistence layer to support `domain` and `promoted` consistently
